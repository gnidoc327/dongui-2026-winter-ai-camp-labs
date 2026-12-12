"""예측 모델 품질 점검 (Kiro Hook 실습용).

    uv run python tools/check_forecast.py           # 기준: MAE 7kW 이하면 통과
    uv run python tools/check_forecast.py --max 5

2-4 노트북과 같은 방식(단, 공휴일 피처는 빼고 시각·요일·지난 값만)으로 공장 전체 전력을 예측해, 4월 평균 오차(MAE)가 기준을 넘으면 실패(종료 코드 1)한다.
Kiro Hook이 이 스크립트를 실행하면, 실패했을 때 오류 내용이 Kiro에게 전달된다.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.metrics import mean_absolute_error  # noqa: E402

from common.data import load_power  # noqa: E402

FEATURES = ["hour", "dow", "lag_24", "lag_168", "roll_24"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=float, default=7.0, help="허용하는 최대 MAE(kW)")
    args = ap.parse_args()

    h = load_power("1h")
    d = h.groupby("ts").active_kw.sum().rename("y").to_frame()
    d["hour"], d["dow"] = d.index.hour, d.index.day_of_week
    d["lag_24"], d["lag_168"] = d.y.shift(24), d.y.shift(168)
    d["roll_24"] = d.y.shift(1).rolling(24).mean()
    d = d.dropna()
    train, test = d[d.index < "2025-04-01"], d[d.index >= "2025-04-01"]
    model = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=0)
    model.fit(train[FEATURES], train.y)
    mae = mean_absolute_error(test.y, model.predict(test[FEATURES]))
    if mae > args.max:
        print(f"[실패] 4월 예측 MAE {mae:.2f}kW > 기준 {args.max}kW. 피처나 모델을 점검하세요.", file=sys.stderr)
        return 1
    print(f"[통과] 4월 예측 MAE {mae:.2f}kW (기준 {args.max}kW 이하)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
