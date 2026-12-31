# teamojakgyo.github.io

오작교 초대 링크(`https://myojakgyo.com/invite?code=XXXXXX`)와 메일 확인 링크(`https://myojakgyo.com/auth/confirm?...`)용 GitHub Pages 파일이에요. 앱·DB 레포와 따로, public 레포로 둬요.

옛 주소 `https://teamojakgyo.github.io/...`는 GitHub가 `https://myojakgyo.com/...`로 301 리다이렉트해요. Apple은 리다이렉트를 안 따라가서 옛 주소로는 앱 링크 검증이 안 돼요. 항상 `myojakgyo.com`을 써요.

## 파일

| 파일 | 역할 |
| --- | --- |
| `.nojekyll` | Jekyll 끄기. 안 끄면 `.well-known/` 같은 점으로 시작하는 폴더가 배포에서 빠져요 |
| `.well-known/apple-app-site-association` | iOS Universal Link. `/invite*`, `/auth/confirm*` 경로를 앱이 열어요. 확장자 없음 |
| `.well-known/assetlinks.json` | Android App Links 자리표시 (지금은 `[]`). Android 앱 패키지명·서명 SHA-256이 정해지면 채워요 |
| `auth/confirm/index.html` | 가입 확인 메일 링크(`/auth/confirm?token_hash=...&type=signup`)가 앱으로 안 열릴 때 보이는 페이지. 앱에서 열거나 메일의 6자리 코드를 입력하라는 안내만. 토큰 검증·표시·외부 전송·외부 스크립트 없음 |
| `auth/apple/index.html` | Android 앱의 Apple 로그인이 끝나고 앱으로 돌아가는 페이지. Android에는 Apple 로그인 SDK가 없어서 브라우저로 로그인하고, Apple이 이 주소(Services ID의 Return URL `https://myojakgyo.com/auth/apple/`) 뒤 `#`에 결과를 붙여 보내요. 결과를 앱 링크(`intent://`)로 넘기고 주소에서 지워요. 저장·외부 전송·외부 스크립트 없음 (CSP로 막아 둠). iOS 앱은 쓰지 않아요 |
| `invite/index.html` | 앱이 없거나 링크가 앱으로 안 열릴 때 보이는 페이지. `code`를 크게 보여주고 복사 버튼, 설치 순서(App Store·Android 베타 신청 버튼 → 링크 다시 열기·코드 입력). `no-referrer`라 코드가 App Store나 신청 폼으로 넘어가지 않아요. 외부 스크립트·추적 없음 |
| `index.html` | `myojakgyo.com` 첫 페이지(앱 소개). 스크립트가 만들지 않고 손으로 고쳐요. 스크립트는 `assets/home.js`. 테마 두 개 (아래 "첫 페이지 테마") |
| `assets/gyeonu/`, `assets/screens/{gyeonu,classic}/` | 견우와 직녀 테마 그림(webp), 테마별 앱 화면(600×1304 webp). 두 폴더의 앱 화면은 번호가 같으면 같은 화면이에요 |
| `assets/fonts/`, `scripts/build_home_fonts.py` | 견우와 직녀 테마 글꼴. 첫 페이지에 나오는 글자만 남긴 woff2 + OFL 라이선스. 문구를 바꾸면 `python3 scripts/build_home_fonts.py --fonts <글꼴 폴더>`로 다시 만들어요 |
| `assets/brand/app-icon.png`, `assets/brand/app-icon-176.webp`, `assets/logo.png`, `assets/og.png`, `favicon.*`, `apple-touch-icon.png`, `icon-*.png` | 앱 아이콘·로고. 밖에서도 쓰니 경로를 바꾸지 않아요. `favicon.svg`는 PNG를 감싼 파일이에요. 페이지 안 로고는 `app-icon-176.webp` + "오작교" 글자이고, `assets/logo.png`는 밖에서 쓰는 곳을 위해 남긴 파일이에요 |
| `privacy/`, `terms/`, `community-policy/` | 개인정보 처리방침·이용약관·커뮤니티 운영정책 현재판 (`/privacy` 등) + 시행일별 판 (`/privacy/2026-12-14/` 등) |
| `support/index.html` | 고객지원 (`/support`). 문의, 계정 삭제(`#delete-account`, Play Console 계정 삭제 URL), 자료 저장, 글 삭제·권리 침해·아동 안전 신고 안내 |
| `legal/` | 위 페이지와 앱 약관의 원본 (아래 "약관 페이지") |
| `scripts/build_legal_pages.py` | `legal/` 원본으로 위 페이지와 앱 약관을 만드는 스크립트 |
| `scripts/build_globe_cards.py`, `assets/globe/` | 첫 페이지 오작교 카드 지구본을 도시마다 미리 그리는 스크립트와 결과(webp + 핀 위치 `cards.json`). 앱 `globe-land-50m.txt`(Natural Earth 50m, public domain)와 앱 투영 수식을 그대로 옮김. `python3 scripts/build_globe_cards.py --land <ojakgyo-ios>/Ojakgyo/Resources/globe-land-50m.txt [--out DIR]` (quality 기본 90, `--out` 기본 `assets/globe`) |

