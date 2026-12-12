"""예제 2. 다음 달 전력 사용량·요금 예측

학습 기간이 끝나는 날을 고르면, 그 뒤 한 달의 공장 전체 전력을 1시간 단위로 예측하고
예측 요금·탄소를 실제와 비교한다. (2-4 노트북을 화면으로 만든 것)

실행:  cd labs && uv run python examples/02_forecast/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _shared  # noqa: E402

import gradio as gr  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.metrics import mean_absolute_error  # noqa: E402

from common.tariff import add_cost  # noqa: E402

FEATURES = ["hour", "dow", "lag_24", "lag_168", "roll_24"]


def make_features(total: pd.Series) -> pd.DataFrame:
    d = total.rename("y").to_frame()
    d["hour"], d["dow"] = d.index.hour, d.index.day_of_week
    d["lag_24"], d["lag_168"] = d.y.shift(24), d.y.shift(168)
    d["roll_24"] = d.y.shift(1).rolling(24).mean()
    return d.dropna()


def forecast(source: str, split: str, days: int):
    h = _shared.power(source)
    d = make_features(h.groupby("ts").active_kw.sum())
    split_ts = pd.Timestamp(split)
    train = d[d.index < split_ts]
    test = d[(d.index >= split_ts) & (d.index < split_ts + pd.Timedelta(days=int(days)))]
    if len(train) < 24 * 14 or test.empty:
        raise gr.Error("학습 기간이 너무 짧거나 예측할 기간이 데이터 밖입니다. 2025-01-15 ~ 2025-04-15 사이를 고르세요.")

    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0)
    model.fit(train[FEATURES], train.y)
    pred = pd.Series(model.predict(test[FEATURES]), index=test.index)

    mae_model = mean_absolute_error(test.y, pred)
    mae_naive = mean_absolute_error(test.y, test.lag_168)

    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.plot(test.y, label="실제", lw=1.5)
    ax.plot(pred, label="예측(트리 모델)", lw=1)
    ax.set_title(f"공장 전체 전력: {split}부터 {days}일 예측"); ax.set_ylabel("kW"); ax.legend()
    fig.tight_layout()

    est = add_cost(pd.DataFrame({"ts": pred.index, "energy_kwh": pred.values}))
    real = add_cost(pd.DataFrame({"ts": test.index, "energy_kwh": test.y.values}))
    report = (
        f"### 예측 결과 ({days}일)\n"
        f"| 항목 | 예측 | 실제 |\n|---|---|---|\n"
        f"| 사용량 (kWh) | {est.energy_kwh.sum():,.0f} | {real.energy_kwh.sum():,.0f} |\n"
        f"| 요금 (만 원) | {est.cost_krw.sum() / 1e4:,.0f} | {real.cost_krw.sum() / 1e4:,.0f} |\n"
        f"| 탄소 (톤) | {est.co2_kg.sum() / 1e3:,.1f} | {real.co2_kg.sum() / 1e3:,.1f} |\n\n"
        f"**평균 오차(MAE)**: 트리 모델 {mae_model:.2f} kW / 지난주 같은 시각 {mae_naive:.2f} kW\n\n"
        "※ 요금 단가·배출계수는 수업용 예시 값입니다."
    )
    return report, fig


with gr.Blocks(title="전력 사용량·요금 예측") as demo:
    gr.Markdown("# 🔮 다음 달 전력 사용량·요금 예측\n학습을 끝낼 날짜를 고르면 그 뒤 기간을 예측합니다.")
    with gr.Row():
        source = gr.Dropdown(_shared.available_sources(), value=_shared.DEFAULT_SOURCE, label="데이터")
        split = gr.Textbox("2025-04-01", label="예측 시작일 (이 날 전까지 학습)")
        days = gr.Slider(7, 30, value=29, step=1, label="예측 기간 (일)")
    btn = gr.Button("예측하기", variant="primary")
    report = gr.Markdown()
    chart = gr.Plot()
    btn.click(forecast, [source, split, days], [report, chart], api_name="forecast")

if __name__ == "__main__":
    _shared.launch(demo)
