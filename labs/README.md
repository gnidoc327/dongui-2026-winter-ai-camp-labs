# labs — 일자별 실습 자료

동의대 2026 동계 AI 교육의 실습 코드·노트북·데이터를 일자별로 정리합니다.
강의가 확정되면 이 구조에 맞춰 채웁니다.

## 구성

| 폴더 | 내용 |
|---|---|
| `00_check_notebook.ipynb` | 노트북 환경 확인 (Jupyter·Kiro IDE) |
| `day1/` | 1-5 자율 미션(Gradio), 1-6 AI·머신러닝 기초 |
| `day2/` | 2-1 센서 데이터·Steering, 2-2 탐색·요금, 2-3 LLM, 2-4 예측·Hooks, 2-5 이상탐지, 2-6 LLM 리포트·도구 호출 |
| `day3/` | 3-1 딥러닝, 3-2 임베딩·pgvector·S3, 3-3 RAG, 3-4·3-5 멀티에이전트, 3-6 증류 (`docker compose up -d`, `ollama pull bge-m3` 필요) |
| `day4/` | 3계층 서비스 템플릿 (Next.js + AI SDK, PostgreSQL/Neon, Lambda/Floci) — `day4/README.md` |
| `day5/` | 5-2 MES·ERP 연계와 원가 정산 |
| `examples/` | 예제 프로젝트 6개 (Gradio) |
| `common/` | 데이터·요금·LLM·임베딩·벡터DB·에이전트·증류 공통 함수 |
| `tools/` | 데이터 생성기, 예측 점검(Hook용) |
| `data/` | 수업용 데이터(생성), 데이톤 데이터(받은 경우), RAG 문서, 증류 학습 자료 |
| `.kiro/` | 기본 Steering 규칙, 예측 점검 Hook |


## 실습 환경

| 파일 | 내용 |
|---|---|
| `pyproject.toml`, `uv.lock`, `.python-version` | 실습 패키지 목록(uv). Linux(WSL)에서는 CPU용 torch를 받도록 설정 |
| `check.py`, `_check.py` | 개발환경 점검(`check.py`는 오래된 Python에서도 버전 오류를 분명히 띄우는 시작 파일, 실제 점검은 `_check.py`): OS·메모리·저장 공간 / Python·패키지 / Kiro·Node.js·MCP / Ollama / AWS CLI·데이터. `uv run check.py` |

세팅 절차는 [../guides/setup-guide.md](../guides/setup-guide.md).

## 노트북 작성 규칙

- **위에서부터 그대로 실행하면 끝까지 동작**하게 만듭니다. 빈칸, `# TODO`, 일부러 비워 둔 코드는 두지 않습니다.
- 바꿔 볼 만한 곳은 셀 위 마크다운에 **"🔧 바꿔 보기"** 로 안내합니다. 예: "기간을 1주 → 1달로 바꾸면 예측 오차가 어떻게 달라질까요?"
- 바꿀 값은 셀 맨 위 대문자 변수로 모읍니다(`WINDOW = 24`, `THRESHOLD = 3.0`). 학생은 숫자만 바꿔 다시 실행합니다.
- 교시 구성은 **개념 10~20분 + 실습 30~40분**입니다. 노트북 기본 부분은 실행 시간 포함 30분 안에 끝나게 합니다.
- 노트북 끝에 **"더 해 보기"** 절을 둡니다. 기본 실습을 일찍 끝낸 학생이 쉬는 시간이나 남는 시간에 이어서 할 수 있는 확장 과제입니다(없어도 다음 교시 진행에 지장 없게).

## 규칙

- 폴더는 `day{일차}/` 로 고정하고, 파일명은 `{일차}_{순번}_{주제}` (예: `2_01_preprocessing.ipynb`).
- 각 실습 폴더에는 **무엇을 하는 실습인지, 실행 순서, 필요한 패키지**를 적은 `README.md`를 둡니다.
- 데이터는 `data/` 아래에 둡니다. 수업용 전력 데이터는 `uv run python tools/generate_power.py`로 만듭니다.
- 학생이 그대로 실행할 수 있도록 경로는 상대 경로만 사용합니다.
- 수강생 PC가 Windows일 수 있으므로, 개발환경 통일 방식이 정해지기 전까지는 bash 전용 명령·경로 구분자에 의존하지 않게 작성하고 파일은 UTF-8로 읽고 씁니다.

