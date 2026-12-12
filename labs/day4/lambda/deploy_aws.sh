#!/usr/bin/env bash
# 실제 AWS 에 예측 Lambda 를 배포한다. [검증 필요: 실제 AWS 계정에서 아직 돌려 보지 않음]
#   필요: AWS CLI 자격 증명(aws configure 또는 aws sso login), ECR·Lambda·IAM 권한
#   cd labs/day4/lambda && REGION=ap-northeast-2 bash deploy_aws.sh
set -euo pipefail
cd "$(dirname "$0")"
unset AWS_ENDPOINT_URL   # 혹시 Floci 주소가 남아 있으면 지움

REGION=${REGION:-ap-northeast-2}
NAME=${NAME:-power-predict}
ARCH=$(uname -m | sed 's/x86_64/x86_64/; s/aarch64/arm64/')   # 맥(M칩)=arm64, 대부분 윈도우 노트북=x86_64
PLATFORM=$([ "$ARCH" = "arm64" ] && echo linux/arm64 || echo linux/amd64)
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REPO="$ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$NAME"
export AWS_DEFAULT_REGION=$REGION

[ -f model.joblib ] || (cd ../.. && uv run python day4/lambda/train.py)

echo "1) 이미지 만들기 ($PLATFORM)"
# Lambda 는 OCI 이미지 인덱스를 받지 않아서 --provenance=false 로 단일 이미지로 만든다
docker buildx build --platform $PLATFORM --provenance=false -t $NAME:latest --load . >/dev/null

echo "2) ECR 에 올리기"
aws ecr describe-repositories --repository-names $NAME >/dev/null 2>&1 || aws ecr create-repository --repository-name $NAME >/dev/null
aws ecr get-login-password | docker login --username AWS --password-stdin "${REPO%%/*}" >/dev/null
docker tag $NAME:latest "$REPO:latest"
docker push -q "$REPO:latest" >/dev/null

echo "3) 실행 역할(IAM Role) 준비"
ROLE_NAME=${NAME}-role
if ! ROLE_ARN=$(aws iam get-role --role-name $ROLE_NAME --query Role.Arn --output text 2>/dev/null); then
  ROLE_ARN=$(aws iam create-role --role-name $ROLE_NAME --query Role.Arn --output text \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}')
  aws iam attach-role-policy --role-name $ROLE_NAME --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  sleep 10   # 새 역할이 퍼질 때까지 잠깐 기다림
fi

echo "4) Lambda 함수 만들기(있으면 새 이미지로 교체)"
if aws lambda get-function --function-name $NAME >/dev/null 2>&1; then
  aws lambda update-function-code --function-name $NAME --image-uri "$REPO:latest" >/dev/null
else
  aws lambda create-function --function-name $NAME --package-type Image --code ImageUri="$REPO:latest" \
    --role "$ROLE_ARN" --architectures $ARCH --timeout 30 --memory-size 1024 >/dev/null
fi
aws lambda wait function-active-v2 --function-name $NAME
aws lambda wait function-updated-v2 --function-name $NAME

echo "5) 함수 URL (누구나 호출 가능. 수업용. 실서비스는 인증을 거세요)"
if ! aws lambda get-function-url-config --function-name $NAME >/dev/null 2>&1; then
  aws lambda create-function-url-config --function-name $NAME --auth-type NONE >/dev/null
  aws lambda add-permission --function-name $NAME --statement-id url-public --action lambda:InvokeFunctionUrl \
    --principal '*' --function-url-auth-type NONE >/dev/null
  aws lambda add-permission --function-name $NAME --statement-id url-public-invoke --action lambda:InvokeFunction \
    --principal '*' --invoked-via-function-url >/dev/null 2>&1 || true
fi
URL=$(aws lambda get-function-url-config --function-name $NAME --query FunctionUrl --output text)

echo "6) 시험 호출"
curl -s -X POST "$URL" -H 'content-type: application/json' \
  -d '{"hour":14,"dow":2,"lag_24":104.47,"lag_168":129.58,"roll_24":85.35}'; echo
echo
echo "완료. Vercel 환경변수 PREDICT_URL=$URL"
echo "다 쓰고 나면 지우기: aws lambda delete-function --function-name $NAME && aws ecr delete-repository --repository-name $NAME --force"
