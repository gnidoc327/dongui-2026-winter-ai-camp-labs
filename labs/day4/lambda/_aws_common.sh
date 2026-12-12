# 실제 AWS 스크립트(deploy_aws.sh, update_model.sh, cleanup_aws.sh)가 같이 쓰는 설정.
# 한 AWS 계정을 여러 학생이 같이 쓰므로, 내 자원 이름에는 꼭 내 이름(STUDENT)을 붙인다.
#
#   내 Lambda 함수      power-predict-<STUDENT>
#   내 모델 파일        s3://<공용 버킷>/models/<STUDENT>/
#   공용(강사가 준비)   버킷 power-predict-models-<계정>-<리전>, 실행 역할 power-predict-lambda-role,
#                       이미지 저장소 power-predict (태그 course-arm64)

die() { echo "❌ $*" >&2; exit 1; }

command -v aws >/dev/null 2>&1 || die "AWS CLI 가 없습니다. 1일차 세팅 안내(setup-guide)의 AWS CLI 설치를 먼저 하세요."

# 내 이름: STUDENT=s07 처럼 한 번 넣으면 .student 파일에 저장해 두고 다음부터 자동으로 씀
STUDENT_FILE="$(dirname "${BASH_SOURCE[0]}")/.student"
if [ -z "${STUDENT:-}" ] && [ -f "$STUDENT_FILE" ]; then STUDENT=$(cat "$STUDENT_FILE"); fi
[ -n "${STUDENT:-}" ] || die "내 이름이 없습니다. 강사가 알려 준 번호로 실행하세요. 예: STUDENT=s07 bash day4/lambda/deploy_aws.sh"
STUDENT=$(echo "$STUDENT" | tr 'A-Z' 'a-z')
echo "$STUDENT" | grep -Eq '^[a-z0-9][a-z0-9-]{1,19}$' || die "STUDENT 는 영문 소문자·숫자·- 로 2~20자입니다 (지금: $STUDENT)"
echo "$STUDENT" > "$STUDENT_FILE"

COURSE_TAG=dongui-2026w
NAME=power-predict-$STUDENT                    # 내 함수 이름
PREFIX=models/$STUDENT/                        # 공용 버킷 안의 내 폴더
ROLE_NAME=${ROLE_NAME:-power-predict-lambda-role}
SHARED_REPO=${SHARED_REPO:-power-predict}

if [ -n "${AWS_TEST_ENDPOINT:-}" ]; then
  # 강사 시험용: 실제 AWS 대신 Floci 에 같은 절차를 돌려 본다
  export AWS_ENDPOINT_URL=$AWS_TEST_ENDPOINT AWS_ACCESS_KEY_ID=test AWS_SECRET_ACCESS_KEY=test
  REGION=us-east-1
  LAMBDA_EXTRA_ENV=",S3_ENDPOINT_URL=http://floci:4566"
else
  unset AWS_ENDPOINT_URL   # 혹시 Floci 주소가 남아 있으면 지움
  REGION=${REGION:-ap-northeast-2}
  LAMBDA_EXTRA_ENV=""
fi
# 여러 학생이 동시에 배포하면 AWS 가 잠깐 거절(Rate exceeded)할 수 있어 알아서 몇 번 다시 시도하게 함
export AWS_DEFAULT_REGION=$REGION AWS_PAGER="" AWS_RETRY_MODE=adaptive AWS_MAX_ATTEMPTS=8

ACCOUNT=$(aws sts get-caller-identity --query Account --output text 2>/dev/null) || \
  die "AWS 로그인이 안 되어 있습니다. 'aws configure' (또는 'aws sso login', 프로필 이름이 default 가 아니면 export AWS_PROFILE=이름) 후 다시. 확인: aws sts get-caller-identity"
BUCKET=${BUCKET:-power-predict-models-$ACCOUNT-$REGION}   # 버킷 이름은 전 세계에서 하나뿐이어야 해서 계정 번호를 붙임
