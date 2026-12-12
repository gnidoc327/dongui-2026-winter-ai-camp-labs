# 4일차: 3계층 서비스 만들고 배포하기

React나 FastAPI를 배우는 시간이 아닙니다. **이미 돌아가는 서비스 템플릿**을 띄워 보고, Kiro에게 시켜 내 주제로 바꾼 뒤 인터넷에 배포합니다.

## 서비스 구조 (3계층)

```
 [브라우저]  공장 에너지 대시보드
     │
 ① 화면 계층   Next.js (React)                       service/src/app/page.tsx, components/
     │  fetch
 ② API 계층    Vercel Functions (서버리스)           service/src/app/api/
     │           /api/usage   → DB 조회
     │           /api/predict → Lambda 예측 호출
     │           /api/chat    → LLM (Gemini·Upstage)
     │
 ③ 데이터·모델 계층
       PostgreSQL  ── 로컬: docker compose  /  배포: Neon
       예측 모델   ── Docker 이미지 → AWS Lambda (로컬: Floci)
       파일 보관   ── S3 (로컬: Floci)
```

| 계층 | 로컬(내 노트북) | 배포(인터넷) | 무료 여부 |
|---|---|---|---|
| 화면·API | `npm run dev` | Vercel (GitHub 연결) | Hobby 플랜 무료(개인·비상업) |
| DB | docker compose 의 PostgreSQL | Vercel 에서 만드는 DB (Neon 제공, 따로 가입 없음) | 무료 플랜 |
| 예측 모델 | Floci (로컬 AWS) | AWS Lambda | 과정 AWS 계정 |
| LLM | Ollama 또는 Gemini·Upstage | Gemini·Upstage | 무료 등급 |

### 같은 역할, 다른 선택지

| 역할 | 이 템플릿 | 오픈소스로 직접 | AWS에서 |
|---|---|---|---|
| 화면·API 호스팅 | Vercel | Next.js를 Docker로 직접 실행 | Amplify Hosting, Lambda + API Gateway |
| DB (PostgreSQL) | Vercel DB (Neon 제공) | PostgreSQL 직접 설치, Neon·Supabase (오픈소스) | RDS for PostgreSQL, Aurora Serverless v2 |
| 예측 모델 서버 | Lambda (Docker 이미지) | Docker 컨테이너 직접 실행 | Lambda, ECS·Fargate |
| 파일 저장 | S3 (로컬은 Floci) | Floci (로컬 AWS 에뮬레이터) | S3 |

Neon은 쓰지 않을 때 자동으로 멈추고 요청이 오면 켜지는 **서버리스 PostgreSQL**입니다(Apache-2.0 오픈소스). Vercel 화면에서 만들면 Vercel 계정만으로 쓸 수 있습니다. AWS에서 가장 비슷한 것은 Aurora Serverless v2입니다.

## 1. 로컬에서 띄우기 (약 10분)

준비: 1일차 세팅(Docker Desktop, Node.js, uv)이 끝나 있어야 합니다. 명령은 모두 `labs` 폴더 기준입니다.

```bash
cd labs/day4
docker compose up -d                       # PostgreSQL + Floci 실행

cd ..                                      # labs 폴더로
uv run python tools/generate_power.py      # 수업용 데이터 (이미 했으면 건너뜀)
uv run python day4/db/load_to_postgres.py   # DB에 넣기 (약 5초)

cd day4/lambda
bash deploy_floci.sh                       # 예측 모델 Lambda 배포 (처음 2~3분)
#   → 마지막에 나오는 PREDICT_URL=... 줄을 복사

cd ../service
cp .env.example .env.local                 # 설정 파일 만들기
#   .env.local 을 열어 PREDICT_URL 과 LLM 키를 넣는다 (키가 없으면 LLM_PROVIDER=ollama)
npm install
npm run dev                                # http://localhost:3000
```

확인할 것

| 화면 | 정상이면 |
|---|---|
| 공장 전체 전력 | 그래프와 설비별 표가 나옴 (역률 80% 미만은 주황색) |
| 사용량 예측 | "예측하기" → 예측 kW 와 실제 kW (2025-04-09 14시: 예측 121.8, 실제 126.8) |
| 에너지 도우미 | "지난주 전기를 가장 많이 쓴 설비는?" → 표와 같은 답 |

## 2. 인터넷에 배포하기 [검증 필요: 실제 Vercel·Neon·AWS 계정으로는 아직 돌려 보지 않음]

### 2-1. GitHub에 올리기

1. GitHub에서 **새 저장소(Private)** 를 만듭니다.
2. `service` 폴더를 그 저장소로 올립니다(Kiro에게 "service 폴더를 새 GitHub 저장소로 올려 줘"라고 시켜도 됩니다).
   - `.env.local` 은 올라가지 않습니다(`.gitignore`). **키가 GitHub에 올라가면 바로 폐기하고 새로 발급**하세요.

### 2-2. Vercel에서 가져오기

1. https://vercel.com 에 GitHub 계정으로 가입(Hobby, 무료) → **Add New → Project** → 방금 만든 저장소 **Import**.
2. Framework는 Next.js로 자동 인식됩니다. **Deploy**.

### 2-3. DB 만들기 (Vercel 안에서, 따로 가입 없음)

