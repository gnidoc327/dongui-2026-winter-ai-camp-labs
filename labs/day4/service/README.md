# 공장 에너지 대시보드 (4일차 3계층 서비스 템플릿)

사용법은 실습 저장소의 `labs/day4/README.md`를 보세요 (이 폴더를 `~/my-energy-service`로 복사한 뒤에도 원래 저장소에 있습니다).

| 폴더 | 계층 | 내용 |
|---|---|---|
| `src/app/page.tsx`, `src/app/components/` | 화면 | 대시보드, 예측, 챗봇 |
| `src/app/api/` | API | `/api/usage`, `/api/predict`, `/api/chat`, `/api/check`(배포 검사) |
| `src/app/check/` | 화면 | 배포 검사 화면 (`/check`) |
| `scripts/check.mjs` | 검사 | `npm run check` (로컬) / `npm run check -- https://내주소.vercel.app` (Vercel) |
| `src/lib/` | 데이터 연결 | PostgreSQL 조회 함수, LLM 고르기(`llm.ts`) |

`AGENTS.md`는 Kiro 같은 AI 도구에게 "이 Next.js 버전의 문서를 먼저 읽어라"라고 알려 주는 파일입니다. 지우지 마세요.

배포가 안 될 때는 `/check` 화면이나 `npm run check`로 어느 계층이 문제인지 먼저 봅니다. 위에서 처음 나온 ❌부터 고칩니다.
