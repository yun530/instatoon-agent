---
name: vercel-deploy
description: 인스타툰 Deep Dive 사이트를 Vercel에 배포하고 공유 링크를 반환하는 스킬. 사용자가 "배포해줘", "링크 만들어줘", "사이트 올려줘", "Vercel에 올려줘", "인스타에 올릴 링크"를 언급할 때 반드시 사용할 것. 새 에피소드 완료 후 site-builder가 사이트를 재생성한 직후 자동으로 호출할 것.
---

# Vercel Deploy Skill

인스타툰 Deep Dive 아카이브 사이트(`/output/site/`)를 Vercel에 배포해 공유 가능한 URL을 만든다.

## 배포 디렉토리

항상 `<project-root>/output/site/`를 기준으로 배포한다.
`<project-root>`는 `checkpoint.json`이 있는 디렉토리.

## 단계별 실행

### 1. 사전 확인

```bash
# Vercel CLI 설치 확인
vercel --version
```

설치 안 됐으면:
```bash
npm install -g vercel
```

npm도 없으면 사용자에게 안내:
> "Node.js가 필요해요. https://nodejs.org 에서 설치 후 다시 시도해주세요."

### 2. 로그인 확인

```bash
vercel whoami
```

로그인 안 됐으면:
```bash
vercel login
```
→ 브라우저가 열리면 사용자에게 "브라우저에서 로그인해주세요" 안내.

### 3. vercel.json 생성 (없을 때만)

`/output/site/vercel.json`이 없으면 생성:

```json
{
  "cleanUrls": true,
  "trailingSlash": false
}
```

`cleanUrls: true`를 쓰면 `ep1.html` 대신 `/ep1`으로 깔끔한 URL이 된다.

### 4. 배포

```bash
cd <project-root>/output/site && vercel --prod --yes
```

`--yes`는 대화형 질문을 건너뛴다. 처음 배포 시 Vercel이 프로젝트 이름을 물으면 기본값(`instatoon-deepdive` 권장)을 사용한다.

### 5. URL 추출 및 반환

배포 성공 시 stdout에 `https://...vercel.app` 형태의 URL이 출력된다.
이 URL을 사용자에게 명확하게 전달:

```
✅ 배포 완료!

🔗 공유 링크: https://instatoon-deepdive.vercel.app

인스타 프로필 링크나 DM에 이 URL을 넣으면 돼요.
새 에피소드가 올라올 때마다 같은 URL에서 자동 업데이트돼요.
```

## 재배포 (에피소드 추가 후)

새 에피소드가 추가되면 site-builder가 사이트를 재생성한 뒤 이 스킬을 호출한다.
이미 로그인·설정이 완료된 상태라면 4번 배포 단계만 실행하면 된다.

## 오류 처리

| 오류 메시지 | 원인 | 해결 |
|---|---|---|
| `command not found: vercel` | CLI 미설치 | `npm install -g vercel` |
| `Error: Not authenticated` | 로그인 필요 | `vercel login` |
| `No such file or directory: output/site` | 사이트 미생성 | site-builder 먼저 실행 |
| `Rate limit exceeded` | 무료 한도 초과 | 잠시 후 재시도 또는 Vercel 대시보드 확인 |

## 참고

- Vercel 무료 플랜으로 충분 (정적 HTML 사이트).
- 프로젝트는 이미 연결됨 (yun530s-projects/site). `.vercel/` 디렉토리가 있으므로 `vercel link` 불필요.
- 프로덕션 URL: `https://site-delta-ten-67.vercel.app`
- 배포 기록은 `vercel ls`로 확인 가능.
