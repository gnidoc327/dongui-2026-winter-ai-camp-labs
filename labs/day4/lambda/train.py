"""예측 모델을 학습해 model.joblib 로 저장한다 (Lambda 이미지에 함께 들어감).

    # labs 폴더에서
    uv run python day4/lambda/train.py

공장 전체 전력(kW)을 1시간 앞을 예측한다. 2-4 노트북과 같은 피처를 쓴다.
"""
import json
import sys
from pathlib import Path

import joblib
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from common.data import load_power  # noqa: E402

FEATURES = ["hour", "dow", "lag_24", "lag_168", "roll_24"]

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

joblib.dump(model, HERE / "model.joblib")
(HERE / "model_info.json").write_text(json.dumps({
    "features": FEATURES, "target": "공장 전체 전력(kW), 1시간 평균",
    "test_mae_kw": round(mae, 2), "sklearn": sklearn.__version__,
}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"저장: model.joblib (4월 MAE {mae:.2f}kW, scikit-learn {sklearn.__version__})")