## 첫 페이지 테마

- `<html data-theme="gyeonu|classic">`. 기본은 `gyeonu`(견우와 직녀)이고 JS가 꺼져 있어도 같아요. 라이트·다크는 기기 설정을 따라요.
- 고른 값은 localStorage `ojakgyo-theme`에 저장하고, 깜빡이지 않게 `<head>` 스크립트가 먼저 적용해요. 저장이 막혀 있으면 그 화면에서만 바뀌어요.
- 한쪽 테마에만 보이는 요소는 `.g-only`(견우와 직녀)·`.c-only`(클래식). 그 안의 그림은 `loading="lazy"`로 둬야 안 쓰는 테마 그림을 받지 않아요.

## 약관 페이지

`privacy/`, `terms/`, `community-policy/`, `support/`는 손으로 고치지 않고 `legal/` 원본에서 스크립트로 만들어요. 앱 안 약관(iOS `Ojakgyo/Resources/Legal/legal-*.md`)도 같은 원본에서 만들어서 웹과 앱 문구가 같아요. 이 레포는 public이고 모든 파일이 그대로 공개돼요. `legal/`에 내부 메모를 넣지 않아요 (메모는 PM 로컬 `tasks/`에).

### 원본 (`legal/`)

| 파일 | 내용 |
| --- | --- |
| `terms.md` | 이용약관 |
| `privacy.md` | 개인정보 처리방침 |
| `consent.md` | 가입 동의 문안(`## ①` 개인정보 수집·이용, `## ②` 커플 상대 제공, `## ②-2` 성별), 가입 프로필이나 개인 정보에서 선택하는 `## ②-3` 내 생일 공유 동의, `## ③` 커뮤니티 운영정책 |
| `support.md` | 고객지원 페이지 (안내용, 법적 효력 없음, 해요체) |
| `values.json` | 여러 문서에 반복되는 값 (문의 이메일, 사이트 주소, 운영자 표기, 만 14세, 유예 30일, 처리 기한 10일, 공지 7일·30일(지난 판에서만 씀), 임시조치·이의 제기 30일) |
| `changes/<문서>-<YYYY-MM-DD>.md` | 그 시행일 판의 개정 공지문과 변경 전후 비교표. `/privacy/<시행일>/changes/`로 나가고 현재판 버전 기록의 `변경 내용`에서 열려요 |
| `archive/<문서>-<YYYY-MM-DD>.md` | 지난 버전 원본. `<문서>`는 `terms`·`privacy`·`community-policy` |

- 원본에서는 `values.json`의 값을 `{{email}}`처럼 씀. 없는 이름을 쓰거나 `{{`·`}}`가 남으면 스크립트가 멈춰요.
- 제목 끝의 `{#id}`는 그 제목의 앵커예요 (예: `### 6. 아동 안전 기준 {#child-safety}`, 지원 페이지 `## 계정 삭제 {#delete-account}`). 앱용 md에서는 빠져요. 따로 안 적은 `##`는 순서대로 `#s1`, `#s2`…
- 링크는 `[글자](/terms#s15)`. 스크립트가 모든 `#앵커` 링크(다른 페이지 포함)가 실제 있는지 확인해요.
- 약관·처리방침·운영정책의 법적 문구는 권리·의무만 두고, 메뉴 경로나 "메일에 무엇을 적어라" 같은 방법 안내는 `support.md`에 둬요. 예외: 약관 제15조의 권리 침해 신청 기재 사항(정보통신망법 제44조의2⑤), 처리방침 7절의 권리 행사 접수처.

