"""예제 6. 공장 에너지 AI 어시스턴트 (채팅 + 도구 호출)

"3월 12일에 전기 제일 많이 쓴 설비는?" 같은 질문을 하면, LLM이 필요한 도구(집계 함수)를 골라 부르고
그 결과로 답한다. 화면 오른쪽에 LLM이 어떤 도구를 불렀는지 보여 준다. (2-6 노트북의 도구 호출을 채팅 화면으로)

실행:  cd labs && uv run python examples/06_assistant/app.py
LLM:   labs/.env 의 LLM_PROVIDER (gemini 권장. 작은 로컬 모델은 도구를 잘못 고를 때가 있음)
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _shared  # noqa: E402

import gradio as gr  # noqa: E402
import pandas as pd  # noqa: E402

from common.llm import chat, get_provider  # noqa: E402
from common.tariff import add_cost  # noqa: E402

h = add_cost(_shared.power(_shared.DEFAULT_SOURCE))
_hours = h.groupby(h.ts.dt.normalize()).ts.nunique()
h = h[h.ts.dt.normalize().isin(_hours[_hours >= 20].index)]  # 마지막 날처럼 몇 시간만 있는 날은 뺀다
NAMES = sorted(h.equipment.unique())
FIRST, LAST = h.ts.min().strftime("%Y-%m-%d"), h.ts.max().strftime("%Y-%m-%d")


def _day(day: str) -> pd.DataFrame:
    d = h[h.ts.dt.strftime("%Y-%m-%d") == day]
    if d.empty:
        raise ValueError(f"{day}에는 데이터가 없습니다 ({FIRST} ~ {LAST}). 날짜를 모르면 find_unusual_days를 먼저 부르세요")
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
    _day(day)  # 데이터 기간 밖이면 오류로 알려 준다
    t = pd.Timestamp(day)
    out = {}
    for label, dt in (("그날", t), ("1주전", t - pd.Timedelta(days=7))):
        d = h[(h.ts.dt.normalize() == dt) & (h.equipment == equipment)]
        out[label] = {"날짜": dt.strftime("%Y-%m-%d"), "kwh": round(d.energy_kwh.sum(), 1),
                      "역률": round(d.power_factor.mean(), 1)}
    return out


def get_month_cost(month: str) -> dict:
    """한 달(YYYY-MM) 전체 사용량·요금·탄소(톤)와 최대부하 시간대 요금 비중."""
    d = h[h.ts.dt.strftime("%Y-%m") == month]
    if d.empty:
        raise ValueError(f"{month}에는 데이터가 없습니다 (2024-12 ~ 2025-04)")
    return {"kwh": round(d.energy_kwh.sum()), "cost_krw": int(d.cost_krw.sum()), "co2_ton": round(d.co2_kg.sum() / 1000, 1),
            "최대부하_요금비중_%": round(d[d.load_type == "최대부하"].cost_krw.sum() / d.cost_krw.sum() * 100, 1)}


def find_unusual_days(equipment: str) -> dict:
    """날짜를 모를 때: 설비 하나의 일평균 역률이 가장 낮았던 날 3개와 사용량이 가장 많았던 날 3개."""
    _check(equipment)
    d = h[h.equipment == equipment].groupby(h.ts.dt.strftime("%Y-%m-%d")).agg(
        kwh=("energy_kwh", "sum"), 역률=("power_factor", "mean")).dropna()
    d = d[d.kwh >= d.kwh.median() * 0.5]  # 쉬는 날(거의 안 쓴 날)은 역률이 원래 낮으니 뺀다
    return {"역률_낮은날": d.nsmallest(3, "역률").round(1).reset_index(names="day").to_dict("records"),
            "사용량_많은날": d.nlargest(3, "kwh").round(1).reset_index(names="day").to_dict("records"),
            "평소_일평균": {"kwh": float(round(d.kwh.median(), 1)), "역률": float(round(d.역률.median(), 1))}}


TOOLS = {f.__name__: f for f in (get_usage, get_top_equipment, compare_week, get_month_cost, find_unusual_days)}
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


def write_answer(message: str, notes: list) -> str:
    """도구 고르기를 끝내고, 지금까지의 도구 결과만으로 답을 쓰게 한다."""
    return chat(f"""사용자 질문: {message}
도구 결과: {json.dumps(notes, ensure_ascii=False)}

도구 결과에 있는 숫자와 날짜만 그대로 옮겨 한국어로 2~4문장으로 답하세요.
질문 중 도구 결과로 확인할 수 없는 부분(예: 원인)이 있으면 마지막 문장에서 그 부분만 "데이터만으로는 알 수 없습니다"라고 덧붙이세요.""",
                temperature=0.0, max_tokens=400).strip()


HAS_DATE = re.compile(r"\d{4}-\d{2}|\d{1,2}\s*월")


def answer(message: str, history: list, max_steps: int = 5):
    notes, log = [], []
    for step in range(max_steps):
        decision = decide(f"""당신은 공장 에너지 데이터 조수입니다. 아래 도구를 쓸 수 있습니다.
{TOOL_DOC}
설비 이름 목록: {NAMES}
데이터 기간: {FIRST} ~ {LAST} (이 밖의 날짜는 없습니다. 질문에 날짜가 없으면 find_unusual_days로 먼저 찾으세요)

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
        if any(n.get("tool") == name and n.get("args") == args for n in notes):
            # 작은 모델은 답을 쓰지 않고 같은 도구를 되풀이할 때가 많다 → 고르기를 끝내고 답만 쓰게 한다
            log.append(f"⚠️ 같은 도구({name})를 또 불러서, 지금까지 결과로 답을 쓰게 함")
            break
        try:
            if name not in TOOLS:
                raise ValueError(f"'{name}'라는 도구는 없습니다. {list(TOOLS)} 중에서 고르세요.")
            if "day" in args and not HAS_DATE.search(message) and not any("tool" in n for n in notes):
                # 질문에 날짜가 없는데 날짜를 지어 넣은 경우
                raise ValueError("질문에 날짜가 없습니다. find_unusual_days(equipment)로 먼저 날짜를 찾으세요.")
            result = TOOLS[name](**args)
        except Exception as e:  # 이름·인자가 틀리면 오류를 알려 주고 다시 고르게 한다
            result = f"오류: {e}"
        log.append(f"🔧 {step + 1}. {name}({json.dumps(args, ensure_ascii=False)})\n   → {json.dumps(result, ensure_ascii=False, default=str)[:200]}")
        notes.append({"tool": name, "args": args, "result": result})
    if any("tool" in n and not str(n["result"]).startswith("오류") for n in notes):
        log.append("✅ 답 작성 (도구 결과로)")
        return write_answer(message, notes), "\n".join(log)
    return "도구로 필요한 숫자를 찾지 못했습니다. 날짜(예: 2025-03-12)나 설비 이름을 넣어 다시 물어봐 주세요.", "\n".join(log)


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
                          "2025년 1월 전기요금은 얼마였어?",
                          "3호기 역률이 떨어진 적 있어?"],
                api_name="chat",
            )
        with gr.Column(scale=2):
            tool_log.render()

if __name__ == "__main__":
    _shared.launch(demo)
