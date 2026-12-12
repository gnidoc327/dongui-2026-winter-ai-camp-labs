"""AWS Lambda 예측 함수. 직접 호출(Invoke)과 함수 URL(HTTP) 모두 받는다.

입력 예: {"hour": 14, "dow": 2, "lag_24": 101.3, "lag_168": 99.8, "roll_24": 72.4}
      또는 여러 개: {"instances": [{...}, {...}]}
출력 예: {"predictions": [102.7], "unit": "kW", "model": {..., "source": "s3://.../models/"}}
"""
import json
import os
from pathlib import Path

import joblib
import pandas as pd

HERE = Path(__file__).resolve().parent


def load_model():
    """모델 읽기. MODEL_BUCKET 이 있으면 S3의 MODEL_PREFIX(기본 models/) 에서 받고, 안 되면 이미지에 넣어 둔 모델을 쓴다.

    여러 학생이 한 버킷을 같이 쓰면 MODEL_PREFIX 를 models/s07/ 처럼 학생마다 다르게 둔다.

    모델을 S3에 두면, 다시 학습했을 때 이미지를 새로 만들지 않고 S3에 올리기만 하면 된다.
    """
    bucket = os.environ.get("MODEL_BUCKET")
    prefix = os.environ.get("MODEL_PREFIX", "models/")
    if bucket:
        try:
            import boto3  # Lambda 기본 이미지에 들어 있음
            s3 = boto3.client("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL") or None)
            for name in ("model.joblib", "model_info.json"):
                s3.download_file(bucket, f"{prefix}{name}", f"/tmp/{name}")
            info = json.loads(Path("/tmp/model_info.json").read_text(encoding="utf-8"))
            return joblib.load("/tmp/model.joblib"), {**info, "source": f"s3://{bucket}/{prefix}"}
        except Exception as e:  # noqa: BLE001 — S3가 안 되면 이미지 안의 모델로 계속 동작
            print(f"S3에서 모델을 받지 못해 이미지 안의 모델을 씁니다: {e}")
            info = json.loads((HERE / "model_info.json").read_text(encoding="utf-8"))
            return joblib.load(HERE / "model.joblib"), {**info, "source": "image", "s3_error": str(e)[:200]}
    info = json.loads((HERE / "model_info.json").read_text(encoding="utf-8"))
    return joblib.load(HERE / "model.joblib"), {**info, "source": "image"}


MODEL, INFO = load_model()                           # 컨테이너가 뜰 때 한 번만 읽음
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
