"""예제 3. 설비 이상 감지 알리미

설비를 고르면 "같은 요일·같은 시각의 평소 값"과 비교해 크게 벗어난 시간을 찾아 경보 목록을 만든다.
수업용 데이터라면 미리 넣어 둔 정답 이상 구간(빨간 띠)과 비교해 볼 수 있다.

실행:  cd labs && uv run python examples/03_anomaly/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _shared  # noqa: E402

import gradio as gr  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common.data import load_anomalies  # noqa: E402

EQUIPMENT = ["분쇄기(1)", "3호기", "호이스트", "L-1전등", "4호기", "PM-3", "6호기", "2호기"]


def detect(source: str, equipment: str, threshold: float):
    h = _shared.power(source, equipment=equipment).dropna(subset=["active_kw"]).copy()
    h["dow"], h["hour"] = h.ts.dt.day_of_week, h.ts.dt.hour
    for col in ("active_kw", "power_factor"):
        g = h.groupby(["dow", "hour"])[col]
        h[f"{col}_z"] = (h[col] - g.transform("median")) / g.transform("std").clip(lower=0.3)
    h["경보"] = (h.active_kw_z.abs() > threshold) | (h.power_factor_z.abs() > threshold)

    fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    ax[0].plot(h.ts, h.active_kw, lw=0.5); ax[0].set_ylabel("kW")
    ax[0].scatter(h.ts[h.경보], h.active_kw[h.경보], color="orange", s=8, label="경보")
    ax[1].plot(h.ts, h.power_factor, lw=0.5, color="gray"); ax[1].set_ylabel("역률(%)")
    note = ""
    if _shared.SOURCES.get(source) == "sim":
        truth = load_anomalies().query("equipment == @equipment")
        for a in truth.itertuples():
            for x in ax:
                x.axvspan(a.start, a.end, color="red", alpha=0.2)
        note = "빨간 띠 = 미리 넣어 둔 정답 이상 구간. " + (", ".join(sorted(set(truth.type))) or "이 설비에는 없음")
    ax[0].legend(); ax[0].set_title(f"{equipment}: 이상 감지 (기준 {threshold}배)")
    fig.tight_layout()

    alarms = h[h.경보]
    days = (alarms.groupby(alarms.ts.dt.date)
            .agg(경보_시간수=("경보", "size"), 평균_kW=("active_kw", "mean"), 평균_역률=("power_factor", "mean"))
            .round(1).sort_values("경보_시간수", ascending=False).head(15).reset_index().rename(columns={"ts": "날짜"}))
    summary = f"### 경보 {len(alarms)}시간 / 전체 {len(h):,}시간\n{note}"
    return summary, fig, days


with gr.Blocks(title="설비 이상 감지 알리미") as demo:
    gr.Markdown("# 🚨 설비 이상 감지 알리미\n평소(같은 요일·같은 시각)보다 크게 벗어난 시간을 찾습니다. 전력과 역률을 함께 봅니다.")
    with gr.Row():
        source = gr.Dropdown(_shared.available_sources(), value=_shared.DEFAULT_SOURCE, label="데이터")
        equipment = gr.Dropdown(EQUIPMENT, value="분쇄기(1)", label="설비")
        threshold = gr.Slider(2, 4.5, value=3, step=0.5, label="경보 기준 (평소 흔들림의 몇 배)")
    btn = gr.Button("찾기", variant="primary")
    summary = gr.Markdown()
    chart = gr.Plot()
    days = gr.Dataframe(label="경보가 많은 날 (상위 15일)")
    btn.click(detect, [source, equipment, threshold], [summary, chart, days], api_name="detect")

if __name__ == "__main__":
    _shared.launch(demo)
