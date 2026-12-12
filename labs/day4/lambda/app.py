"""AWS Lambda 예측 함수. 직접 호출(Invoke)과 함수 URL(HTTP) 모두 받는다.

입력 예: {"hour": 14, "dow": 2, "lag_24": 101.3, "lag_168": 99.8, "roll_24": 72.4}
      또는 여러 개: {"instances": [{...}, {...}]}
출력 예: {"predictions": [102.7], "unit": "kW", "model": {...}}
"""
import json
from pathlib import Path

import joblib
import pandas as pd

HERE = Path(__file__).resolve().parent
MODEL = joblib.load(HERE / "model.joblib")          # 컨테이너가 뜰 때 한 번만 읽음
INFO = json.loads((HERE / "model_info.json").read_text(encoding="utf-8"))
FEATURES = INFO["features"]


def _response(status: int, body: dict) -> dict:
    return {"statusCode": status, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body, ensure_ascii=False)}


def handler(event, context):
    # 함수 URL 로 오면 요청 본문이 event["body"] 문자열에 들어 있다
    if isinstance(event, dict) and "body" in event:
        try:
            event = json.loads(event["body"] or "{}")
        except json.JSONDecodeError:
            return _response(400, {"error": "본문이 JSON 이 아닙니다"})
    rows = event.get("instances") or [event]
    missing = [f for f in FEATURES if any(f not in r for r in rows)]
    if missing:
        return _response(400, {"error": f"필요한 값이 없습니다: {missing}", "features": FEATURES})
    X = pd.DataFrame(rows)[FEATURES].astype(float)
    preds = [round(float(p), 2) for p in MODEL.predict(X)]
    return _response(200, {"predictions": preds, "unit": "kW", "model": INFO})
