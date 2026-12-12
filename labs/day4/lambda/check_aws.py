"""예측 Lambda 가 제대로 배포됐는지 단계별로 검사한다. 어디가 안 됐는지와 고치는 법을 같이 보여 준다.

  cd ~/dongui-2026-winter-ai-camp-labs/labs
  uv run python day4/lambda/check_aws.py               로컬 Floci 검사
  TARGET=aws uv run python day4/lambda/check_aws.py    실제 AWS 검사 (deploy_aws.sh 가 마지막에 자동으로 돌림)

전부 ✅ 이면 마지막 줄의 PREDICT_URL 을 service/.env.local 과 Vercel 환경변수에 넣는다.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, EndpointConnectionError

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("TARGET", "floci").lower()
SAMPLE = {"hour": 14, "dow": 2, "lag_24": 104.47, "lag_168": 129.58, "roll_24": 85.35}

if TARGET == "aws":
    saved = HERE / ".student"   # deploy_aws.sh 가 저장해 둔 내 이름
    student = os.environ.get("STUDENT") or (saved.read_text().strip() if saved.exists() else "")
    if not student:
        sys.exit("❌ 내 이름이 없습니다. 예: STUDENT=s07 TARGET=aws uv run python day4/lambda/check_aws.py")
    NAME = f"power-predict-{student.lower()}"
    REGION = os.environ.get("REGION") or "ap-northeast-2"   # deploy_aws.sh(_aws_common.sh) 와 같은 규칙
    KW = {"region_name": REGION}   # AWS_ENDPOINT_URL 이 있으면 boto3 가 알아서 씀(강사 시험용)
    REDEPLOY = "bash day4/lambda/deploy_aws.sh"
    REBUILD = "BUILD=1 bash day4/lambda/deploy_aws.sh"
else:
    NAME = "power-predict"
    REGION = "us-east-1"
    KW = {"region_name": REGION, "endpoint_url": "http://localhost:4566",
          "aws_access_key_id": "test", "aws_secret_access_key": "test"}
    REDEPLOY = "bash day4/lambda/deploy_floci.sh"
    REBUILD = REDEPLOY

CFG = Config(read_timeout=90, retries={"max_attempts": 1})
results = []   # (상태, 제목)


def report(status: str, title: str, detail: str = "", hint: str = ""):
    icon = {"ok": "✅", "warn": "⚠️ ", "fail": "❌", "skip": "⏭️ "}[status]
    print(f"{icon} {title}" + (f" — {detail}" if detail else ""))
    if hint and status in ("warn", "fail"):
        print(f"     → 고치는 법: {hint}")
    results.append((status, title))


def code_of(e: ClientError) -> str:
    return e.response.get("Error", {}).get("Code", "")


def finish():
    fails = [t for s, t in results if s == "fail"]
    warns = [t for s, t in results if s == "warn"]
    print()
    if fails:
        print(f"❌ {len(fails)}개 실패: {', '.join(fails)}. 위에서 처음 ❌ 난 곳부터 고치세요.")
        sys.exit(1)
    print("✅ 예측 서버 검사 통과" + (f" (주의 {len(warns)}개: {', '.join(warns)})" if warns else ""))


print(f"[검사 대상] {'실제 AWS' if TARGET == 'aws' else '로컬 Floci'} · 리전 {REGION} · 함수 {NAME}\n")

# 1. 로그인
sts = boto3.client("sts", config=CFG, **KW)
try:
    ident = sts.get_caller_identity()
    report("ok", "1 로그인", f"계정 {ident['Account']} · {ident['Arn'].split('/')[-1]}")
except EndpointConnectionError:
    if TARGET == "aws":
        report("fail", "1 로그인", "AWS 에 연결할 수 없음", "인터넷(학교 Wi-Fi 로그인 등) 확인 후 다시")
    else:
        report("fail", "1 로그인", "Floci 에 연결할 수 없음", "labs 폴더에서 (cd day4 && docker compose up -d) 로 Floci 를 켜기")
    finish()
except Exception as e:  # noqa: BLE001
    report("fail", "1 로그인", str(e)[:150], "aws configure (또는 aws sso login, 프로필이 default 가 아니면 export AWS_PROFILE=이름) 후 aws sts get-caller-identity 로 확인")
    finish()

lam = boto3.client("lambda", config=CFG, **KW)

# 2. 함수 상태
try:
    conf = lam.get_function_configuration(FunctionName=NAME)
except ClientError as e:
    hint = f"{REDEPLOY} 실행" if code_of(e) == "ResourceNotFoundException" else "Lambda 조회 권한이 있는지 강사에게 확인"
    report("fail", "2 Lambda 함수", f"{code_of(e)}: {NAME}", hint)
    finish()
state, upd = conf.get("State"), conf.get("LastUpdateStatus")
detail = f"상태 {state}/{upd} · {','.join(conf.get('Architectures', []))} · 메모리 {conf.get('MemorySize')}MB · 제한 {conf.get('Timeout')}초"
if state == "Active" and upd in (None, "Successful"):
    report("ok", "2 Lambda 함수", detail)
else:
    report("fail", "2 Lambda 함수", f"{detail} · {conf.get('StateReason') or conf.get('LastUpdateStatusReason') or ''}",
           f"1~2분 뒤 다시 검사, 계속이면 {REDEPLOY}")
env = conf.get("Environment", {}).get("Variables", {})
bucket, prefix = env.get("MODEL_BUCKET"), env.get("MODEL_PREFIX", "models/")

# 3. 이미지
try:
    image = lam.get_function(FunctionName=NAME).get("Code", {}).get("ImageUri", "")
    report("ok" if image else "warn", "3 이미지", image.split("/")[-1] or "이미지 주소 없음",
           f"{REDEPLOY} 다시")
except ClientError as e:
    report("warn", "3 이미지", code_of(e))

# 4. S3 모델 파일
s3 = boto3.client("s3", config=CFG, **KW)
if not bucket:
    report("fail", "4 S3 모델 파일", "함수 환경변수에 MODEL_BUCKET 이 없음", f"{REDEPLOY} 다시")
else:
    missing = []
    for f in ("model.joblib", "model_info.json"):
        try:
            s3.head_object(Bucket=bucket, Key=f"{prefix}{f}")
        except ClientError as e:
            missing.append(f"{f}({code_of(e) or e.response['ResponseMetadata']['HTTPStatusCode']})")
    if missing:
        report("fail", "4 S3 모델 파일", f"s3://{bucket}/{prefix} 에 없음: {', '.join(missing)}",
               "버킷 이름이 맞는지, 업로드 권한이 있는지 확인 후 " + REDEPLOY)
    else:
        report("ok", "4 S3 모델 파일", f"s3://{bucket}/{prefix}")

# 5. 실행 역할이 S3 를 읽을 수 있는지 (실제 AWS 만)
if TARGET == "aws" and bucket:
    try:
        iam = boto3.client("iam", config=CFG, **KW)
        sim = iam.simulate_principal_policy(
            PolicySourceArn=conf["Role"], ActionNames=["s3:GetObject"],
            ResourceArns=[f"arn:aws:s3:::{bucket}/{prefix}model.joblib"])
        decision = sim["EvaluationResults"][0]["EvalDecision"]
        report("ok" if decision == "allowed" else "fail", "5 역할 권한(S3 읽기)", f"{conf['Role'].split('/')[-1]}: {decision}",
               "강사에게: 공용 역할에 s3:GetObject (버킷/models/*) 권한 추가")
    except ClientError as e:
        report("skip", "5 역할 권한(S3 읽기)", f"직접 확인할 권한 없음({code_of(e)}) → 6번의 '모델 출처'로 판단")
else:
    report("skip", "5 역할 권한(S3 읽기)", "Floci 는 권한 검사를 하지 않음")

# 6. 직접 호출 (Invoke)
try:
    r = lam.invoke(FunctionName=NAME, Payload=json.dumps(SAMPLE).encode(), LogType="Tail")
    payload = json.loads(r["Payload"].read() or b"{}")
    if r.get("FunctionError"):
        import base64
        log = base64.b64decode(r.get("LogResult", "")).decode(errors="ignore").strip().splitlines()[-6:]
        report("fail", "6 직접 호출", f"함수 안에서 오류: {payload.get('errorMessage', '')[:150]}",
               f"아래 로그를 보고 app.py 를 고친 뒤 {REBUILD} 로 다시 배포\n       " + "\n       ".join(log))
    else:
        body = json.loads(payload.get("body", "{}")) if "body" in payload else payload
        model = body.get("model", {})
        pred = (body.get("predictions") or [None])[0]
        if pred is None:
            report("fail", "6 직접 호출", f"예측값이 없음: {str(body)[:150]}", f"{REDEPLOY} 다시")
        else:
            report("ok", "6 직접 호출", f"예측 {pred} kW · 오차(MAE) {model.get('test_mae_kw')} · 학습 {model.get('trained_at')}")
        src = model.get("source", "")
        if src.startswith("s3://"):
            report("ok", "6-1 모델 출처", src)
        elif pred is not None:
            report("warn", "6-1 모델 출처", f"image (S3에서 못 받음: {model.get('s3_error', '')[:120]})",
                   "4·5번 확인. 예측은 되지만 update_model.sh 로 바꾼 모델이 반영되지 않음")
except ClientError as e:
    c = code_of(e)
    hint = ("동시 실행 한도 초과. 잠시 뒤 다시, 계속이면 강사에게(Lambda 동시 실행 한도 증설)"
            if c == "TooManyRequestsException" else f"{REDEPLOY} 다시")
    report("fail", "6 직접 호출", f"{c}: {str(e)[:150]}", hint)

# 7~9. 함수 URL (Vercel 이 부르는 주소)
url = ""
try:
    uc = lam.get_function_url_config(FunctionName=NAME)
    url = uc["FunctionUrl"]
    report("ok" if uc.get("AuthType") == "NONE" else "fail", "7 함수 URL 설정", f"{url} · 인증 {uc.get('AuthType')}",
           "인증 방식이 NONE 이어야 Vercel 에서 부를 수 있음. " + REDEPLOY)
except ClientError as e:
    report("fail", "7 함수 URL 설정", code_of(e), f"{REDEPLOY} 다시")


def post(body: dict):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return res.status, res.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="ignore")


if url:
    try:
        status, text = post(SAMPLE)
        if status == 200 and "predictions" in text:
            report("ok", "8 함수 URL 호출 (인터넷에서처럼)", f"HTTP {status}")
        elif status == 403:
            report("fail", "8 함수 URL 호출 (인터넷에서처럼)", "HTTP 403 Forbidden",
                   f"공개 호출 권한(add-permission)이 빠짐. {REDEPLOY} 다시. 그때 '⚠️ AWS CLI 가 오래돼' 가 보이면 "
                   "AWS CLI 를 최신으로 바꾼 뒤 다시. 계속이면 강사에게")
        elif status == 429:
            report("fail", "8 함수 URL 호출 (인터넷에서처럼)", "HTTP 429 너무 많은 요청",
                   "동시 실행 한도 초과. 잠시 뒤 다시, 계속이면 강사에게")
        else:
            report("fail", "8 함수 URL 호출 (인터넷에서처럼)", f"HTTP {status}: {text[:150]}", f"{REDEPLOY} 다시")
        status, text = post({"hour": 14})
        report("ok" if status == 400 else "warn", "9 잘못된 입력 거르기", f"HTTP {status} (400 이 정상)",
               "app.py 의 입력 검사 확인")
    except Exception as e:  # noqa: BLE001
        report("fail", "8 함수 URL 호출 (인터넷에서처럼)", str(e)[:150], "인터넷 연결 확인 후 다시")
else:
    report("skip", "8 함수 URL 호출 (인터넷에서처럼)", "함수 URL 이 없어 건너뜀", "7 부터")
    report("skip", "9 잘못된 입력 거르기", "함수 URL 이 없어 건너뜀", "7 부터")

# 10. 계정 한도 (여러 학생이 같이 씀)
if TARGET == "aws":
    try:
        limit = lam.get_account_settings()["AccountLimit"]
        conc = limit.get("ConcurrentExecutions", 0)
        report("ok" if conc >= 100 else "warn", "10 동시 실행 한도", f"계정 전체 {conc}개 (같이 쓰는 학생 모두 합계)",
               "강사에게: 수업 중 429 오류가 나면 Service Quotas 에서 Lambda 동시 실행 한도 증설 필요")
    except ClientError as e:
        report("skip", "10 동시 실행 한도", f"확인할 권한 없음({code_of(e)})")

finish()
if url:
    print(f"\nPREDICT_URL={url}")
    print("   ↑ service/.env.local 과 Vercel 환경변수에 넣으세요")
