#!/usr/bin/env bash
# 실제 AWS 에서 내 자원만 지운다 (내 함수, 내 이미지 저장소, 공용 버킷 안의 내 폴더).
# 공용 버킷·역할·공용 이미지는 강사가 지우므로 건드리지 않는다.
#   bash day4/lambda/cleanup_aws.sh
set -euo pipefail
cd "$(dirname "$0")"
source ./_aws_common.sh

echo "지울 것: 함수 $NAME · 저장소 $NAME(있으면) · s3://$BUCKET/$PREFIX"
aws lambda delete-function-url-config --function-name "$NAME" >/dev/null 2>&1 || true
if aws lambda get-function --function-name "$NAME" >/dev/null 2>&1; then
  aws lambda delete-function --function-name "$NAME" >/dev/null && echo "  함수 지움" || echo "  ⚠️  함수를 못 지웠습니다 (위 오류를 강사에게)"
else
  echo "  함수 없음"
fi
if aws ecr describe-repositories --repository-names "$NAME" >/dev/null 2>&1; then
  aws ecr delete-repository --repository-name "$NAME" --force >/dev/null && echo "  저장소 지움" || echo "  ⚠️  저장소를 못 지웠습니다 (위 오류를 강사에게)"
else
  echo "  내 저장소 없음 (BUILD=1 을 안 썼으면 정상)"
fi
if [ -n "$(aws s3 ls "s3://$BUCKET/$PREFIX" 2>/dev/null)" ]; then
  aws s3 rm "s3://$BUCKET/$PREFIX" --recursive --quiet && echo "  모델 파일 지움" || echo "  ⚠️  모델 파일을 못 지웠습니다 (위 오류를 강사에게)"
else
  echo "  모델 파일 없음"
fi
