"""예제 6. 공장 에너지 AI 어시스턴트 (채팅 + 도구 호출)

"3월 12일에 전기 제일 많이 쓴 설비는?" 같은 질문을 하면, LLM이 필요한 도구(집계 함수)를 골라 부르고
그 결과로 답한다. 화면 오른쪽에 LLM이 어떤 도구를 불렀는지 보여 준다. (2-6 노트북의 도구 호출을 채팅 화면으로)

실행:  cd labs && uv run python examples/06_assistant/app.py
LLM:   labs/.env 의 LLM_PROVIDER (gemini 권장. 작은 로컬 모델은 도구를 잘못 고를 때가 있음)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _shared  # noqa: E402

import gradio as gr  # noqa: E402
import pandas as pd  # noqa: E402

from common.llm import chat, get_provider  # noqa: E402
from common.tariff import add_cost  # noqa: E402

h = add_cost(_shared.power(_shared.DEFAULT_SOURCE))
NAMES = sorted(h.equipment.unique())


def _day(day: str) -> pd.DataFrame:
    d = h[h.ts.dt.strftime("%Y-%m-%d") == day]
    if d.empty:
        raise ValueError(f"{day}에는 데이터가 없습니다 (2024-12-01 ~ 2025-04-29)")
    return d


def _check(equipment: str) -> None:
    if equipment not in NAMES:
        raise ValueError(f"설비 이름 '{equipment}'가 없습니다. 다음 중 하나: {NAMES}")


# ── LLM이 쓸 수 있는 도구들 (모두 집계 값만 돌려준다) ──
def get_usage(day: str, equipment: str = "") -> dict:
    """특정 날짜의 사용량(kWh)·요금(원). equipment를 비우면 공장 전체."""
    d = _day(day)
    if equipment:
        _check(equipment)
        d = d[d.equipment == equipment]
    return {"kwh": round(d.energy_kwh.sum(), 1), "cost_krw": int(d.cost_krw.sum())}


def get_top_equipment(day: str, n: int = 3) -> list:
    """그날 사용량이 많은 설비 n개와 사용량(kWh)."""
    return _day(day).groupby("equipment").energy_kwh.sum().nlargest(int(n)).round(1).reset_index().to_dict("records")


def compare_week(day: str, equipment: str) -> dict:
    """설비 하나의 그날 사용량·평균 역률을 1주 전 같은 요일과 비교."""
    _check(equipment)
    t = pd.Timestamp(day)
    out = {}
    for label, dt in (("오늘", t), ("1주전", t - pd.Timedelta(days=7))):
        d = h[(h.ts.dt.normalize() == dt) & (h.equipment == equipment)]
        out[label] = {"kwh": round(d.energy_kwh.sum(), 1), "역률": round(d.power_factor.mean(), 1)}
    return out


def get_month_cost(month: str) -> dict:
    """한 달(YYYY-MM) 전체 사용량·요금·탄소(kg)와 최대부하 시간대 요금 비중."""
    d = h[h.ts.dt.strftime("%Y-%m") == month]
    if d.empty:
        raise ValueError(f"{month}에는 데이터가 없습니다 (2024-12 ~ 2025-04)")
    return {"kwh": round(d.energy_kwh.sum()), "cost_krw": int(d.cost_krw.sum()), "co2_kg": round(d.co2_kg.sum()),
            "최대부하_요금비중_%": round(d[d.load_type == "최대부하"].cost_krw.sum() / d.cost_krw.sum() * 100, 1)}


TOOLS = {f.__name__: f for f in (get_usage, get_top_equipment, compare_week, get_month_cost)}
TOOL_DOC = "\n".join(f"- {n}({', '.join(f.__code__.co_varnames[:f.__code__.co_argcount])}): {f.__doc__}"
                     for n, f in TOOLS.items())


def first_json(text: str) -> dict:
    """LLM 답에서 첫 번째 {...} 하나만 꺼낸다 (작은 모델은 여러 개를 이어 쓰거나 결과를 지어내기도 함)."""
    start = text.find("{")
    depth, in_str, esc = 0, False, False
    for i, ch in enumerate(text[start:], start) if start >= 0 else []:
        if in_str:
            esc = (ch == "\\") and not esc
            if ch == '"' and not esc:
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start:i + 1])
    raise ValueError("JSON을 찾지 못했습니다")


def decide(prompt: str) -> dict:
    """도구를 고를지 답할지 LLM에게 묻는다. 형식이 틀리면 한 번 더 묻는다."""
    for _ in range(2):
        raw = chat(prompt + "\n\n설명 없이 JSON 객체 하나만 출력하세요.", temperature=0.0, max_tokens=400)
        try:
            return first_json(raw)
        except ValueError:
            continue
    return {}


def answer(message: str, history: list, max_steps: int = 5):
    notes, log = [], []
    for step in range(max_steps):
        decision = decide(f"""당신은 공장 에너지 데이터 조수입니다. 아래 도구를 쓸 수 있습니다.
{TOOL_DOC}
설비 이름 목록: {NAMES}

