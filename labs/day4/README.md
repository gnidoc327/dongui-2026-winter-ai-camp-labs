# 4일차: 3계층 서비스 만들고 배포하기

React나 FastAPI를 배우는 시간이 아닙니다. **이미 돌아가는 서비스 템플릿**을 띄워 보고, Kiro에게 시켜 내 주제로 바꾼 뒤 인터넷에 배포합니다.

## 오늘 나오는 말 (한 줄 설명)

| 말 | 뜻 |
|---|---|
| git / GitHub | 파일의 바뀐 기록을 남기는 도구 / 그 기록을 인터넷에 올려 두는 곳. Vercel이 여기서 코드를 가져갑니다 |
| 배포 | 내 노트북에서 돌던 것을 인터넷 주소로 누구나 열 수 있게 올리는 것 |
| 서버리스 | 서버 컴퓨터를 직접 켜 두지 않고, 요청이 올 때만 잠깐 실행되고 쓴 만큼만 내는 방식 |
| 환경변수 | 코드 밖에 두는 설정 값(키, 주소). 로컬은 `.env.local`, 배포는 Vercel 화면에 넣습니다 |
| fetch | 화면이 API 주소로 데이터를 달라고 요청하는 것 |
| Docker 이미지 | 프로그램과 필요한 것 전부를 한 덩어리로 묶은 것. 어디서나 똑같이 돕니다 |
| ECR / Lambda / 함수 URL | AWS의 이미지 보관소 / 요청이 오면 이미지를 실행하는 서버리스 서비스 / 그 함수를 부르는 인터넷 주소 |
| 에뮬레이터 (Floci) | 진짜 AWS 대신 내 노트북에서 AWS처럼 대답해 주는 프로그램 |
| Redeploy | 환경변수를 바꾼 뒤 Vercel에서 다시 배포하는 버튼 |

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
       모델 파일   ── S3 (로컬: Floci). Lambda가 켜질 때 S3에서 받아 씀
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
| 파일 저장 (모델 파일) | S3 (로컬은 Floci) | Floci (로컬 AWS 에뮬레이터), MinIO 대체품 | S3 |

Neon은 쓰지 않을 때 자동으로 멈추고 요청이 오면 켜지는 **서버리스 PostgreSQL**입니다(Apache-2.0 오픈소스). Vercel 화면에서 만들면 Vercel 계정만으로 쓸 수 있습니다. AWS에서 가장 비슷한 것은 Aurora Serverless v2입니다.

## 1. 로컬에서 띄우기 (약 10분)

준비: 1일차 세팅(Docker Desktop, Node.js, uv)이 끝나 있어야 합니다. 아래를 위에서부터 그대로 실행합니다.

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
(cd day3 && docker compose down)            # 3일차 것을 끄기 (Floci 포트 4566이 겹침)
(cd day4 && docker compose up -d)           # PostgreSQL + Floci 실행
uv run python day4/db/load_to_postgres.py   # DB에 넣기 (약 4초)
bash day4/lambda/deploy_floci.sh            # 예측 모델 Lambda 배포 (처음 2~3분, 다음부터 약 13초)
#   → 마지막에 나오는 PREDICT_URL=... 줄을 복사

cd day4/service
cp .env.example .env.local                  # 설정 파일 만들기
#   .env.local 을 열어 PREDICT_URL 과 LLM 키를 넣는다 (키가 없으면 LLM_PROVIDER=ollama)
npm install
npm run dev                                 # http://localhost:3000
```

> **Gemini 키 이름 주의**: 노트북(`labs/.env`)에서는 `GEMINI_API_KEY`, 이 서비스(`.env.local`, Vercel)에서는 **`GOOGLE_GENERATIVE_AI_API_KEY`** 입니다. 값은 같은 키를 넣습니다.

확인할 것

| 화면 | 정상이면 |
|---|---|
| 공장 전체 전력 | 그래프와 설비별 표가 나옴 (역률 80% 미만은 주황색) |
| 사용량 예측 | "예측하기" → 예측 kW 와 실제 kW (2025-04-09 14시: 예측 121.8, 실제 126.8) |
| 예측 아래 "모델:" 줄 | `s3://power-models/models/` (S3에서 모델을 받음) |
| 에너지 도우미 | "지난주 전기를 가장 많이 쓴 설비는?" → 표와 같은 답 |

### 1-1. 모델만 바꾸기: S3 연동 (약 1분)

