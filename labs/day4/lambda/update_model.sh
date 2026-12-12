#!/usr/bin/env bash
# 모델만 바꾸기: 다시 학습 → S3에 올리기 → Lambda가 새 모델을 읽게 하기. Docker 이미지는 다시 만들지 않는다.
#   bash day4/lambda/update_model.sh                     (labs 폴더에서, 로컬 Floci)
#   MAX_ITER=50 bash day4/lambda/update_model.sh         (학습 설정을 바꿔서)
#   TARGET=aws REGION=ap-northeast-2 bash day4/lambda/update_model.sh   (실제 AWS, deploy_aws.sh 를 한 번 돌린 뒤)
set -euo pipefail
cd "$(dirname "$0")"

NAME=${NAME:-power-predict}
if [ "${TARGET:-floci}" = "aws" ]; then
  unset AWS_ENDPOINT_URL
  export AWS_DEFAULT_REGION=${REGION:-ap-northeast-2}
  BUCKET=$(aws lambda get-function-configuration --function-name $NAME --query Environment.Variables.MODEL_BUCKET --output text)
else
  export AWS_ENDPOINT_URL=http://localhost:4566 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=us-east-1
  BUCKET=power-models
fi

echo "1) 다시 학습"
(cd ../.. && uv run python day4/lambda/train.py)

echo "2) S3에 올리기 (s3://$BUCKET/models/)"
aws s3 cp model.joblib "s3://$BUCKET/models/model.joblib" --quiet
aws s3 cp model_info.json "s3://$BUCKET/models/model_info.json" --quiet

echo "3) Lambda가 새 모델을 읽게 하기 (환경변수 MODEL_VERSION 을 바꾸면 새 컨테이너로 시작)"
VARS=$(aws lambda get-function-configuration --function-name $NAME --query Environment.Variables --output json |
  python3 -c "import json,sys,time; v=json.load(sys.stdin) or {}; v['MODEL_VERSION']=time.strftime('%Y%m%d-%H%M%S'); print(json.dumps({'Variables': v}))")
aws lambda update-function-configuration --function-name $NAME --environment "$VARS" >/dev/null
aws lambda wait function-updated-v2 --function-name $NAME

echo "4) 시험 호출 (trained_at 이 방금 시각이면 성공)"
URL=$(aws lambda get-function-url-config --function-name $NAME --query FunctionUrl --output text)
curl -s -X POST "$URL" -H 'content-type: application/json' \
  -d '{"hour":14,"dow":2,"lag_24":104.47,"lag_168":129.58,"roll_24":85.35}'; echo
