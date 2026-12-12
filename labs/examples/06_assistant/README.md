# 예제: 공장 에너지 AI 어시스턴트 (채팅 + 도구 호출)

주제 10선 #10 · [목록](../README.md)

## 무엇을 하나

"3월 12일에 전기 제일 많이 쓴 설비는?" 같은 질문을 하면 LLM이 집계 함수(도구)를 골라 부르고 그 결과로 답합니다. 오른쪽에 LLM이 어떤 도구를 불렀는지 보여 줍니다. (2-6 노트북의 도구 호출을 채팅 화면으로)

## 실행

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
uv run python examples/06_assistant/app.py
```

브라우저가 http://127.0.0.1:7860 을 엽니다(안 열리면 이 주소를 직접 붙여 넣기). 끝낼 때는 터미널에서 `Ctrl + C`. 다른 포트: `GRADIO_SERVER_PORT=7861 uv run python ...`

LLM은 `labs/.env`의 `LLM_PROVIDER`(gemini 권장 | upstage | ollama)를 씁니다. 작은 로컬 모델은 틀린 답을 낼 때가 있습니다.

## 화면

![예시 질문을 누른 화면: 왼쪽은 답, 오른쪽은 LLM이 부른 도구와 받은 숫자](screenshot.jpg)

- 왼쪽: 채팅 (예시 질문 버튼 4개)
- 오른쪽: LLM이 부른 도구와 결과
- 도구: `get_usage`, `get_top_equipment`, `compare_week`, `get_month_cost`, `find_unusual_days`(날짜 없이 물으면 평소와 다른 날 찾기)

## 이렇게 키워 보세요

- 도구 추가: 이상 감지 결과(예제 3), 예측(예제 2)
- 답과 함께 그래프 보여 주기
- 작은 모델이 도구를 잘못 고를 때 대응 (질문 예시 늘리기, 확인 단계)

## 데이터

기본은 수업용 데이터입니다. 이 예제는 화면에 데이터 선택 칸이 없습니다. 데이톤 실제 데이터(`labs/data/power_daton/`)로 바꾸려면 `POWER_SOURCE=daton uv run python examples/06_assistant/app.py`로 실행합니다.