사용자 질문: {message}
지금까지 도구 결과: {json.dumps(notes, ensure_ascii=False)}

처음에는 반드시 도구를 하나 이상 불러야 합니다. 날짜는 YYYY-MM-DD, 달은 YYYY-MM 형식으로 넣으세요.
도구가 더 필요하면 {{"tool": "도구이름", "args": {{...}}}},
도구 결과로 답할 수 있으면 {{"answer": "한국어 답 (숫자는 도구 결과에 있는 것만)"}} 형식으로만 답하세요.""")
        if not decision:
            log.append("⚠️ LLM 답을 읽지 못해 다시 시킴")
            continue
        if "answer" in decision:
            if not notes:  # 도구 없이 지어낸 답은 받지 않는다 (작은 모델이 자주 그럼)
                log.append("⚠️ 도구 없이 답하려 해서 다시 시킴")
                notes.append({"안내": "숫자를 지어내지 말고, 먼저 도구를 불러 확인하세요."})
                continue
            log.append("✅ 답 작성")
            return decision["answer"], "\n".join(log)
        name, args = decision.get("tool"), decision.get("args", {}) or {}
        try:
            if name not in TOOLS:
                raise ValueError(f"'{name}'라는 도구는 없습니다. {list(TOOLS)} 중에서 고르세요.")
            result = TOOLS[name](**args)
        except Exception as e:  # 이름·인자가 틀리면 오류를 알려 주고 다시 고르게 한다
            result = f"오류: {e}"
        log.append(f"🔧 {step + 1}. {name}({json.dumps(args, ensure_ascii=False)})\n   → {json.dumps(result, ensure_ascii=False)[:200]}")
        notes.append({"tool": name, "args": args, "result": result})
    return "도구를 여러 번 불렀지만 답을 정리하지 못했습니다. 질문을 더 구체적으로 해 주세요.", "\n".join(log)


with gr.Blocks(title="공장 에너지 AI 어시스턴트") as demo:
    gr.Markdown(f"# 🤖 공장 에너지 AI 어시스턴트\nLLM: `{get_provider().name}` · 데이터: {_shared.DEFAULT_SOURCE} (2024-12 ~ 2025-04)")
    with gr.Row():
        with gr.Column(scale=3):
            tool_log = gr.Textbox(label="LLM이 부른 도구", lines=14, render=False)
            gr.ChatInterface(
                answer,
                additional_outputs=[tool_log],
                examples=["2025-03-12에 전기를 제일 많이 쓴 설비 3개 알려 줘",
                          "2025-02-12 3호기 역률이 지난주랑 비교해서 어땠어?",
                          "2025년 1월 전기요금은 얼마였어?"],
                api_name="chat",
            )
        with gr.Column(scale=2):
            tool_log.render()

if __name__ == "__main__":
    _shared.launch(demo)