예측 모델 파일(`model.joblib`)은 Docker 이미지 안에도 있지만, 배포 스크립트가 **S3에도 올려 두고** Lambda는 켜질 때 S3에서 받아 씁니다.
그래서 모델을 다시 학습했을 때 **이미지를 새로 만들지 않고 S3에 올리기만 하면** 예측 서버가 바뀝니다.

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
MAX_ITER=50 bash day4/lambda/update_model.sh    # 일부러 덜 배운 모델 → 4월 오차 5.60 → 약 7.03kW
bash day4/lambda/update_model.sh                # 원래 설정으로 되돌리기
```

화면에서 "예측하기"를 다시 누르면 예측값과 "모델: ... 학습 시각"이 바뀝니다(2025-04-09 14시: 121.8 → 117.3kW).

| 무엇을 | 어디에 | 바꿀 때 |
|---|---|---|
| 예측 코드(`app.py`), 패키지 | Docker 이미지 → ECR | `deploy_floci.sh` (이미지 다시 만들기, 처음 2~3분) |
| 모델 파일(`model.joblib`) | S3 `power-models/models/` | `update_model.sh` (약 1분) |

## 2. 인터넷에 배포하기

### 2-1. GitHub에 올리기

`service` 폴더를 **내 프로젝트 폴더로 복사해** 나만의 비공개 저장소로 올립니다. 이후 미니 프로젝트도 이 폴더에서 합니다.

처음 한 번, GitHub 계정(https://github.com 무료 가입)과 터미널 로그인이 필요합니다.

```bash
brew install gh          # GitHub 명령 도구 (macOS·WSL 모두 Homebrew로)
gh auth login            # GitHub.com → HTTPS → Login with a web browser → 화면의 코드를 브라우저에 입력
```

```bash
cp -r ~/dongui-2026-winter-ai-camp-labs/labs/day4/service ~/my-energy-service
cd ~/my-energy-service
git init && git add . && git commit -m "첫 배포"
gh repo create my-energy-service --private --source=. --push
```

- `.env.local`, `node_modules`는 올라가지 않습니다(`.gitignore`). **키가 GitHub에 올라가면 바로 폐기하고 새로 발급**하세요.
- Kiro에게 "이 폴더를 GitHub 비공개 저장소로 올려 줘"라고 시켜도 됩니다(`gh auth login`은 먼저 해 둡니다).

### 2-2. Vercel에서 가져오기

1. https://vercel.com 에 GitHub 계정으로 가입(Hobby, 무료) → **Add New → Project** → 방금 만든 저장소 **Import**.
2. Framework는 Next.js로 자동 인식됩니다. Root Directory는 그대로(`./`) 두고 **Deploy**.

### 2-3. DB 만들기 (Vercel 안에서, 따로 가입 없음)

1. Vercel 프로젝트 → **Storage** → **Create Database** → **Neon**(Postgres) → 무료 플랜으로 만들고 프로젝트에 연결.
2. 연결하면 `DATABASE_URL` 환경변수가 자동으로 들어갑니다. Vercel 프로젝트 Settings → Environment Variables 에서 값을 복사해 둡니다.
3. 내 노트북에서 Neon 에 데이터를 넣습니다.

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
DATABASE_URL="복사한 주소" uv run python day4/db/load_to_postgres.py
```

### 2-4. 예측 모델 (AWS Lambda)

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
REGION=ap-northeast-2 bash day4/lambda/deploy_aws.sh     # 마지막에 나오는 PREDICT_URL 복사
```

- 모델 파일은 `power-predict-models-<계정번호>-<리전>` 버킷에 올라가고, Lambda에는 그 버킷의 `models/`만 읽는 권한을 줍니다. 모델만 바꿀 때는 `TARGET=aws REGION=ap-northeast-2 bash day4/lambda/update_model.sh`.
- 과정용 AWS 계정에 ECR·Lambda·IAM·S3 권한이 있어야 합니다. 권한이 없으면 강사 시연으로 대신합니다.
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

바꾼 뒤 `npm run build` 가 통과하는지 확인하고 GitHub 에 올리면(`git add . && git commit -m "바꾼 내용" && git push`) Vercel 이 자동으로 다시 배포합니다.

Specs를 처음 써 본다면 [`specs-example/`](specs-example/)의 예시(드롭다운 추가)를 Kiro 프로젝트의 `.kiro/specs/` 에 복사해 보고 시작하세요.

끝나면 [`../day5/mini_share.md`](../day5/mini_share.md)의 틀을 채워 슬랙에 올립니다. 내일(5일차) 1교시에 한 사람씩 3분 동안 보여 줍니다.

## 문제 해결

| 증상 | 해결 |
|---|---|
| 화면에 "DB에 연결하지 못했습니다" | `docker compose ps` 로 postgres 가 떠 있는지, `load_to_postgres.py` 를 돌렸는지 |
| "PREDICT_URL 이 설정되지 않았습니다" | `.env.local` 에 PREDICT_URL 넣고 `npm run dev` 다시 실행 |
| 예측 서버 오류 / 연결 실패 | `docker compose ps` 로 floci 확인 → `bash deploy_floci.sh` 다시 실행 (Floci 를 껐다 켜면 함수가 사라짐) |
| 챗봇 "API_KEY 가 없습니다" | `.env.local` 에 키 넣기, 또는 `LLM_PROVIDER=ollama` (로컬만) |
| `docker compose up -d`에서 `port is already allocated` | 3일차 것이 켜져 있습니다. `cd ../day3 && docker compose down` 후 다시 |
| `git push`에서 아이디·비밀번호를 물음 | `gh auth login`을 먼저 하고 다시 (GitHub 비밀번호로는 push가 안 됩니다) |
| 예측 아래 "모델: image" | Lambda가 S3에서 모델을 못 받아 이미지 안의 모델을 쓰는 중(예측은 됨). `bash day4/lambda/deploy_floci.sh` 다시 |
| 다시 배포했는데 예전 코드로 돎 | 배포 스크립트가 매번 새 이미지 태그를 쓰는지 확인 (`... :20261212-...`) |
| `docker push` 실패 (HTTPS 오류) | Floci 를 이 폴더의 docker-compose 로 띄웠는지 확인 (`FLOCI_SERVICES_ECR_URI_STYLE=path` 필요) |

