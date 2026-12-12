#!/usr/bin/env bash
# 로컬 AWS(Floci)에 예측 Lambda 를 배포한다. 실제 AWS 와 같은 명령이고 주소만 다르다.
#   cd labs/day4 && docker compose up -d     (Floci 실행)
#   cd lambda && bash deploy_floci.sh
set -euo pipefail
cd "$(dirname "$0")"

export AWS_ENDPOINT_URL=http://localhost:4566 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=us-east-1
NAME=power-predict

[ -f model.joblib ] || (cd ../.. && uv run python day4/lambda/train.py)

echo "1) 이미지 만들기"
docker build -q -t $NAME:latest . >/dev/null

echo "2) ECR 저장소 만들고 이미지 올리기"
aws ecr describe-repositories --repository-names $NAME >/dev/null 2>&1 || aws ecr create-repository --repository-name $NAME >/dev/null
URI=$(aws ecr describe-repositories --repository-names $NAME --query 'repositories[0].repositoryUri' --output text)
docker tag $NAME:latest "$URI:latest"
docker push -q "$URI:latest" >/dev/null
echo "   $URI:latest"

echo "3) Lambda 함수 만들기(있으면 새 이미지로 교체)"
if aws lambda get-function --function-name $NAME >/dev/null 2>&1; then
  aws lambda update-function-code --function-name $NAME --image-uri "$URI:latest" >/dev/null
else
  aws lambda create-function --function-name $NAME --package-type Image --code ImageUri="$URI:latest" \
    --role arn:aws:iam::000000000000:role/lambda-role --timeout 30 --memory-size 1024 >/dev/null
fi
aws lambda wait function-active-v2 --function-name $NAME
aws lambda wait function-updated-v2 --function-name $NAME

echo "4) 함수 URL 만들기"
aws lambda get-function-url-config --function-name $NAME >/dev/null 2>&1 || \
  aws lambda create-function-url-config --function-name $NAME --auth-type NONE >/dev/null
URL=$(aws lambda get-function-url-config --function-name $NAME --query FunctionUrl --output text)

echo "5) 시험 호출"
aws lambda invoke --function-name $NAME --cli-binary-format raw-in-base64-out \
  --payload '{"hour":14,"dow":2,"lag_24":104.47,"lag_168":129.58,"roll_24":85.35}' /tmp/power-predict-out.json >/dev/null
cat /tmp/power-predict-out.json; echo
echo
echo "완료. service/.env.local 에 다음 줄을 넣으세요:"
echo "PREDICT_URL=$URL"
