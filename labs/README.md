# labs — 실습 자료

공장 전력 데이터로 머신러닝, LLM, RAG, 멀티에이전트를 실습하고 서비스로 배포까지 해 봅니다.
노트북은 위에서부터 **그대로 실행하면 끝까지 돕니다.** 빈칸 채우기는 없고, 바꿔 볼 곳은 "🔧 바꿔 보기"로 안내합니다.

## 빠른 시작: 그대로 복사해 붙여 넣기

Windows는 **Ubuntu(WSL2) 창**, macOS는 **터미널**에서 실행합니다. 회색 상자를 통째로 복사해 붙여 넣고 Enter.

```bash
cd ~
git clone https://github.com/gnidoc327/dongui-2026-winter-ai-camp-labs.git
cd dongui-2026-winter-ai-camp-labs/labs
bash setup.sh
```

`setup.sh`가 컴퓨터·Python·pip를 확인하고, 실습용 Python 3.12와 패키지, 실습 데이터, Ollama 모델까지 준비한 뒤 JupyterLab을 띄웁니다.
처음엔 5~30분(대부분 모델 내려받기), 다음부터는 몇 초입니다. 자세한 내용과 문제 해결은 [세팅 가이드 2단계](../guides/setup-guide.md#빠른-길-setupsh-한-번-권장).

![setup.sh가 끝난 화면. 1일차 첫 시간에는 Kiro·API 키 줄이 [실패]·[주의]로 나오는 게 정상](../guides/img/setup-02-end.jpg)

다음에 노트북을 다시 열 때:

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
uv run jupyter lab
```

- 셀을 고르고 **Shift + Enter**로 실행합니다. 끝낼 때는 터미널에서 `Ctrl + C` 두 번.
- Kiro IDE로 열어도 됩니다(커널은 `.venv` 선택). [세팅 가이드 '실습 노트북 여는 법'](../guides/setup-guide.md#실습-노트북-여는-법)
- Python 파일은 항상 **`uv run ...`** 으로 실행합니다. `python3 파일.py`는 컴퓨터에 원래 있던 오래된 Python을 씁니다.

![JupyterLab에서 2-2 노트북을 실행한 화면. 왼쪽이 파일 목록, 오른쪽이 셀과 실행 결과(그래프)](img/notebook-run.jpg)

## 수업 전에 할 일

| 언제까지 | 할 일 | 크기·시간 |
|---|---|---|
| 1일차(12/28) | 충전기, 저장 공간 20GB 비우기. Windows는 가능하면 WSL2 설치까지 미리 ([세팅 가이드 1단계](../guides/setup-guide.md)) | 재부팅 포함 30분 |
| 2일차(12/29) | `.env`에 Gemini 또는 Upstage API 키 넣기 (가이드 4-2) | 5분 |
| 3일차(12/30) | Docker Desktop 실행, `bash setup.sh` 한 번 더(모델 `bge-m3` 확인), `cd day3 && docker compose up -d` | 이미지 약 1GB |
| 4일차(1/4) | GitHub 가입, `brew install gh && gh auth login`, Vercel 가입(GitHub로) | 10분 |
| 5일차(1/5) | 팀에서 해 보고 싶은 주제 생각해 오기 ([주제 10선](../guides/project-topics.md)) | |

## 실제로 돌려 본 결과 (강사 맥 M1, 로컬 `gemma3:4b`)

노트북 16개를 새로 받은 저장소에서 처음부터 실행해 모두 끝까지 돌았습니다(노트북당 3~40초). 내 결과가 아래와 크게 다르면 데이터를 다시 만들어 보세요(`uv run python tools/generate_power.py`).

| 노트북 | 이렇게 나오면 정상 |
|---|---|
| 1-6 | 깊이 제한 없는 트리: 학습 오차 0.00, 평가 오차 2.5kW 이상 (과적합) |
| 2-4 | 평균 오차(MAE): 평균값 41.85 / 지난주 같은 시각 6.18 / 트리 5.40kW |
| 2-5 | IsolationForest가 고장 정지·역률 저하를 잡고, 순간 과부하는 1시간 데이터로는 못 잡음 |
| 3-1 | 신경망 MAE 약 5.3, 트리와 평균 내면 약 5.1kW |
| 3-2 | 그래프 검색 맞힌 개수: A(로컬 LLM 설명문) 1/5, B(코드가 계산한 특징) 5/5 |
| 3-3 | RAG 없이는 없는 날짜를 지어내고, RAG로는 "86% → 68%, 진상 콘덴서 이상"과 근거 번호 |
| 3-6 | 스승과 같은 판단: 학습 전 43% → 임베딩 제자 85%(처음 보는 말투 67%), 판단 시간 0.7초 → 0.02초 |
| 5-2 | 3월 개당 전기원가: 브래킷 38.7 / 커버 50.2 / 하우징 63.2원 |

LLM 답 문장은 실행할 때마다, 그리고 모델(Gemini·Upstage·Ollama)마다 조금씩 다릅니다. 숫자는 코드가 계산하므로 같아야 합니다.

## 노트북 순서

| 날짜 | 노트북 | 내용 |
|---|---|---|
| 1일차 | `00_check_notebook` | 노트북이 실습 환경(`.venv`)으로 도는지 확인 |
| | `day1/1_05_missions` | 먼저 끝난 사람: 로컬·클라우드 LLM, Kiro로 그래프, Gradio 화면 |
| | `day1/1_06_ml_basics` | 학습·평가 나누기, 과적합 |
| 2일차 | `day2/2_01_sensor_data` | 5초 → 1분 → 1시간 리샘플링, 결측치, **Kiro Steering** |
| | `day2/2_02_eda_cost` | 설비별·시간대별 사용량, 전기요금·탄소 |
| | `day2/2_03_llm_basics` | LLM에 역할 주기, temperature, 데이터·그래프 읽히기 |
| | `day2/2_04_forecast` | 사용량 예측(베이스라인 → 트리 모델), 다음 달 요금, **Kiro Hooks** |
| | `day2/2_05_anomaly` | 이상탐지(z-점수, IsolationForest), 정답표로 채점 |
| | `day2/2_06_llm_report` | JSON으로 답 받기, 도구 호출, 일일 리포트 |
| 3일차 | `day3/3_01_deep_learning` | 신경망으로 예측, 트리 모델과 비교 |
| | `day3/3_02_embedding` | 임베딩(bge-m3), 벡터 DB(PostgreSQL+pgvector), S3, **그래프 이미지 임베딩**(그림을 말로 찾기) |
| | `day3/3_03_rag` | RAG: 문서를 찾아 근거와 함께 답하기 |
| | `day3/3_04_multi_agent` | 에이전트 = LLM + 도구(예측·이상탐지·검색) + 반복, 전문가 세 명 |
| | `day3/3_05_multi_agent_team` | 지휘자와 전문가 팀, 채팅 화면 |
| | `day3/3_06_distill` | 증류: 큰 모델의 판단을 작은 모델에게 |
| 4일차 | `day4/` | 서비스 템플릿(화면·API, DB, 예측 모델, S3) 배포, Kiro Specs 예시 — [`day4/README.md`](day4/README.md) |
| 5일차 | `day5/mini_share.md` | 1교시 미니 프로젝트 공유 발표 틀 (4일차 끝에 채워 슬랙에) |
| | `day5/5_02_mes_erp` | 전력 × 생산(MES) → 제품 원가(ERP) |
| | `examples/` | 예제 프로젝트 6개 — [`examples/README.md`](examples/README.md) |

3일차 전에는 `day3` 폴더에서 `docker compose up -d`를 실행해 둡니다(PostgreSQL, 로컬 AWS).

## 폴더

| 폴더·파일 | 내용 |
|---|---|
| `setup.sh` | 실습 준비 한 번에 (여러 번 실행해도 됨, 기록은 `setup.log`) |
| `check.py` | 개발환경 점검 `uv run check.py` — 맨 아래 요약 줄을 현황판에 |
| `common/` | 노트북이 같이 쓰는 함수: 데이터 읽기, 요금 계산, LLM, 임베딩, 벡터 DB, 에이전트, 증류 |
| `tools/` | 수업용 데이터 생성기, 예측 점검(Hook용) |
| `data/` | 수업용 데이터(생성), RAG 문서, 증류 학습 자료. 프로젝트 데이터는 `data/power_daton/`에 |
| `.env` | LLM 설정과 API 키 (git에 올라가지 않음. 절대 공유하지 않기) |
| `.kiro/` | Kiro Steering 규칙, Hook 예시 |

## 안 될 때

| 증상 | 해결 |
|---|---|
| `setup.sh`가 `❌`로 멈춤 | 메시지대로 고친 뒤 `bash setup.sh` 다시. 안 되면 화면과 `setup.log`를 강사에게 |
| `SyntaxError`, `No module named ...`, `externally-managed-environment` | `python3`·`pip`로 실행한 것입니다. `uv run ...`으로 실행하거나 노트북은 `.venv` 커널로 |
| `[안내] ... 로컬 ollama(...)로 대신 답합니다` | 오류가 아닙니다. `.env`에 키가 아직 없어 로컬 모델이 대신 답하는 중. 키를 넣으면(가이드 4-2) 사라집니다 |
| 그 안내 뒤 `model "gemma3:4b" not found` | 로컬 모델을 아직 안 받았습니다. `bash setup.sh` 다시(또는 `ollama pull gemma3:4b`) |
| `.env`에 키를 넣었는데 반영이 안 됨 | 노트북 메뉴 Kernel → Restart Kernel 후 다시 실행 |
| 그 안내 뒤 `Connection error` | Ollama가 꺼져 있습니다. macOS는 Ollama 앱 실행, Windows는 Ubuntu 창 하나 더 열어 `ollama serve`. 또는 키를 넣기 |
| `LLMConfigError: GEMINI_API_KEY ...` | `provider="gemini"`처럼 직접 고른 셀입니다. `.env`에 그 키를 넣기(가이드 4-2) |
| `[안내] ... upstage로 대신 답합니다` | Gemini 키가 없어 Upstage가 답하는 중(이미지는 로컬 모델로). 계속 Upstage를 쓰려면 `.env`의 `LLM_PROVIDER=upstage` |
| 노트북 셀이 `[*]`에서 오래 멈춤 | 로컬 모델을 처음 부르는 중입니다. 1~2분 기다리기 |
| `connection refused` (3일차) | `day3` 폴더에서 `docker compose up -d` (Docker Desktop이 켜져 있어야 함) |
| 그래프 한글이 네모(□)로 나옴 | 셀 맨 위의 `import koreanize_matplotlib`을 먼저 실행 |
| 폴더를 옮긴 뒤 이상함 | `rm -rf .venv` 후 `bash setup.sh` |
| WSL에서 브라우저가 안 열림 | 터미널의 `http://localhost:8888/lab?token=...` 주소를 Windows 브라우저에 붙여 넣기 |
