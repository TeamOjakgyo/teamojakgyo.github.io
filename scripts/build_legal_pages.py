#!/usr/bin/env python3
"""Build the legal web pages (and optionally the app bundle .md files) from legal/.

usage: python3 scripts/build_legal_pages.py [legal_dir] [--app-out <dir>] [--web-out <dir>]
  legal_dir:  terms.md, privacy.md, consent.md, support.md, values.json, archive/, changes/ (default: <repo>/legal)
  --app-out:  also write legal-*.md to an existing directory (only the four consent forms go in the iOS bundle)
  --web-out:  where to write the pages (default: repo root)
Writes terms/, privacy/, community-policy/ (current + /<YYYY-MM-DD>/ per version, with changes/ under it) and support/.
"""
import datetime
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER = re.compile(r'\[(시행일|확인 필요[^\]]*)\]')
VAR = re.compile(r'\{\{\s*([a-z_]+)\s*\}\}')
ANCHOR = re.compile(r'\s*\{#([a-z0-9-]+)\}\s*$')
CONSENT_FILES = {
    '①': 'legal-privacy-collection.md',
    '②': 'legal-partner.md',
    '②-2': 'legal-gender.md',
    '②-3': 'legal-birthday-sharing.md',
    '③': 'legal-community-policy.md',
}


def fill(text, values, name):
    def sub(m):
        if m.group(1) not in values:
            sys.exit(f'{name}: unknown value {{{{{m.group(1)}}}}}')
        return values[m.group(1)]
    out = VAR.sub(sub, text)
    if '{{' in out or '}}' in out:
        sys.exit(f'{name}: unreplaced {{{{ left')
    return out


def clean(lines):
    res = []
    for l in lines:
        if l.startswith('>'):
            continue
        if re.match(r'^`\[결정 대기', l.strip()):
            continue
        if l.startswith('# '):
            continue
        l = re.sub(r'^버전: (\d+) \(.*\)$', r'버전: \1', l)
        res.append(l)
    text = '\n'.join(res).strip('\n')
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text + '\n'


def consent_sections(lines):
    sections, current = {}, None
    for l in lines:
        # Never append a new optional consent to the preceding form.
        if re.match(r'^\s*##(?!#)', l):
            parts = l.split(maxsplit=2)
            if len(parts) != 3 or parts[0] != '##' or parts[1] not in CONSENT_FILES:
                sys.exit(f'consent.md: unknown section {l!r}')
            current = parts[1]
            if current in sections:
                sys.exit(f'consent.md: duplicate section {current}')
            sections[current] = []
            continue
        if current:
            sections[current].append(l)
    for key in sections:
        s = sections[key]
        while s and s[-1].strip() in ('', '---'):
            s.pop()
    return sections


def app_text(md):
    return '\n'.join(ANCHOR.sub('', l) if l.startswith('#') else l for l in md.split('\n'))


def read_source(path, values):
    return fill(path.read_text(encoding='utf-8'), values, path.name).split('\n')


def split_documents(src, values):
    read = lambda n: read_source(src / n, values)
    consent = consent_sections(read('consent.md'))
    docs = {
        'legal-terms.md': clean(read('terms.md')),
        'legal-privacy-policy.md': clean(read('privacy.md')),
    }
    for key, filename in CONSENT_FILES.items():
        body = clean(consent.get(key, []))
        if not body.strip():
            sys.exit(f'consent.md: missing or empty section {key}')
        docs[filename] = body
    return docs


# ---------- markdown -> html (only the subset the drafts use) ----------

def link(href, text, external):
    attrs = ' rel="noopener noreferrer"' if external else ''
    cls = ' class="ext"' if external else ''
    return f'<a href="{href}"{cls}{attrs}>{text}</a>'


def breakable(s):
    """Line-break hints for long URLs and emails in narrow table cells: after '/', before '@'."""
    return re.sub(r'(?<=[^/:])/(?=.)', '/<wbr>', s).replace('@', '<wbr>@')


