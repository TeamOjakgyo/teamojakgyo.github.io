# teamojakgyo.github.io

오작교 초대 링크(`https://teamojakgyo.github.io/invite?code=XXXXXX`)용 GitHub Pages 파일이에요. 앱·DB 레포와 따로, public 레포로 둬요.

## 파일

| 파일 | 역할 |
| --- | --- |
| `.nojekyll` | Jekyll 끄기. 안 끄면 `.well-known/` 같은 점으로 시작하는 폴더가 배포에서 빠져요 |
| `.well-known/apple-app-site-association` | iOS Universal Link. `/invite*`, `/auth/confirm*` 경로를 앱이 열어요. 확장자 없음 |
| `.well-known/assetlinks.json` | Android App Links 자리표시 (지금은 `[]`). Android 앱 패키지명·서명 SHA-256이 정해지면 채워요 |
| `auth/confirm/index.html` | 가입 확인 메일 링크(`/auth/confirm?token_hash=...&type=signup`)가 앱으로 안 열릴 때 보이는 페이지. 앱에서 열거나 메일의 6자리 코드를 입력하라는 안내만. 토큰 검증·표시·외부 전송·외부 스크립트 없음 |
| `invite/index.html` | 앱이 없거나 링크가 앱으로 안 열릴 때 보이는 페이지. `code`를 크게 보여주고 복사 버튼, 설치 안내 자리. 외부 스크립트·추적 없음 |

## 세팅

1. GitHub에 `teamojakgyo.github.io` 레포를 **public**으로 만들어요 (Organization 이름과 같아야 `https://teamojakgyo.github.io/` 루트로 배포돼요).
2. 이 폴더 파일을 그대로 `main` 브랜치 루트에 올려요.
3. 레포 Settings → Pages → Source: Deploy from a branch, Branch: `main` / `/ (root)` → Save.
4. Team ID: `.well-known/apple-app-site-association`의 appIDs는 Team ID `QPURQ484K2`로 채워져 있어요 (`"QPURQ484K2.com.ojakgyo.app"`). 앱 쪽 iOS 레포 xcconfig 한 곳과 같은 값이에요. Team ID나 Bundle ID가 바뀌면 여기도 같이 바꿔요.
5. 앱에 Associated Domains 추가: `applinks:teamojakgyo.github.io`.

## 확인

```sh
curl -sI https://teamojakgyo.github.io/.well-known/apple-app-site-association   # 200, 리다이렉트 없음
curl -s  https://teamojakgyo.github.io/.well-known/apple-app-site-association   # JSON 그대로
curl -s  https://app-site-association.cdn-apple.com/a/v1/teamojakgyo.github.io  # Apple CDN이 받아 간 내용
curl -sI "https://teamojakgyo.github.io/invite?code=ABC234"                     # 페이지 응답
```

- iOS 14부터 기기는 우리 서버가 아니라 Apple CDN에서 파일을 받아요. CDN은 24시간 안에 새로 받아 가고, 기기는 설치 뒤 대략 주 1회 확인해요. 파일을 바꾸면 위 CDN 주소로 반영됐는지 먼저 봐요.
- Apple 문서 조건은 `https://` + 유효한 인증서 + 리다이렉트 없음이에요. 개발 중에 CDN을 건너뛰려면 앱 entitlement를 `applinks:teamojakgyo.github.io?mode=developer`로 써요 (기기 개발자 설정 필요).

### Content-Type 메모

GitHub Pages는 확장자 없는 파일을 `application/octet-stream`으로 주는 것으로 알려져 있어요 (확인 필요: 배포 후 위 `curl -sI`로 실제 헤더 확인). 지금 Apple 문서(Supporting associated domains)에는 Content-Type 조건이 없고 HTTPS·리다이렉트 없음만 적혀 있어요. 예전 글들은 `application/json`을 요구했다고 해요. 그래서 판단 기준은 헤더가 아니라 Apple CDN 주소가 우리 JSON을 돌려주는지예요. CDN이 못 받아 가면 Pages에서는 헤더를 못 바꾸니 다른 호스팅(헤더 설정 가능한 곳)으로 옮기는 걸 검토해요.

### `/invite` 경로 메모

`invite/index.html`은 `/invite/`로 열려요. `/invite?code=...`로 열면 GitHub Pages가 `/invite/`로 리다이렉트할 수 있어요 (쿼리 유지 여부는 배포 후 `curl -sI`로 확인). Universal Link 매칭(`/invite*`)은 리다이렉트와 무관하고, 이 리다이렉트는 브라우저 fallback 페이지에만 영향이 있어요.
