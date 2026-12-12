#!/usr/bin/env bash
# 로컬 AWS(Floci)에 예측 Lambda 를 배포한다. 실제 AWS 와 같은 명령이고 주소만 다르다.
#   cd labs/day4 && docker compose up -d     (Floci 실행)
#   cd lambda && bash deploy_floci.sh
set -euo pipefail
cd "$(dirname "$0")"

export AWS_ENDPOINT_URL=http://localhost:4566 AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test AWS_DEFAULT_REGION=us-east-1
NAME=power-predict
BUCKET=power-models
S3_FROM_LAMBDA=${S3_FROM_LAMBDA:-http://floci:4566}   # Lambda 컨테이너 안에서 본 Floci 주소

command -v aws >/dev/null || { echo "❌ AWS CLI 가 없습니다. 세팅 가이드 5단계(AWS CLI 설치) 후 다시."; exit 1; }
docker info >/dev/null 2>&1 || { echo "❌ Docker 가 꺼져 있습니다. Docker Desktop 을 켜고 다시."; exit 1; }
curl -s -o /dev/null http://localhost:4566 || { echo "❌ Floci 가 꺼져 있습니다. labs 폴더에서 (cd day4 && docker compose up -d --wait) 후 다시."; exit 1; }
[ -f model.joblib ] || (cd ../.. && uv run python day4/lambda/train.py)

echo "1) 이미지 만들기"
docker build -q -t $NAME:latest . >/dev/null

echo "2) ECR 저장소 만들고 이미지 올리기"
aws ecr describe-repositories --repository-names $NAME >/dev/null 2>&1 || aws ecr create-repository --repository-name $NAME >/dev/null
URI=$(aws ecr describe-repositories --repository-names $NAME --query 'repositories[0].repositoryUri' --output text)
TAG=$(date +%Y%m%d-%H%M%S)   # 배포마다 새 태그 (같은 :latest 를 다시 쓰면 예전 이미지로 도는 일이 있음)
docker tag $NAME:latest "$URI:$TAG"
docker push -q "$URI:$TAG" >/dev/null
echo "   $URI:$TAG"

echo "3) 모델 파일을 S3에 올리기 (s3://$BUCKET/models/)"
aws s3 mb "s3://$BUCKET" >/dev/null 2>&1 || true
aws s3 cp model.joblib "s3://$BUCKET/models/model.joblib" --quiet
aws s3 cp model_info.json "s3://$BUCKET/models/model_info.json" --quiet

echo "4) Lambda 함수 만들기(있으면 새 이미지로 교체)"
ENV="Variables={MODEL_BUCKET=$BUCKET,S3_ENDPOINT_URL=$S3_FROM_LAMBDA}"
if aws lambda get-function --function-name $NAME >/dev/null 2>&1; then
  aws lambda update-function-code --function-name $NAME --image-uri "$URI:$TAG" >/dev/null
  aws lambda wait function-updated-v2 --function-name $NAME
  aws lambda update-function-configuration --function-name $NAME --environment "$ENV" >/dev/null
else
  aws lambda create-function --function-name $NAME --package-type Image --code ImageUri="$URI:$TAG" \
    --role arn:aws:iam::000000000000:role/lambda-role --timeout 30 --memory-size 1024 --environment "$ENV" >/dev/null
fi
aws lambda wait function-active-v2 --function-name $NAME
aws lambda wait function-updated-v2 --function-name $NAME

echo "5) 함수 URL 만들기"
aws lambda get-function-url-config --function-name $NAME >/dev/null 2>&1 || \
  aws lambda create-function-url-config --function-name $NAME --auth-type NONE >/dev/null
URL=$(aws lambda get-function-url-config --function-name $NAME --query FunctionUrl --output text)

echo "6) 시험 호출 (model.source 가 s3:// 면 S3에서 모델을 받은 것)"
aws lambda invoke --function-name $NAME --cli-binary-format raw-in-base64-out \
  --payload '{"hour":14,"dow":2,"lag_24":104.47,"lag_168":129.58,"roll_24":85.35}' /tmp/power-predict-out.json >/dev/null
cat /tmp/power-predict-out.json; echo
echo
echo "완료. 단계별 검사: uv run python day4/lambda/check_aws.py   (labs 폴더에서)"
echo "service/.env.local 에 다음 줄을 넣으세요:"
echo "PREDICT_URL=$URL"
