"""예제 4. 탄소배출 리포트 자동 작성 (LLM)

기간을 고르면 설비별 사용량·탄소배출을 집계하고, LLM이 그 숫자로 리포트를 쓴다.
리포트는 마크다운 파일로 내려받을 수 있다. LLM에는 원본이 아니라 집계한 숫자만 보낸다.

실행:  cd labs && uv run python examples/04_carbon_report/app.py
LLM:   labs/.env 의 LLM_PROVIDER (gemini | upstage | ollama)
"""
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _shared  # noqa: E402

import gradio as gr  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

from common.llm import chat, get_provider  # noqa: E402
from common.tariff import CO2_KG_PER_KWH, add_cost  # noqa: E402


def aggregate(source: str, start: str, end: str) -> dict:
    h = add_cost(_shared.power(source, start=start, end=end))
    if h.empty:
        raise gr.Error("선택한 기간에 데이터가 없습니다.")
    by = (h.groupby("equipment").agg(kwh=("energy_kwh", "sum"), co2_kg=("co2_kg", "sum"))
          .round(1).sort_values("co2_kg", ascending=False))
    days = h.ts.dt.normalize().nunique()
    return {
        "기간": f"{start} ~ {end} ({days}일)",
        "총사용량_kWh": round(h.energy_kwh.sum(), 1),
        "총탄소_톤": round(h.co2_kg.sum() / 1000, 2),
        "하루평균탄소_kg": round(h.co2_kg.sum() / days, 1),
        "배출계수_kgCO2_per_kWh(수업용 예시)": CO2_KG_PER_KWH,
        "설비별_상위5": by.head(5).reset_index().to_dict("records"),
        "주말_사용량_비중_%": round(h[h.ts.dt.day_of_week >= 5].energy_kwh.sum() / h.energy_kwh.sum() * 100, 1),
    }


def make_report(source: str, start: str, end: str, style: str):
    numbers = aggregate(source, start, end)
    top = numbers["설비별_상위5"]
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.barh([r["equipment"] for r in top][::-1], [r["co2_kg"] / 1000 for r in top][::-1], color="seagreen")
    ax.set_xlabel("탄소 배출 (톤 CO2)"); ax.set_title("설비별 탄소 배출 상위 5"); fig.tight_layout()

    # 숫자(제목·표)는 코드가 정확하게 만들고, 글(요약·아이디어)만 LLM에게 맡긴다
    table = "| 설비 | 사용량 (kWh) | 탄소 (kg) |\n|---|---:|---:|\n" + "\n".join(
        f"| {r['equipment']} | {r['kwh']:,.1f} | {r['co2_kg']:,.1f} |" for r in top)
    prose = chat(
        f"다음 숫자만 근거로 '{style}'에 어울리는 문장을 쓰세요. 마크다운 제목이나 표는 쓰지 말고, "
        f"'핵심 요약' 3줄(글머리표)과 '감축 아이디어' 3가지(글머리표)만 쓰세요. 숫자는 자료에 있는 것만 쓰세요.\n"
        f"{json.dumps(numbers, ensure_ascii=False)}",
        max_tokens=700,
    )
    report = (f"## 탄소배출 리포트 ({numbers['기간']})\n\n"
              f"총사용량 **{numbers['총사용량_kWh']:,.0f} kWh** · 총탄소 **{numbers['총탄소_톤']} 톤 CO2** · "
              f"하루 평균 {numbers['하루평균탄소_kg']} kg\n\n{prose}\n\n### 설비별 상위 5\n{table}\n\n"
              f"※ 배출계수 {CO2_KG_PER_KWH} kgCO2/kWh는 수업용 예시 값입니다. 요약·아이디어는 LLM이 쓴 글입니다.")
    path = Path(tempfile.gettempdir()) / (re.sub(r"[^0-9A-Za-z_-]", "-", f"carbon_report_{start}_{end}") + ".md")
    path.write_text(report, encoding="utf-8")
    return report, fig, str(path), numbers


with gr.Blocks(title="탄소배출 리포트") as demo:
    gr.Markdown(f"# 🌱 탄소배출 리포트 자동 작성\n기간을 고르면 숫자를 집계하고 LLM(`{get_provider().name}`)이 리포트를 씁니다.")
    with gr.Row():
        source = gr.Dropdown(_shared.available_sources(), value=_shared.DEFAULT_SOURCE, label="데이터")
        start = gr.Textbox("2025-03-01", label="시작일")
        end = gr.Textbox("2025-04-01", label="종료일 (이 날은 빼고)")
        style = gr.Dropdown(["월간 경영 보고서", "현장 게시용 한 장 요약", "ESG 담당자용 상세 보고"],
                            value="월간 경영 보고서", label="리포트 형식")
    btn = gr.Button("리포트 만들기", variant="primary")
    with gr.Row():
        with gr.Column(scale=3):
            report = gr.Markdown()
        with gr.Column(scale=2):
            chart = gr.Plot()
            file = gr.File(label="마크다운 파일 내려받기")
            numbers = gr.JSON(label="LLM에 보낸 숫자 (원본 데이터는 보내지 않음)")
    btn.click(make_report, [source, start, end, style], [report, chart, file, numbers], api_name="report")

if __name__ == "__main__":
    _shared.launch(demo)
