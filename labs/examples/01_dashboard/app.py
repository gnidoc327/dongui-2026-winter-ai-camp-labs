"""예제 1. 설비별 전력 사용 대시보드

설비와 기간을 고르면 사용량 그래프, 요일×시간 히트맵, 설비별 요금 표를 보여 준다.

실행:  cd labs && uv run python examples/01_dashboard/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _shared  # noqa: E402  (labs 경로·한글 그래프 준비)

import gradio as gr  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common.tariff import add_cost  # noqa: E402

EQUIPMENT = ["PM-3", "L-1전등", "분쇄기(1)", "분쇄기(2)", "좌측분전반", "우측분전반1", "우측분전반2",
             "2호기", "3호기", "4호기", "6호기", "예비건조기", "호이스트"]


def dashboard(source: str, equipment: list[str], start: str, end: str):
    h = add_cost(_shared.power(source, start=start, end=end))
    if h.empty:
        raise gr.Error("선택한 기간에 데이터가 없습니다. 날짜를 확인하세요 (2024-12-01 ~ 2025-04-30).")
    sel = h[h.equipment.isin(equipment or EQUIPMENT)]

    # 1) 사용량 추이
    fig1, ax = plt.subplots(figsize=(10, 3.5))
    sel.pivot_table(index="ts", columns="equipment", values="active_kw").plot(ax=ax, lw=1)
    ax.set_title(f"설비별 전력 추이 ({start} ~ {end})"); ax.set_ylabel("kW"); ax.set_xlabel("")
    ax.legend(fontsize=8, ncol=4); fig1.tight_layout()

    # 2) 요일 × 시간 히트맵 (선택 설비 합계)
    total = sel.groupby("ts").active_kw.sum()
    heat = total.groupby([total.index.day_of_week, total.index.hour]).mean().unstack()
    fig2, ax2 = plt.subplots(figsize=(10, 3))
    im = ax2.imshow(heat, aspect="auto", cmap="YlOrRd")
    ax2.set_yticks(range(len(heat.index)), ["월화수목금토일"[d] for d in heat.index])
    ax2.set_xticks(range(24)); ax2.set_xlabel("시각"); ax2.set_title("요일 × 시간 평균 전력 (선택 설비 합계, kW)")
    fig2.colorbar(im, ax=ax2); fig2.tight_layout()

    # 3) 설비별 요금 표
    table = (sel.groupby("equipment")
             .agg(사용량_kWh=("energy_kwh", "sum"), 요금_원=("cost_krw", "sum"), 평균역률=("power_factor", "mean"))
             .sort_values("사용량_kWh", ascending=False).round(1).reset_index().rename(columns={"equipment": "설비"}))
    table["요금_원"] = table["요금_원"].round(0).astype(int)

    peak = sel[sel.load_type == "최대부하"].cost_krw.sum() / max(sel.cost_krw.sum(), 1) * 100
    summary = (f"### 합계\n- 사용량 **{sel.energy_kwh.sum():,.0f} kWh**\n"
               f"- 요금 **{sel.cost_krw.sum() / 1e4:,.0f}만 원** (최대부하 시간대 비중 {peak:.0f}%)\n"
               f"- 기간 {start} ~ {end}, 설비 {sel.equipment.nunique()}대\n\n"
               "※ 요금 단가는 수업용 예시 값입니다.")
    return summary, fig1, fig2, table


with gr.Blocks(title="설비별 전력 대시보드") as demo:
    gr.Markdown("# ⚡ 설비별 전력 사용 대시보드\n설비와 기간을 고르고 **보기**를 누르세요.")
    with gr.Row():
        source = gr.Dropdown(_shared.available_sources(), value=_shared.DEFAULT_SOURCE, label="데이터")
        equipment = gr.Dropdown(EQUIPMENT, value=["PM-3", "6호기", "분쇄기(1)"], multiselect=True, label="설비 (비우면 전체)")
        start = gr.Textbox("2025-03-03", label="시작일")
        end = gr.Textbox("2025-03-10", label="종료일 (이 날은 빼고)")
    btn = gr.Button("보기", variant="primary")
    summary = gr.Markdown()
    trend = gr.Plot(label="추이")
    heat = gr.Plot(label="히트맵")
    table = gr.Dataframe(label="설비별 사용량·요금")
    btn.click(dashboard, [source, equipment, start, end], [summary, trend, heat, table], api_name="dashboard")
    demo.load(dashboard, [source, equipment, start, end], [summary, trend, heat, table])

if __name__ == "__main__":
    _shared.launch(demo)
