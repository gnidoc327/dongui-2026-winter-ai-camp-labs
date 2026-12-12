#!/usr/bin/env bash
# 실제 AWS 에 내 예측 Lambda 를 배포하고, 끝나면 바로 검사(check_aws.py)까지 한다.
#   cd ~/dongui-2026-winter-ai-camp-labs/labs
#   STUDENT=s07 bash day4/lambda/deploy_aws.sh      (처음 한 번. 다음부터는 STUDENT 생략 가능)
#
# 한 계정을 같이 쓰므로 내 자원에는 이름(s07)이 붙는다. 남의 함수·파일은 건드리지 않는다.
# 이미지: 강사가 올려 둔 공용 이미지(power-predict:course-arm64)를 쓴다. 1.3GB 를 학생마다 올리지 않도록.
#         app.py 를 고쳐서 내 이미지를 쓰고 싶으면 BUILD=1 을 붙인다(power-predict-<이름> 저장소에 올림).
#
set -euo pipefail
cd "$(dirname "$0")"
source ./_aws_common.sh

echo "0) 확인: 계정 $ACCOUNT · 리전 $REGION · 내 이름 $STUDENT · 함수 $NAME"
[ -f model.joblib ] || (cd ../.. && uv run python day4/lambda/train.py)

echo "1) 이미지 고르기"
IMAGE=${IMAGE:-}
ARCH=""
if [ -z "$IMAGE" ] && [ "${BUILD:-0}" != "1" ]; then
  SHARED_URI=$(aws ecr describe-repositories --repository-names "$SHARED_REPO" \
    --query 'repositories[0].repositoryUri' --output text 2>/dev/null || true)
  for a in arm64 x86_64; do
    if [ -n "$SHARED_URI" ] && [ "$SHARED_URI" != "None" ] && \
       aws ecr describe-images --repository-name "$SHARED_REPO" --image-ids imageTag=course-$a >/dev/null 2>&1; then
      IMAGE="$SHARED_URI:course-$a"; ARCH=$a; break
    fi
  done
  [ -n "$IMAGE" ] && echo "   공용 이미지 사용: $IMAGE"
fi
if [ -z "$IMAGE" ]; then
  command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 || die "Docker 가 꺼져 있습니다. Docker Desktop 을 켜고 다시."
  ARCH=$(uname -m | sed 's/aarch64/arm64/')   # 맥(M칩)=arm64, 대부분 윈도우 노트북=x86_64
  PLATFORM=$([ "$ARCH" = "arm64" ] && echo linux/arm64 || echo linux/amd64)
  REPO_NAME=$NAME
  echo "   공용 이미지가 없거나 BUILD=1 → 내 이미지를 만들어 $REPO_NAME 에 올립니다 ($PLATFORM, 처음 3~5분)"
  if ! aws ecr describe-repositories --repository-names "$REPO_NAME" >/dev/null 2>&1; then
    aws ecr create-repository --repository-name "$REPO_NAME" \
      --tags Key=course,Value=$COURSE_TAG Key=student,Value=$STUDENT >/dev/null
    # 오래된 이미지는 최근 3개만 남기고 지움 (저장 비용)
    aws ecr put-lifecycle-policy --repository-name "$REPO_NAME" --lifecycle-policy-text \
      '{"rules":[{"rulePriority":1,"description":"keep 3","selection":{"tagStatus":"any","countType":"imageCountMoreThan","countNumber":3},"action":{"type":"expire"}}]}' \
      >/dev/null 2>&1 || true
  fi
  REPO_URI=$(aws ecr describe-repositories --repository-names "$REPO_NAME" --query 'repositories[0].repositoryUri' --output text)
  # Lambda 는 OCI 이미지 인덱스를 받지 않아서 --provenance=false 로 단일 이미지로 만든다
  docker buildx build --platform "$PLATFORM" --provenance=false -t "$REPO_NAME:latest" --load . >/dev/null
  aws ecr get-login-password | docker login --username AWS --password-stdin "${REPO_URI%%/*}" >/dev/null 2>&1 \
    || [ -n "${AWS_TEST_ENDPOINT:-}" ] || die "이미지 저장소(ECR) 로그인 실패. aws sts get-caller-identity 로 로그인 확인, 계속이면 강사에게 (ecr:GetAuthorizationToken 권한)"
  TAG=$(date +%Y%m%d-%H%M%S)   # 배포마다 새 태그 (같은 :latest 를 다시 쓰면 예전 이미지로 도는 일이 있음)
  docker tag "$REPO_NAME:latest" "$REPO_URI:$TAG"
  docker push -q "$REPO_URI:$TAG" >/dev/null
  IMAGE="$REPO_URI:$TAG"
  echo "   $IMAGE"