### 만들기 (레포 루트에서)

앱 동의서를 검토할 때는 웹과 앱 출력을 모두 임시 폴더로 지정해요.

```sh
legal_output="$(mktemp -d)"
mkdir "$legal_output/app" "$legal_output/web"
python3 scripts/build_legal_pages.py --app-out "$legal_output/app" --web-out "$legal_output/web"
python3 -B -m unittest discover -s scripts -p 'test_build_legal_pages.py'
```

- 원본 폴더 기본값은 `legal/`이에요. 다른 경로는 첫 인자로 지정해요. 웹 페이지를 실제로 갱신할 때는 `python3 scripts/build_legal_pages.py`를 실행해요. `--web-out`을 생략하면 저장소의 페이지 파일을 덮어써요.
- `--app-out` 경로에는 문서 7개가 생성돼요. iOS의 `Ojakgyo/Resources/Legal/`에는 동의서 4개(`legal-privacy-collection.md`, `legal-partner.md`, `legal-gender.md`, `legal-birthday-sharing.md`) 중 바뀐 파일만 옮겨요. 이용약관·개인정보 처리방침·커뮤니티 운영정책 전문은 웹에서 열어요.
- 끝에 `[확인 필요]`·`[시행일]` 자리표시가 몇 개 남았는지 페이지별로 찍어줘요. 웹에서는 노란 표시(`mark.ph`)로 보여요.

### 버전 (시행일)

- 시행일은 각 문서 부칙의 "YYYY년 M월 D일부터 시행" 한 줄에서 읽어요 (운영정책은 `③`의 `### 부칙`). 한 문서에 정확히 하나여야 해요.
- 현재판은 `/terms/`와 `/terms/<시행일>/` 두 곳에 같은 내용으로 나가요. 페이지 아래 "버전 기록"에 판마다 시행일과 적용 기간(다음 판 시행 전날까지)이 자동으로 붙어요.
- 문서를 바꿔 새 시행일로 낼 때: 지금 원본을 `legal/archive/<문서>-<지금 시행일>.md`로 복사한 뒤 원본을 고치고 부칙 날짜를 새 시행일로 바꿔서 다시 만들어요. 지난 판 페이지에는 "지난 버전이에요" 안내와 적용 기간이 붙어요. 운영정책 archive는 `consent.md` 통째로 둬도 돼요 (`③`만 써요). 파일 이름 날짜와 부칙 날짜가 다르거나, archive 판이 현재판보다 새로우면 스크립트가 멈춰요.
- 새 판을 고치는 동안 부칙은 `[시행일 미정]`으로 둘 수 있어요. 그동안 새 판은 `/terms/`에만 나가고(날짜 폴더 없음), 지난 판 페이지는 "지금 적용 중인 버전"으로 보여요.
- 새 판 시행일이 아직 안 왔으면 `/terms`·`/privacy` 맨 위에 "이 약관은 ○년 ○월 ○일부터 시행합니다. 그 전까지는 이전 약관이 적용됩니다" 줄이 붙고, 지난 판 페이지는 "지금 적용 중인 버전"이에요. 시행일(KST)이 지나면 페이지 안 짧은 스크립트가 그 줄을 숨기고 지난 판을 "지난 버전"으로 바꿔요 (다시 만들거나 커밋하지 않아도 돼요).
- 지난 판 원본은 지우지 않아요 (처리방침 11절 "이전 방침과 각 적용 기간은 같은 웹페이지에서 볼 수 있다").
- 이용약관·커뮤니티 운영정책 2026-12-14판은 기존 회원에게 새 약관이 개별 적용될 때까지 쓰여서 끝 날짜를 표시하지 않아요 (스크립트의 `KEPT_UNTIL_NOTIFIED`).
- 예고만 하고 시행하지 않은 판은 archive에 두지 않고 스크립트의 `WITHDRAWN`에 날짜를 적어요. 버전 기록에는 안 나오고, 앱이 공지의 시행일로 여는 옛 주소(`/terms/2027-01-22/` 등)는 현재판으로 이동해요.
- 지금 시행일은 이용약관·처리방침·커뮤니티 운영정책 모두 2026-12-30예요. 원본이 없어진 옛 날짜 폴더는 스크립트 경고를 보고 지워요.
- 앱 약관 문서 버전은 서버 약관 버전과 같이 올려요 (`ojakgyo-ios` `TermsDocumentVersions.shown`, 서버 `private.terms_versions()`).