def inline(text):
    stash = []

    def keep(s):
        stash.append(s)
        return f'\x00{len(stash) - 1}\x00'

    t = html.escape(text, quote=False)
    t = re.sub(r'`([^`]+)`', lambda m: keep(f'<code>{m.group(1)}</code>'), t)
    t = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)',
               lambda m: keep(link(m.group(2), m.group(1), m.group(2).startswith('http'))), t)
    t = re.sub(r'https?://[^\s)<\]]+', lambda m: keep(link(m.group(0), breakable(m.group(0)), True)), t)
    t = re.sub(r'[A-Za-z0-9.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+', lambda m: keep(link('mailto:' + m.group(0), breakable(m.group(0)), False)), t)
    t = re.sub(r'(?<![A-Za-z0-9./])myojakgyo\.com(/[a-z-]+)?',
               lambda m: keep(link(m.group(1) or '/', m.group(0), False)), t)
    t = re.sub(r'(?<![A-Za-z0-9./@])((?:www|privacy|ecrm)\.[a-z0-9.-]+\.(?:go\.kr|or\.kr))',
               lambda m: keep(link('https://' + m.group(1), m.group(1), True)), t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = PLACEHOLDER.sub(lambda m: f'<mark class="ph">[{m.group(1)}]</mark>', t)
    t = re.sub(r'\x00(\d+)\x00', lambda m: stash[int(m.group(1))], t)
    return t


LIST_RE = re.compile(r'^(\s*)(\d+\.|-) (.*)$')


def render_list(items, start_idx=0, indent=0):
    """items: list of (indent, marker, text). returns (html, next_idx)."""
    out = []
    ordered = items[start_idx][1] != '-'
    first = items[start_idx][1]
    tag = 'ol' if ordered else 'ul'
    start = int(first[:-1]) if ordered else 1
    out.append(f'<{tag} start="{start}">' if ordered and start != 1 else f'<{tag}>')
    i = start_idx
    while i < len(items) and items[i][0] == indent:
        out.append(f'<li>{inline(items[i][2])}')
        i += 1
        if i < len(items) and items[i][0] > indent:
            sub, i = render_list(items, i, items[i][0])
            out.append(sub)
        out.append('</li>')
    out.append(f'</{tag}>')
    return '\n'.join(out), i


def table_cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def text_width(cell):
    """Rough rendered width of a markdown cell: CJK = 1, others = 0.55."""
    t = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', cell).replace('**', '').replace('`', '')
    return sum(1 if unicodedata.east_asian_width(ch) in 'WF' else 0.55 for ch in t)


def column_widths(rows, low=10.0):
    """Column % from average text width per column (dampened), at least `low` %."""
    n = len(rows[0])
    w = [(sum(text_width(r[j]) for r in rows if j < len(r)) / len(rows)) ** 0.75 or 1 for j in range(n)]
    p = [x * 100 / sum(w) for x in w]
    for _ in range(10):
        p = [max(x, low) for x in p]
        p = [x * 100 / sum(p) for x in p]
    return p


def heading(text, n):
    """'title {#id}' -> (id, title). Without an explicit id, h2 number n gets 's<n>'."""
    m = ANCHOR.search(text)
    return (m.group(1) if m else (f's{n}' if n else None)), ANCHOR.sub('', text)


def toc_html(md):
    h2s = [l[3:] for l in md.split('\n') if l.startswith('## ')]
    items = ''.join(f'<li><a href="#{a}">{inline(h)}</a></li>\n' for a, h in (heading(t, n) for n, t in enumerate(h2s, 1)))
    return f'<p class="toc-title">목차</p>\n<ol class="toc" style="list-style: none; padding-left: 16px">\n{items}</ol>\n'


def to_html(md):
    lines = md.split('\n')
    out, i, h2 = [], 0, 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith('## '):
            h2 += 1
            anchor, title = heading(line[3:], h2)
            out.append(f'<h2 id="{anchor}">{inline(title)}</h2>')
            i += 1
        elif line.startswith('### '):
            anchor, title = heading(line[4:], None)
            attr = f' id="{anchor}"' if anchor else ''
            out.append(f'<h3{attr}>{inline(title)}</h3>')
            i += 1
        elif line.strip() == '---':
            out.append('<hr>')
            i += 1
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append(lines[i])
                i += 1
            head, body = table_cells(rows[0]), rows[2:]
            cols = ''.join(f'<col style="width: {w:.1f}%">' for w in column_widths([head] + [table_cells(r) for r in body]))
            t = ['<div class="table"><table>', f'<colgroup>{cols}</colgroup>', '<thead><tr>']
            t += [f'<th>{inline(c)}</th>' for c in head]
            t.append('</tr></thead><tbody>')
            for r in body:
                t.append('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in table_cells(r)) + '</tr>')
            t.append('</tbody></table></div>')
            out.append('\n'.join(t))
        elif LIST_RE.match(line):
            items = []
            while i < len(lines) and LIST_RE.match(lines[i]):
                m = LIST_RE.match(lines[i])
                items.append((len(m.group(1)), m.group(2), m.group(3)))
                i += 1
            out.append(render_list(items)[0])
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not (
                    lines[i].startswith(('#', '|')) or lines[i].strip() == '---' or LIST_RE.match(lines[i])):
                para.append(lines[i])
                i += 1
            if all(re.match(r'^(시행일|버전): ', p) for p in para):
                out.append('<p class="meta">' + '<br>'.join(inline(p) for p in para) + '</p>')
            else:
                out.append('<p>' + '<br>'.join(inline(p) for p in para) + '</p>')
    return '\n'.join(out)


# ---------- page shell ----------

STYLE = """
  :root { --fg: #1c1c1e; --sub: #6e6e73; --bg: #ffffff; --line: #d1d1d6; --accent: #007aff;
          --mark-bg: #fff3b0; --mark-fg: #5c4400; --code: #f2f2f7; }
  @media (prefers-color-scheme: dark) {
    :root { --fg: #f2f2f7; --sub: #a1a1a6; --bg: #000000; --line: #38383a; --accent: #0a84ff;
            --mark-bg: #4a3b00; --mark-fg: #ffe17a; --code: #2c2c2e; }
  }
  * { box-sizing: border-box; }
  html { -webkit-text-size-adjust: 100%; }
  body {
    margin: 0; background: var(--bg); color: var(--fg);
    font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif;
    font-size: 16px; line-height: 1.7; word-break: keep-all; overflow-wrap: anywhere;
    padding: 24px 20px calc(40px + env(safe-area-inset-bottom));
  }
  main { max-width: 1200px; margin: 0 auto; }
  header.site { margin: 0 0 28px; padding-bottom: 16px; border-bottom: 1px solid var(--line); }
  header.site a { display: inline-flex; align-items: center; gap: 10px; color: var(--fg); font-size: 18px; font-weight: 700;
                  line-height: 1.3; text-decoration: none; }
  header.site img { width: 40px; height: 40px; border-radius: 22.37%; box-shadow: 0 0 0 1px var(--line); }
  h1 { font-size: 26px; line-height: 1.3; margin: 0 0 8px; }
  h2 { font-size: 20px; line-height: 1.4; margin: 36px 0 10px; scroll-margin-top: 16px; }
  h3 { font-size: 17px; margin: 24px 0 8px; }
  p { margin: 0 0 12px; }
  ol, ul { margin: 0 0 12px; padding-left: 1.5em; }
  li { margin: 4px 0; }
  li > ol, li > ul { margin: 4px 0; }
  hr { border: 0; border-top: 1px solid var(--line); margin: 24px 0; }
  a { color: var(--accent); }
  article a, .meta, footer, footer a, .sub { color: var(--sub); }
  .meta { font-size: 14px; }
  code { font: 0.9em ui-monospace, SFMono-Regular, Menlo, monospace; background: var(--code);
         padding: 1px 5px; border-radius: 4px; }
  mark.ph { background: var(--mark-bg); color: var(--mark-fg); border-radius: 4px; padding: 0 3px; font-weight: 600; }
  .table { overflow-x: auto; -webkit-overflow-scrolling: touch; margin: 0 0 16px; }
  table { border-collapse: collapse; width: 100%; font-size: 14px; line-height: 1.6; }
  th, td { text-align: left; vertical-align: top; padding: 8px 10px; border: 1px solid var(--line);
           min-width: 8.5em; overflow-wrap: anywhere; }
  td:last-child, th:last-child { min-width: 11em; }
  th { font-weight: 700; }
  .toc-title { font-weight: 600; margin-top: 20px; }
  ol.toc { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 12px 0 12px 2em; }
  ol.toc a { text-decoration: none; }
  .card { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 4px 0; margin: 0 0 16px; }
  .links { list-style: none; padding: 0; margin: 0; }
  .links li { margin: 0; border-bottom: 1px solid var(--line); }
  .links li:last-child { border-bottom: 0; }
  .links a { display: block; padding: 14px 0; text-decoration: none; color: var(--fg); }
  .links a::after { content: "›"; float: right; color: var(--sub); }
  footer { font-size: 13px; margin-top: 40px; border-top: 1px solid var(--line); padding-top: 16px; }
  .notice { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); padding: 10px 0; font-size: 15px; }
  .versions { font-size: 14px; color: var(--sub); }
  .versions a { color: var(--sub); }
"""

PAGES = [
    ('/privacy', '개인정보 처리방침'),
    ('/terms', '이용약관'),
    ('/community-policy', '커뮤니티 운영정책'),
    ('/support', '고객지원'),
]


DATE_SWITCH = """<script>
(function () {
  var today = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
  document.querySelectorAll('[data-until]').forEach(function (e) { e.hidden = today >= e.dataset.until; });
  document.querySelectorAll('[data-from]').forEach(function (e) { e.hidden = today < e.dataset.from; });
})();
</script>
"""


# Comparison tables must fit a phone without sideways scrolling.
CHANGES_STYLE = '''
  th, td, td:last-child, th:last-child { min-width: 0; }
  @media (max-width: 600px) {
    table { table-layout: fixed; font-size: 13px; }
    th, td { padding: 8px; }
    col { width: 39% !important; }
    col:first-child { width: 22% !important; }
  }
'''


def page(title, body, values, extra_style=''):
    nav = '<header class="site"><a href="/"><img src="/assets/brand/app-icon-176.webp" width="40" height="40" alt="">오작교</a></header>\n'
    foot_links = ' · '.join(f'<a href="{p}">{t}</a>' for p, t in PAGES)
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="referrer" content="no-referrer">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<title>{html.escape(title)}</title>
<style>{STYLE}{extra_style}</style>
</head>
<body>
<main>
{nav}{body}
<footer>{foot_links}<br>{html.escape(values['operator'])} · <a href="mailto:{values['email']}">{values['email']}</a></footer>
</main>
{DATE_SWITCH if 'data-until="' in body else ''}</body>
</html>
"""


def legal_page(title, md, values, toc=False, before='', after='', extra_style=''):
    nav = toc_html(md) if toc else ''
    body = f'<h1>{title}</h1>\n{before}{nav}<article>\n{to_html(md)}\n</article>{after}'
    return page(f'{title} - 오작교', body, values, extra_style)


# ---------- versions ----------

DOCS = [
    # slug, title, app file, toc, noun (banner: "이 <noun>은 ...")
    ('privacy', '개인정보 처리방침', 'legal-privacy-policy.md', True, '방침'),
    ('terms', '이용약관', 'legal-terms.md', True, '약관'),
    ('community-policy', '커뮤니티 운영정책', 'legal-community-policy.md', False, '운영정책'),
]
UNDATED = '[시행일 미정]'
# Announced but withdrawn before taking effect. The app builds /terms/<date>/ from a notice's date, so the old URL must not 404.
WITHDRAWN = {'privacy': ['2027-01-22'], 'terms': ['2027-01-22']}
KST = datetime.timezone(datetime.timedelta(hours=9))
EFFECTIVE = re.compile(r'(\d{4})년 (\d{1,2})월 (\d{1,2})일부터 시행')


def effective_date(md, name):
    found = EFFECTIVE.findall(md)
    if len(found) != 1:
        sys.exit(f'{name}: needs exactly one "YYYY년 M월 D일부터 시행" (found {len(found)})')
    return datetime.date(*map(int, found[0]))


def current_date(md, name):
    """The current version may still be undated ('[시행일 미정]' in 부칙) until the notice day: None."""
    if not EFFECTIVE.findall(md) and UNDATED in md:
        return None
    return effective_date(md, name)


def korean(d):
    return f'{d.year}년 {d.month}월 {d.day}일'


def by_date(date, before, after, today):
    """Text that switches on a date (KST) without a rebuild: before it `before`, from it `after`."""
    d = date.isoformat()
    hide_before, hide_after = (' hidden', '') if today >= date else ('', ' hidden')
    return f'<span data-until="{d}"{hide_before}>{before}</span><span data-from="{d}"{hide_after}>{after}</span>'


def archive_versions(src, slug, values):
    """archive/<slug>-YYYY-MM-DD.md -> [(date, md)]. A community-policy file may be a whole consent.md (uses ③)."""
    out = []
    for path in sorted((src / 'archive').glob(f'{slug}-*.md')):
        m = re.fullmatch(re.escape(slug) + r'-(\d{4}-\d{2}-\d{2})\.md', path.name)
        if not m:
            sys.exit(f'{path.name}: archive file name must be {slug}-YYYY-MM-DD.md')
        lines = read_source(path, values)
        if slug == 'community-policy' and any(l.startswith('## ③ ') for l in lines):
            lines = consent_sections(lines)['③']
        md = clean(lines)
        date = effective_date(md, path.name)
        if date.isoformat() != m.group(1):
            sys.exit(f'{path.name}: file name date and 부칙 date ({date}) differ')
        out.append((date, md))
    return out


def kept_until_notified(slug, date):
    return date is not None and (slug, date.isoformat()) in KEPT_UNTIL_NOTIFIED


def period(slug, versions, i, today):
    start = versions[i][0]
    if start is None:
        return '시행일 미정'
    if kept_until_notified(slug, start):
        return f'{korean(start)}부터 새 약관이 개별 적용될 때까지'
    if i + 1 == len(versions):
        return f'{korean(start)}부터 ' + ('(현재)' if today >= start else by_date(start, '(시행 예정)', '(현재)', today))
    following = versions[i + 1][0]
    if following is None:
        return f'{korean(start)}부터 (현재)'
    return f'{korean(start)} ~ {korean(following - datetime.timedelta(days=1))}'


def version_path(slug, versions, i):
    date = versions[i][0]
    return f'/{slug}/' if date is None else f'/{slug}/{date.isoformat()}/'


def versions_html(slug, versions, shown, today, changes):
    items = []
    for i in reversed(range(len(versions))):
        date = versions[i][0]
        label = '새 버전' if date is None else f'{korean(date)} 시행'
        if i == shown:
            label = f'<strong>{label}</strong>'
        link = ''
        if shown + 1 == len(versions) and date in changes:
            link = f' · <a href="{version_path(slug, versions, i)}changes/">변경 내용</a>'
        items.append(f'<li><a href="{version_path(slug, versions, i)}">{label}</a> · {period(slug, versions, i, today)}{link}</li>')
    return ('\n<section class="versions">\n<h2 id="versions">버전 기록</h2>\n<ul>\n'
            + '\n'.join(items) + '\n</ul>\n</section>')


def upcoming_notice(slug, noun, versions, today):
    """Current version not in force yet: say from when, and that the previous one applies until then."""
    date = versions[-1][0]
    if date is None or len(versions) < 2 or today >= date:
        return ''
    previous = version_path(slug, versions, len(versions) - 2)
    return (f'<p class="notice" data-until="{date.isoformat()}">이 {noun}은 {korean(date)}부터 시행합니다. '
            f'그 전까지는 <a href="{previous}">이전 {noun}</a>이 적용됩니다.</p>\n')


def archived_notice(slug, versions, i, today):
    following = versions[i + 1][0]
    current = f'<a href="/{slug}">새 버전 보기</a>'
    applies = f'적용 기간: {period(slug, versions, i, today)}.'
    if following is None:
        return f'<p class="notice">지금 적용 중인 버전이에요. {applies} {current}</p>\n'
    if kept_until_notified(slug, versions[i][0]):
        applies = '이 약관으로 가입한 회원에게는 새 약관이 개별 적용될 때까지 적용돼요.'
    past = f'지난 버전이에요. {applies} <a href="/{slug}">현재 버전 보기</a>'
    if i + 2 == len(versions):
        return f'<p class="notice">' + by_date(following, f'지금 적용 중인 버전이에요. {applies} {current}', past, today) + '</p>\n'
    return f'<p class="notice">{past}</p>\n'


def change_notes(src, slug, dates, values):
    """changes/<slug>-YYYY-MM-DD.md (notice + before/after table) -> {date: (title, md)}."""
    out = {}
    for path in sorted((src / 'changes').glob(f'{slug}-*.md')):
        date = next((d for d in dates if path.name == f'{slug}-{d.isoformat()}.md'), None)
        if date is None:
            sys.exit(f'{path.name}: no {slug} version with this date')
        lines = read_source(path, values)
        out[date] = (next(l[2:].strip() for l in lines if l.startswith('# ')), clean(lines))
    return out


def legal_pages(src, docs, values, today):
    pages = {}
    for slug, title, app_name, toc, noun in DOCS:
        current = docs[app_name]
        versions = archive_versions(src, slug, values) + [(current_date(current, slug), current)]
        dates = [d for d, _ in versions if d is not None]
        if len(set(dates)) != len(dates) or dates != sorted(dates) or (versions[-1][0] is None and len(versions) == 1):
            sys.exit(f'{slug}: archive versions must be older than the current version ({versions[-1][0]})')
        changes = change_notes(src, slug, dates, values)
        for date, (change_title, md) in changes.items():
            pages[f'{slug}/{date.isoformat()}/changes/index.html'] = legal_page(change_title, md, values, extra_style=CHANGES_STYLE)
        for i, (date, md) in enumerate(versions):
            latest = i + 1 == len(versions)
            before = upcoming_notice(slug, noun, versions, today) if latest else archived_notice(slug, versions, i, today)
            text = legal_page(title, md, values, toc=toc, before=before, after=versions_html(slug, versions, i, today, changes))
            if date is not None:
                pages[f'{slug}/{date.isoformat()}/index.html'] = text
            if latest:
                pages[f'{slug}/index.html'] = text
    return pages


# Members who joined under this version keep it until the new terms apply to each of them, so it has no single end date.
# The community policy is part of the terms and follows the same date.
KEPT_UNTIL_NOTIFIED = {('terms', '2026-12-14'), ('community-policy', '2026-12-14')}


def redirect_page(slug, title):
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="light dark">
<meta http-equiv="refresh" content="0; url=/{slug}/">
<link rel="canonical" href="/{slug}/">
<title>{title} - 오작교</title>
</head>
<body><a href="/{slug}/">현재 버전 보기</a></body>
</html>
"""


def withdrawn_pages(targets):
    pages = {}
    for slug, title, *_ in DOCS:
        for date in WITHDRAWN.get(slug, []):
            rel = f'{slug}/{date}/index.html'
            if rel in targets:
                sys.exit(f'{rel}: withdrawn date is published again. Remove it from WITHDRAWN')
            pages[rel] = redirect_page(slug, title)
    return pages


def support_page(src, values):
    lines = read_source(src / 'support.md', values)
    title = next(l[2:].strip() for l in lines if l.startswith('# '))
    return legal_page(title, clean(lines), values, toc=True)


def main():
    args = sys.argv[1:]
    opts = {}
    for key in ('--app-out', '--web-out'):
        if key in args:
            i = args.index(key)
            opts[key] = Path(args[i + 1])
            del args[i:i + 2]
    if len(args) > 1 or any(a.startswith('-') for a in args):
        sys.exit(__doc__)
    src = Path(args[0]) if args else ROOT / 'legal'
    web = opts.get('--web-out', ROOT)
    values = json.loads((src / 'values.json').read_text(encoding='utf-8'))
    docs = split_documents(src, values)
    targets = legal_pages(src, docs, values, datetime.datetime.now(KST).date())
    targets.update(withdrawn_pages(targets))
    targets['support/index.html'] = support_page(src, values)
    ids = {}
    for rel, text in targets.items():
        ids[rel] = re.findall(r' id="([^"]+)"', text)
        if len(ids[rel]) != len(set(ids[rel])):
            sys.exit(f'{rel}: duplicate ids')
    for rel, text in targets.items():
        for path, anchor in re.findall(r'href="(/[a-z0-9/-]*)?#([^"]+)"', text):
            target = f'{path.strip("/")}/index.html'.lstrip('/') if path else rel
            if anchor not in ids.get(target, []):
                sys.exit(f'{rel}: link to missing anchor {path}#{anchor}')
    if '--app-out' in opts:
        for name, text in docs.items():
            (opts['--app-out'] / name).write_text(app_text(text), encoding='utf-8')
    total = 0
    for rel, text in targets.items():
        path = web / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        n = text.count('<mark class="ph">')
        total += n
        print(f'{rel}: {n} placeholders')
    print(f'total placeholders: {total}')
    for slug, *_ in DOCS:
        for d in sorted((web / slug).glob('????-??-??')):
            if f'{slug}/{d.name}/index.html' not in targets:
                print(f'warning: {slug}/{d.name}/ has no source (old date?). Delete it or add legal/archive/{slug}-{d.name}.md')


if __name__ == '__main__':
    main()
