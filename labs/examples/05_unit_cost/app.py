"""예제 5. 제품별 전기 원가 정산

설비별 전기요금을 생산량과 연결해 "제품 하나 만드는 데 전기료가 얼마인가"를 계산하고,
공용 설비(조명·분전반·건조기·호이스트·분쇄기) 요금을 생산 설비에 나눠 배분해 월별 정산 표를 만든다.

생산량은 수업용 데이터의 production_daily.csv (MES에서 받는 생산 실적을 흉내 낸 것)를 쓴다.

실행:  cd labs && uv run python examples/05_unit_cost/app.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _shared  # noqa: E402

import gradio as gr  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common.data import load_power, load_production  # noqa: E402
from common.tariff import add_cost  # noqa: E402

PRODUCTION_EQUIP = ["PM-3", "2호기", "3호기", "4호기", "6호기"]


def settle(month: str, rule: str):
    h = add_cost(load_power("1h"))
    h = h[h.ts.dt.strftime("%Y-%m") == month]
    prod = load_production()
    prod = prod[prod.date.dt.strftime("%Y-%m") == month]
    if h.empty or prod.empty:
        raise gr.Error("데이터가 없는 달입니다. 2024-12 ~ 2025-04 중에서 고르세요.")

    cost = h.groupby("equipment").agg(kwh=("energy_kwh", "sum"), cost=("cost_krw", "sum"))
    direct = cost.loc[PRODUCTION_EQUIP]
    shared_cost = cost.drop(PRODUCTION_EQUIP).cost.sum()  # 공용 설비 요금

    # 공용 요금 배분 규칙: 생산 설비의 사용량 비율 또는 가동 시간 비율
    run = prod.groupby("equipment").run_hours.sum().reindex(PRODUCTION_EQUIP)
    weight = direct.kwh if rule == "사용량(kWh) 비율" else run
    allocated = shared_cost * weight / weight.sum()

    qty = prod.groupby("equipment").agg(product=("product", "first"), quantity=("quantity", "sum")).reindex(PRODUCTION_EQUIP)
    table = pd.DataFrame({
        "제품": qty["product"], "생산량_개": qty.quantity,
        "직접요금_원": direct.cost.round(0), "공용배분_원": allocated.round(0),
    })
    table["총전기원가_원"] = table.직접요금_원 + table.공용배분_원
    table["개당전기원가_원"] = (table.총전기원가_원 / table.생산량_개).round(1)
    table = table.reset_index().rename(columns={"equipment": "설비"})

    by_product = (table.groupby("제품")[["생산량_개", "총전기원가_원"]].sum()
                  .assign(개당전기원가_원=lambda x: (x.총전기원가_원 / x.생산량_개).round(1)).reset_index())

    fig, ax = plt.subplots(figsize=(7, 3))
    ax.bar(by_product.제품, by_product.개당전기원가_원, color="steelblue")
    ax.set_ylabel("원/개"); ax.set_title(f"{month} 제품별 개당 전기 원가"); fig.tight_layout()

    # ERP 전표처럼: 계정, 원가 대상, 금액
    voucher = pd.DataFrame({
        "전표일자": pd.Period(month).end_time.date().isoformat(),
        "계정": "제조원가-전력비",
        "원가대상(제품)": by_product.제품,
        "금액_원": by_product.총전기원가_원.astype(int),
        "적요": f"{month} 전력비 배분 ({rule})",
    })
    path = Path(tempfile.gettempdir()) / f"erp_voucher_{month}.csv"
    voucher.to_csv(path, index=False, encoding="utf-8-sig")

    summary = (f"### {month} 정산\n- 전체 전기요금 **{cost.cost.sum() / 1e4:,.0f}만 원** "
               f"(생산 설비 직접 {direct.cost.sum() / 1e4:,.0f}만 원 + 공용 {shared_cost / 1e4:,.0f}만 원)\n"
               f"- 공용 요금 배분 기준: **{rule}**\n\n※ 요금 단가는 수업용 예시 값입니다.")
    return summary, table, by_product, fig, str(path)


with gr.Blocks(title="제품별 전기 원가 정산") as demo:
    gr.Markdown("# 🧾 제품별 전기 원가 정산\n전력 데이터(설비별 요금)와 생산 실적(MES)을 연결해 제품 하나당 전기 원가를 계산하고 ERP 전표 형식으로 내보냅니다.")
    with gr.Row():
        month = gr.Dropdown(["2024-12", "2025-01", "2025-02", "2025-03", "2025-04"], value="2025-03", label="정산 월")
        rule = gr.Radio(["사용량(kWh) 비율", "가동 시간 비율"], value="사용량(kWh) 비율", label="공용 설비 요금 배분 기준")
    btn = gr.Button("정산하기", variant="primary")
    summary = gr.Markdown()
    table = gr.Dataframe(label="설비별 정산")
    with gr.Row():
        by_product = gr.Dataframe(label="제품별 개당 전기 원가")
        chart = gr.Plot()
    file = gr.File(label="ERP 전표 CSV 내려받기")
    btn.click(settle, [month, rule], [summary, table, by_product, chart, file], api_name="settle")

if __name__ == "__main__":
    _shared.launch(demo)
