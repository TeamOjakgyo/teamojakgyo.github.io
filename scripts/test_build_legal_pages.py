import datetime
import tempfile
import unittest
from pathlib import Path

import build_legal_pages as legal


class ConsentSectionsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.src = Path(temporary.name)
        for name in ('terms.md', 'privacy.md'):
            (self.src / name).write_text('body', encoding='utf-8')
        self.forms = {
            '①': 'privacy-collection',
            '②': 'partner',
            '②-2': 'gender',
            '②-3': 'birthday-sharing',
            '③': 'community-policy',
        }

    def documents(self, source):
        (self.src / 'consent.md').write_text(source, encoding='utf-8')
        return legal.split_documents(self.src, {})

    def test_optional_forms_never_extend_adjacent_sections(self):
        source = '\n---\n'.join(f'## {key} form\n{body}' for key, body in self.forms.items())
        documents = self.documents(source)
        for body in self.forms.values():
            self.assertEqual(documents[f'legal-{body}.md'], body + '\n')

    def test_incomplete_or_ambiguous_consent_cannot_be_published(self):
        source = '\n'.join(f'## {key} form\n{body}' for key, body in self.forms.items() if key != '②-3')
        for suffix in ('', '## ②-3 form\n> excluded', '## ②-3 form\nx\n## ②-3 duplicate\ny',
                       '## ②-3 form\nx\n## ②-4 obsolete form\ny'):
            with self.subTest(suffix=suffix), self.assertRaises(SystemExit):
                self.documents(source + '\n' + suffix)

    def test_archived_community_policy_does_not_require_new_forms(self):
        archive = self.src / 'archive'
        archive.mkdir()
        body = '### 부칙\n이 운영정책은 2026년 12월 14일부터 시행한다.\n'
        (archive / 'community-policy-2026-12-14.md').write_text(
            '## ②-2 form\ngender\n## ③ policy\n' + body, encoding='utf-8')
        self.assertEqual(legal.archive_versions(self.src, 'community-policy', {}),
                         [(datetime.date(2026, 12, 14), body)])


if __name__ == '__main__':
    unittest.main()
