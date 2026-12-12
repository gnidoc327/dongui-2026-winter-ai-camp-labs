---
inclusion: always
---

# 동의대 동계 AI 교육 실습 규칙

Kiro는 이 폴더(labs)에서 일할 때 항상 아래 규칙을 따른다.

## 언어

- 설명, 주석, 화면 문구, 그래프 제목은 **한국어**로 쓴다.
- 학생은 개발자가 아니다. 어려운 용어는 처음 나올 때 한 줄로 풀어서 설명한다.

## 실행 환경

- Python은 항상 `uv run ...` 으로 실행한다. `python3`, `pip install` 을 직접 쓰지 않는다.
- 패키지가 필요하면 `uv pip install 패키지이름` 을 쓴다. `uv add` 는 쓰지 않는다(`pyproject.toml`·`uv.lock` 이 바뀌어 나중에 `git pull` 이 충돌한다).
- 그래프에는 `import koreanize_matplotlib` 를 넣어 한글이 깨지지 않게 한다.

## 데이터

- 수업용 전력 데이터는 `data/power/` 에 있다. 없으면 `uv run python tools/generate_power.py` 로 만든다.
- 데이터는 `common.data` 의 함수로 불러온다: `load_power("1h" | "1min" | "5s", source="sim" | "daton")`, `load_anomalies()`, `load_production()`.
- 요금·탄소는 `common.tariff.add_cost(df)` 를 쓴다.
- 열 이름: `equipment_id, equipment, ts, active_kw, peak_kw, energy_kwh, power_factor(%), reactive_kvar, voltage_v, current_a`

## LLM

- LLM 호출은 `common.llm` 의 `chat()`, `chat_json()` 을 쓴다. 공급자는 `.env` 의 `LLM_PROVIDER` 로 정한다.
- **원본 데이터를 LLM에 그대로 보내지 않는다.** 집계한 숫자만 보낸다.
- API 키를 코드에 직접 쓰지 않는다. `.env` 에만 둔다.

## 코드 스타일

- 노트북은 위에서부터 그대로 실행하면 끝까지 돌게 만든다.
- 바꿔 볼 값은 셀 맨 위 대문자 변수로 모은다 (`EQUIP = "PM-3"`).