fi
[ -n "$ARCH" ] || ARCH=$(echo "$IMAGE" | grep -q x86_64 && echo x86_64 || echo arm64)

echo "2) 모델 파일을 S3에 올리기 (s3://$BUCKET/$PREFIX)"
if ! aws s3api head-bucket --bucket "$BUCKET" >/dev/null 2>&1; then
  echo "   공용 버킷이 없어 새로 만듭니다 (보통은 강사가 미리 만들어 둠)"
  aws s3 mb "s3://$BUCKET" >/dev/null || die "버킷을 만들 권한이 없습니다. 강사에게 공용 버킷 준비를 요청하세요."
fi
aws s3 cp model.joblib "s3://$BUCKET/${PREFIX}model.joblib" --quiet
aws s3 cp model_info.json "s3://$BUCKET/${PREFIX}model_info.json" --quiet

echo "3) 실행 역할(IAM Role) 확인: $ROLE_NAME"
if ! ROLE_ARN=$(aws iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text 2>/dev/null); then
  echo "   공용 역할이 없어 새로 만듭니다 (보통은 강사가 미리 만들어 둠)"
  ROLE_ARN=$(aws iam create-role --role-name "$ROLE_NAME" --query Role.Arn --output text \
    --assume-role-policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}') \
    || die "역할을 만들 권한이 없습니다. 강사에게 공용 역할($ROLE_NAME) 준비를 요청하세요."
  aws iam attach-role-policy --role-name "$ROLE_NAME" --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  # 이 버킷의 models/ 만 읽을 수 있게 (필요한 만큼만 권한 주기)
  aws iam put-role-policy --role-name "$ROLE_NAME" --policy-name read-models --policy-document \
    "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"s3:GetObject\",\"Resource\":\"arn:aws:s3:::$BUCKET/models/*\"}]}"
  sleep 10   # 새 역할이 퍼질 때까지 잠깐 기다림
fi

echo "4) 내 Lambda 함수 만들기(있으면 새 이미지로 교체): $NAME"
ENV="Variables={MODEL_BUCKET=$BUCKET,MODEL_PREFIX=$PREFIX$LAMBDA_EXTRA_ENV}"
if aws lambda get-function --function-name "$NAME" >/dev/null 2>&1; then
  aws lambda update-function-code --function-name "$NAME" --image-uri "$IMAGE" --architectures "$ARCH" >/dev/null
  aws lambda wait function-updated-v2 --function-name "$NAME"
  aws lambda update-function-configuration --function-name "$NAME" --environment "$ENV" >/dev/null
else
  aws lambda create-function --function-name "$NAME" --package-type Image --code ImageUri="$IMAGE" \
    --role "$ROLE_ARN" --architectures "$ARCH" --timeout 30 --memory-size 1024 --environment "$ENV" \
    --tags course=$COURSE_TAG,student=$STUDENT >/dev/null
fi
aws lambda wait function-active-v2 --function-name "$NAME"
aws lambda wait function-updated-v2 --function-name "$NAME"

echo "5) 함수 URL (누구나 호출 가능. 수업용. 실서비스는 인증을 거세요)"
aws lambda get-function-url-config --function-name "$NAME" >/dev/null 2>&1 || \
  aws lambda create-function-url-config --function-name "$NAME" --auth-type NONE >/dev/null
# 공개 호출 권한 두 가지. 이미 있으면(ResourceConflict) 넘어가고, 다른 실패는 화면에 보여 준다
add_perm() {
  local out
  out=$(aws lambda add-permission --function-name "$NAME" --principal '*' "$@" 2>&1) && return 0
  echo "$out" | grep -q ResourceConflict && return 0
  if echo "$out" | grep -qi "unknown options"; then
    echo "   ⚠️  AWS CLI 가 오래돼 '$*' 옵션을 모릅니다 (지금 $(aws --version 2>&1 | cut -d' ' -f1))."
    echo "      AWS CLI 를 최신으로 바꾼 뒤 이 스크립트를 다시 돌리세요 (세팅 가이드의 AWS CLI 설치 부분)."
  else
    echo "   ⚠️  공개 호출 권한을 못 넣었습니다: $(echo "$out" | tail -1)"
  fi
}
add_perm --statement-id url-public --action lambda:InvokeFunctionUrl --function-url-auth-type NONE
add_perm --statement-id url-public-invoke --action lambda:InvokeFunction --invoked-via-function-url

echo "6) 검사"
cd ../..
TARGET=aws STUDENT=$STUDENT REGION=$REGION uv run python day4/lambda/check_aws.py
echo
echo "모델만 바꾸려면: TARGET=aws bash day4/lambda/update_model.sh"
echo "다 쓰고 나면 지우기: bash day4/lambda/cleanup_aws.sh"