1. Vercel 프로젝트 → **Storage** → **Create Database** → **Neon**(Postgres) → 무료 플랜으로 만들고 프로젝트에 연결.
2. 연결하면 `DATABASE_URL` 환경변수가 자동으로 들어갑니다. Vercel 프로젝트 Settings → Environment Variables 에서 값을 복사해 둡니다.
3. 내 노트북에서 Neon 에 데이터를 넣습니다.

```bash
cd labs
DATABASE_URL="복사한 주소" uv run python day4/db/load_to_postgres.py
```

### 2-4. 예측 모델 (AWS Lambda)

```bash
cd labs/day4/lambda
REGION=ap-northeast-2 bash deploy_aws.sh     # 마지막에 나오는 PREDICT_URL 복사
```

- 과정용 AWS 계정에 ECR·Lambda·IAM 권한이 있어야 합니다. 권한이 없으면 강사 시연으로 대신합니다.
- Kiro Powers(MCP)를 연결했다면 Kiro에게 "power-predict Lambda 함수의 상태와 함수 URL 을 알려 줘"처럼 물어볼 수 있습니다.

### 2-5. 환경변수 넣고 다시 배포

Vercel 프로젝트 Settings → Environment Variables 에 넣고 **Redeploy**.

| 이름 | 값 |
|---|---|
| `DATABASE_URL` | Neon 이 자동으로 넣음 |
| `PREDICT_URL` | 2-4 의 Lambda 함수 URL |
| `LLM_PROVIDER` | `gemini` 또는 `upstage` (Vercel 에서는 `ollama` 불가) |
| `GOOGLE_GENERATIVE_AI_API_KEY` | Gemini 키 |
| `UPSTAGE_API_KEY` | Upstage 키 (Upstage 를 쓸 때만) |

## 3. 키 관리 규칙

- 키는 **`.env.local`(로컬)과 Vercel 환경변수(배포)** 에만 둡니다. 코드, 노트북, 슬랙, GitHub 에 붙여 넣지 않습니다.
- 키는 **API 계층(서버)** 에서만 읽습니다(`src/app/api/chat/route.ts`). 화면 코드(`components/`)에 넣으면 누구나 브라우저에서 볼 수 있습니다.
- 배포한 주소는 누구나 열 수 있습니다. **원본 데이터는 올리지 말고 집계 결과만** 보여 줍니다.
- 다 쓴 AWS 자원은 지웁니다(`deploy_aws.sh` 마지막 줄의 명령).

## 4. 개인 미니 프로젝트: Kiro로 바꾸기

먼저 Kiro **Specs**로 무엇을 바꿀지 정하고(요구사항 → 설계 → 작업), 작업 목록대로 Kiro에게 시킵니다. 예:

| 바꾸고 싶은 것 | Kiro에게 |
|---|---|
| 그래프 | "공장 전체 대신 설비를 골라 볼 수 있게 드롭다운을 추가해 줘" |
| 새 API | "/api/cost 를 만들어 시간대별 요금(경부하·중간·최대부하)을 계산해 줘. 단가는 labs/common/tariff.py 와 같게" |
| 예측 | "예측 화면에서 하루 24시간을 한 번에 예측해 그래프로 보여 줘" |
| 챗봇 | "챗봇이 역률이 낮은 설비를 물으면 표의 숫자로 답하게 instructions 를 고쳐 줘" |
| 디자인 | "카드 색과 글자 크기를 공장 관제 화면처럼 바꿔 줘" |

바꾼 뒤 `npm run build` 가 통과하는지 확인하고 GitHub 에 올리면 Vercel 이 자동으로 다시 배포합니다.

## 문제 해결

| 증상 | 해결 |
|---|---|
| 화면에 "DB에 연결하지 못했습니다" | `docker compose ps` 로 postgres 가 떠 있는지, `load_to_postgres.py` 를 돌렸는지 |
| "PREDICT_URL 이 설정되지 않았습니다" | `.env.local` 에 PREDICT_URL 넣고 `npm run dev` 다시 실행 |
| 예측 서버 오류 / 연결 실패 | `docker compose ps` 로 floci 확인 → `bash deploy_floci.sh` 다시 실행 (Floci 를 껐다 켜면 함수가 사라짐) |
| 챗봇 "API_KEY 가 없습니다" | `.env.local` 에 키 넣기, 또는 `LLM_PROVIDER=ollama` (로컬만) |
| `docker push` 실패 (HTTPS 오류) | Floci 를 이 폴더의 docker-compose 로 띄웠는지 확인 (`FLOCI_SERVICES_ECR_URI_STYLE=path` 필요) |

## 확인 상태 (2026-12-12, 맥 M1 · Rancher Desktop Docker 29)

| 항목 | 결과 |
|---|---|
| `npm run build`, `npm run lint` | 통과 |
| 로컬 DB 적재 | 46,813행, 약 4초 |
| Lambda 이미지 빌드 → Floci ECR push → 함수 생성 → 함수 URL 호출 | 성공 (이미지 약 1.3GB, 배포 약 13초) |
| `/api/usage`, `/api/predict`(Floci), `/api/chat`(Ollama) | 동작 |
| 키 없을 때 `/api/chat` | 발급 주소가 담긴 오류(500) |
| Vercel·Neon·실제 AWS 배포, Gemini·Upstage 실제 호출, Windows(WSL) | **검증 필요** |