## 도메인·DNS

- 커스텀 도메인 `myojakgyo.com` (루트 `CNAME` 파일, Pages Enforce HTTPS 켜짐). 앱 링크는 www 없는 `myojakgyo.com`만 써요.
- DNS는 Cloudflare, 전부 DNS only (프록시 꺼짐):
  - apex A × 4: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
  - apex AAAA × 4: `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`
  - `www` CNAME → `teamojakgyo.github.io`

## 세팅

1. GitHub에 `teamojakgyo.github.io` 레포를 **public**으로 만들어요 (Organization 이름과 같아야 루트로 배포돼요).
2. 이 폴더 파일을 그대로 `main` 브랜치 루트에 올려요.
3. 레포 Settings → Pages → Source: Deploy from a branch, Branch: `main` / `/ (root)` → Save.
4. Team ID: `.well-known/apple-app-site-association`의 appIDs는 Team ID `QPURQ484K2`로 채워져 있어요 (`"QPURQ484K2.com.ojakgyo.app"`). 앱 쪽 iOS 레포 xcconfig 한 곳과 같은 값이에요. Team ID나 Bundle ID가 바뀌면 여기도 같이 바꿔요.
5. Settings → Pages → Custom domain에 `myojakgyo.com` 입력, Enforce HTTPS 켜기 (위 DNS 먼저).
6. 앱에 Associated Domains 추가: `applinks:myojakgyo.com`.

## 확인

```sh
curl -sI https://myojakgyo.com/.well-known/apple-app-site-association   # 200, 리다이렉트 없음
curl -s  https://myojakgyo.com/.well-known/apple-app-site-association   # JSON 그대로
curl -s  https://app-site-association.cdn-apple.com/a/v1/myojakgyo.com        # Apple CDN이 받아 간 내용
curl -sI "https://myojakgyo.com/invite?code=ABC234"                     # 페이지 응답
```

- iOS 14부터 기기는 우리 서버가 아니라 Apple CDN에서 파일을 받아요. CDN은 24시간 안에 새로 받아 가고, 기기는 설치 뒤 대략 주 1회 확인해요. 파일을 바꾸면 위 CDN 주소로 반영됐는지 먼저 봐요.
- Apple 문서 조건은 `https://` + 유효한 인증서 + 리다이렉트 없음이에요. 개발 중에 CDN을 건너뛰려면 앱 entitlement를 `applinks:myojakgyo.com?mode=developer`로 써요 (기기 개발자 설정 필요).

### Content-Type 메모

GitHub Pages는 확장자 없는 파일을 `application/octet-stream`으로 주는 것으로 알려져 있어요 (확인 필요: 배포 후 위 `curl -sI`로 실제 헤더 확인). 지금 Apple 문서(Supporting associated domains)에는 Content-Type 조건이 없고 HTTPS·리다이렉트 없음만 적혀 있어요. 예전 글들은 `application/json`을 요구했다고 해요. 그래서 판단 기준은 헤더가 아니라 Apple CDN 주소가 우리 JSON을 돌려주는지예요. CDN이 못 받아 가면 Pages에서는 헤더를 못 바꾸니 다른 호스팅(헤더 설정 가능한 곳)으로 옮기는 걸 검토해요.

### `/invite` 경로 메모

`invite/index.html`은 `/invite/`로 열려요. `/invite?code=...`로 열면 GitHub Pages가 `/invite/`로 리다이렉트할 수 있어요 (쿼리 유지 여부는 배포 후 `curl -sI`로 확인). Universal Link 매칭(`/invite*`)은 리다이렉트와 무관하고, 이 리다이렉트는 브라우저 fallback 페이지에만 영향이 있어요.
