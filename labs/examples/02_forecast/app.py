"""예제 2. 다음 달 전력 사용량·요금 예측

학습 기간이 끝나는 날을 고르면, 그 뒤 한 달의 공장 전체 전력을 1시간 단위로 예측하고
예측 요금·탄소를 실제와 비교한다.

2-4 노트북과 다른 점: 2-4는 직전 값(1시간 전, 어제)을 쓰는 "1시간 앞" 예측이다. 한 달 앞을 미리 볼 때는
그 값들이 아직 없으므로, 여기서는 미리 아는 것(시각·요일·공휴일)만으로 예측한다. 대신 최근 몇 주만 배워
(겨울→봄 계절 변화를 덜 탐) 4월 오차는 2-4와 비슷하다. 전체 기간으로 배우면 오차가 커진다(16주 6.48kW).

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

# 미리 알 수 있는 것만 피처로 (한 달 앞 예측이라 직전 사용량은 모름)
FEATURES = ["hour", "dow", "holiday"]
HOLIDAYS = pd.to_datetime(["2024-12-25", "2025-01-01", "2025-01-27", "2025-01-28", "2025-01-29",
                           "2025-01-30", "2025-03-01", "2025-03-03", "2025-05-05", "2025-05-06"])


def make_features(total: pd.Series) -> pd.DataFrame:
    d = total.rename("y").to_frame()
    d["hour"], d["dow"] = d.index.hour, d.index.day_of_week
    d["holiday"] = d.index.normalize().isin(HOLIDAYS).astype(int)
    return d.dropna()


def forecast(source: str, split: str, days: int, weeks: int = 4):
    h = _shared.power(source)
    d = make_features(h.groupby("ts").active_kw.sum())
    try:
        split_ts = pd.Timestamp(split)
    except ValueError:
        raise gr.Error("예측 시작일은 2025-04-01 처럼 적어 주세요.") from None
    # 최근 몇 주로만 배운다: 겨울→봄처럼 계절이 바뀌면 오래된 데이터가 오히려 방해 (강사 맥 4월: 4주 5.14kW, 16주 6.48kW)
    train = d[(d.index < split_ts) & (d.index >= split_ts - pd.Timedelta(weeks=int(weeks)))]
    test = d[(d.index >= split_ts) & (d.index < split_ts + pd.Timedelta(days=int(days)))]
    if len(train) < 24 * 7 or test.empty:
        raise gr.Error("학습 기간이 너무 짧거나 예측할 기간이 데이터 밖입니다. 2025-01-15 ~ 2025-04-15 사이를 고르세요.")

    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0)
    model.fit(train[FEATURES], train.y)
    pred = pd.Series(model.predict(test[FEATURES]), index=test.index)

    mae_model = mean_absolute_error(test.y, pred)
    # 단순 기준: 학습 마지막 1주를 그대로 되풀이 (한 달 앞이라 지난주 실제값은 모름)
    last_week = train.y.iloc[-168:]
    naive = pd.Series([last_week.iloc[i % 168] for i in range(len(test))], index=test.index)
    mae_naive = mean_absolute_error(test.y, naive)

    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.plot(test.y, label="실제", lw=1.5)
    ax.plot(pred, label="예측(트리 모델)", lw=1)
    n_days = int((test.index.normalize().value_counts() >= 20).sum())   # 하루를 다 채운 날만. 데이터 끝(4/30)에서 잘리면 고른 일수보다 짧다
    ax.set_title(f"공장 전체 전력: {split}부터 {n_days}일 예측"); ax.set_ylabel("kW"); ax.legend()
    fig.tight_layout()

    est = add_cost(pd.DataFrame({"ts": pred.index, "energy_kwh": pred.values}))
    real = add_cost(pd.DataFrame({"ts": test.index, "energy_kwh": test.y.values}))
    report = (
        f"### 예측 결과 ({n_days}일{' — 데이터가 4/30에서 끝나 짧아짐' if n_days < int(days) else ''})\n"
        f"| 항목 | 예측 | 실제 |\n|---|---|---|\n"
        f"| 사용량 (kWh) | {est.energy_kwh.sum():,.0f} | {real.energy_kwh.sum():,.0f} |\n"
        f"| 요금 (만 원) | {est.cost_krw.sum() / 1e4:,.0f} | {real.cost_krw.sum() / 1e4:,.0f} |\n"
        f"| 탄소 (톤) | {est.co2_kg.sum() / 1e3:,.1f} | {real.co2_kg.sum() / 1e3:,.1f} |\n\n"
        f"**평균 오차(MAE)**: 트리 모델(시각·요일·공휴일, 최근 {int(weeks)}주) {mae_model:.2f} kW / 학습 마지막 주 되풀이 {mae_naive:.2f} kW\n\n"
        "※ 요금 단가·배출계수는 수업용 예시 값입니다."
    )
    return report, fig


with gr.Blocks(title="전력 사용량·요금 예측") as demo:
    gr.Markdown("# 🔮 다음 달 전력 사용량·요금 예측\n학습을 끝낼 날짜를 고르면 그 뒤 기간을 **미리** 예측합니다(시각·요일·공휴일만 사용).")
    with gr.Row():
        source = gr.Dropdown(_shared.available_sources(), value=_shared.DEFAULT_SOURCE, label="데이터")
        split = gr.Textbox("2025-04-01", label="예측 시작일 (이 날 전까지 학습)")
        days = gr.Slider(7, 30, value=29, step=1, label="예측 기간 (일)")
        weeks = gr.Slider(1, 16, value=4, step=1, label="학습에 쓸 최근 주 수")
    btn = gr.Button("예측하기", variant="primary")
    report = gr.Markdown()
    chart = gr.Plot()
    btn.click(forecast, [source, split, days, weeks], [report, chart], api_name="forecast")

if __name__ == "__main__":
    _shared.launch(demo)
