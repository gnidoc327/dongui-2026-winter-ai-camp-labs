#!/usr/bin/env bash
# 실습 준비를 한 번에 합니다 (macOS 터미널 / Windows는 Ubuntu(WSL2) 창).
#
#   cd ~/dongui-2026-winter-ai-camp-labs/labs
#   bash setup.sh
#
# 하는 일: 컴퓨터 확인 → Python·pip 확인 → uv 준비 → 실습 패키지 설치(Python 3.12)
#          → 실습 데이터 → Ollama 모델 → 전체 점검 → JupyterLab 실행
# 여러 번 실행해도 됩니다. 이미 된 단계는 건너뜁니다.
# 문제가 생기면 화면 메시지와 같은 폴더의 setup.log 파일을 강사에게 보여 주세요.
#
# 옵션(환경 변수)
#   NO_LAUNCH=1    마지막에 JupyterLab을 띄우지 않음
#   SKIP_MODELS=1  Ollama 모델 내려받기를 건너뜀 (인터넷이 느릴 때)

# sh·zsh로 실행해도 bash로 다시 실행한다
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi

set -u
set -o pipefail
cd "$(dirname "$0")" || exit 1

LOG="$(pwd)/setup.log"
PY_VERSION="$(cat .python-version 2>/dev/null || echo 3.12)"
MIN_UV="0.5.0"
WARNS=0

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  R=$'\033[31m'; G=$'\033[32m'; Y=$'\033[33m'; B=$'\033[1m'; N=$'\033[0m'
else
  R=""; G=""; Y=""; B=""; N=""
fi

say()  { echo "$*"; echo "$*" >> "${LOG}"; }
ok()   { say "   ${G}✅${N} $*"; }
warn() { say "   ${Y}⚠️  $*${N}"; WARNS=$((WARNS + 1)); }
info() { say "      $*"; }
# 명령의 출력을 화면에 보여 주면서 setup.log에도 남긴다
logged() { "$@" 2>&1 | tee -a "${LOG}"; }

STEP="시작"
die() {
  say ""
  say "${R}${B}❌ [${STEP}] $1${N}"
  shift
  for line in "$@"; do say "   ${line}"; done
  say ""
  say "   위 메시지와 이 폴더의 setup.log 파일을 강사에게 보여 주세요."
  echo "=== 실패: ${STEP}" >> "${LOG}"
  exit 1
}
step() { STEP="$1"; say ""; say "${B}[$1]${N} $2"; }

# 버전 비교: ver_ge 0.9.3 0.5.0 → 참
ver_ge() {
  [ "$(printf '%s\n%s\n' "$2" "$1" | sort -t. -k1,1n -k2,2n -k3,3n | head -1)" = "$2" ]
}

{
  echo "=== $(date '+%Y-%m-%d %H:%M:%S') setup.sh 시작"
  echo "폴더: $(pwd)"
  echo "uname: $(uname -a)"
  echo "shell: ${SHELL:-?} / bash ${BASH_VERSION}"
} > "${LOG}"

# ---------------------------------------------------------------------------
step "1/7" "컴퓨터 확인"

case "$(uname -s)" in
  Darwin)
    OS=mac
    MAC_VER=$(sw_vers -productVersion 2>/dev/null || echo 0)
    # 실습 패키지(torch)와 Ollama 앱은 Apple 칩 + macOS 14 이상용만 나온다. 그대로 가면 4/7에서 엉뚱한 "인터넷" 오류로 멈춤
    if [ "$(uname -m)" = "x86_64" ] && [ "$(sysctl -n sysctl.proc_translated 2>/dev/null || echo 0)" != "1" ]; then
      die "Intel 칩 맥입니다 (macOS ${MAC_VER}). 실습 패키지(torch)가 Intel 맥용으로 나오지 않아 설치할 수 없습니다." \
          "강사에게 알려 주세요 (다른 실습 방법을 안내합니다)."
    elif [ "${MAC_VER%%.*}" -lt 14 ] 2>/dev/null; then
      die "macOS ${MAC_VER} 입니다. 실습 패키지와 Ollama는 macOS 14(Sonoma) 이상이 필요합니다." \
          "시스템 설정 → 일반 → 소프트웨어 업데이트로 올린 뒤 bash setup.sh 를 다시 실행하세요. 안 되면 강사에게."
    fi
    ok "macOS ${MAC_VER} ($(uname -m))"
    ;;
  Linux)
    if grep -qi microsoft /proc/version 2>/dev/null; then
      if uname -r | grep -qi -E "wsl2|microsoft-standard"; then
        OS=wsl
        ok "Windows WSL2 ($(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-Linux}"))"
      else
        die "WSL 1에서 실행 중입니다. 이 과정은 WSL 2가 필요합니다." \
            "Windows PowerShell(관리자)에서:  wsl --set-version Ubuntu 2" \
            "끝나면 Ubuntu 창을 다시 열고 bash setup.sh"
      fi
    else
      OS=linux
      ok "Linux ($(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-?}"))"
    fi
    ;;
  MINGW*|MSYS*|CYGWIN*)
    die "Git Bash(또는 MSYS)에서 실행했습니다." \
        "Windows는 시작 메뉴에서 'Ubuntu'를 열고 그 창에서 실행합니다 (가이드 1단계 WSL2)."
    ;;
  *)
    die "지원하지 않는 운영체제입니다: $(uname -s)"
    ;;
esac

if [ "${OS}" = wsl ]; then
  case "$(pwd)" in
    /mnt/*)
      die "Windows 드라이브(/mnt/c/...) 안에서 실행했습니다." \
          "여기서는 설치가 매우 느리고 권한 오류가 납니다. WSL 홈에 다시 받아 주세요:" \
          "  cd ~ && git clone https://github.com/gnidoc327/dongui-2026-winter-ai-camp-labs.git" \
          "  cd ~/dongui-2026-winter-ai-camp-labs/labs && bash setup.sh"
      ;;
  esac
  UBU="$(. /etc/os-release 2>/dev/null; echo "${VERSION_ID:-0}")"
  if ! ver_ge "${UBU}.0" "22.04.0"; then
    warn "Ubuntu ${UBU} 입니다. Kiro CLI는 22.04 이상이 필요합니다 (PowerShell: wsl --install -d Ubuntu-24.04)"
  fi
fi

# 메모리 (WSL은 Windows 메모리의 절반 정도만 보입니다)
if [ "${OS}" = mac ]; then
  MEM_GB=$(( $(sysctl -n hw.memsize) / 1024 / 1024 / 1024 ))
else
  MEM_GB=$(( $(awk '/MemTotal/ {print $2}' /proc/meminfo) / 1024 / 1024 ))
fi
if [ "${OS}" = wsl ] && [ "${MEM_GB}" -lt 5 ]; then
  warn "WSL이 쓰는 메모리 ${MEM_GB}GB. 로컬 LLM이 느리면 가이드의 'WSL 메모리 늘리기'를 하세요"
elif [ "${OS}" = mac ] && [ "${MEM_GB}" -lt 8 ]; then
  warn "메모리 ${MEM_GB}GB. 로컬 LLM은 작은 모델(gemma3:1b)을 씁니다"
else
  ok "메모리 ${MEM_GB}GB"
fi

# 저장 공간
FREE_GB=$(( $(df -Pk . | awk 'NR==2 {print $4}') / 1024 / 1024 ))
if [ "${FREE_GB}" -lt 5 ]; then
  die "저장 공간이 ${FREE_GB}GB 남았습니다. 최소 5GB(권장 20GB)를 비운 뒤 다시 실행하세요."
elif [ "${FREE_GB}" -lt 20 ]; then
  warn "저장 공간 ${FREE_GB}GB. 패키지(약 2GB)와 모델(약 5GB)에 20GB 이상을 권장합니다"
else
  ok "저장 공간 ${FREE_GB}GB 남음"
fi

# 꼭 필요한 명령
for c in curl git tar; do
  if ! command -v "${c}" >/dev/null 2>&1; then
    if [ "${OS}" = mac ]; then
      die "'${c}' 명령이 없습니다." "터미널에서 xcode-select --install 을 실행해 설치하고 다시 실행하세요."
    else
      die "'${c}' 명령이 없습니다." "sudo apt update && sudo apt install -y curl git tar  후 다시 실행하세요."
    fi
  fi
done
ok "curl, git 있음 ($(git --version | awk '{print $3}'))"

# ---------------------------------------------------------------------------
step "2/7" "Python·pip 확인 (컴퓨터에 원래 있는 것)"
# 실습은 uv가 받아 주는 Python ${PY_VERSION}만 씁니다. 여기서는 원래 있던 것을 확인만 하고 바꾸지 않습니다.

SYS_PY="$(command -v python3 2>/dev/null || true)"
if [ -n "${SYS_PY}" ]; then
  SYS_VER="$("${SYS_PY}" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 2>/dev/null || echo "?")"
  if "${SYS_PY}" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    ok "python3 ${SYS_VER} (${SYS_PY})"
  else
    info "python3 ${SYS_VER} (${SYS_PY}) — 실습에 쓰기엔 오래된 버전입니다. 그대로 두고, 실습에는 따로 받은 Python ${PY_VERSION}만 씁니다"
  fi
  if "${SYS_PY}" -m pip --version >/dev/null 2>&1; then
    info "pip: $("${SYS_PY}" -m pip --version 2>/dev/null | awk '{print $1, $2}') (컴퓨터 전체용. 실습에선 쓰지 않습니다)"
  else
    info "pip: 컴퓨터 전체용 pip는 없습니다 (괜찮습니다. 실습용 pip는 .venv 안에 따로 설치합니다)"
  fi
else
  info "python3 없음 — 괜찮습니다. 실습용 Python ${PY_VERSION}은 uv가 따로 받습니다"
fi

# 다른 가상환경·conda가 켜져 있으면 uv가 헷갈릴 수 있어 이 스크립트 안에서만 끈다
if [ -n "${VIRTUAL_ENV:-}" ]; then
  info "켜져 있던 가상환경(${VIRTUAL_ENV})은 이 설치 동안만 무시합니다"
  unset VIRTUAL_ENV
fi
if [ -n "${CONDA_PREFIX:-}" ]; then
  warn "conda 환경(${CONDA_DEFAULT_ENV:-base})이 켜져 있습니다. 실습 중에는 'conda deactivate' 후 쓰는 게 안전합니다"
  unset CONDA_PREFIX
fi
unset PYTHONPATH PYTHONHOME 2>/dev/null || true

# ---------------------------------------------------------------------------
step "3/7" "uv 준비 (Python·패키지 설치 도구)"

UV=""
for c in "$(command -v uv 2>/dev/null || true)" "${HOME}/.local/bin/uv" "${HOME}/.cargo/bin/uv" /opt/homebrew/bin/uv /usr/local/bin/uv; do
  if [ -n "${c}" ] && [ -x "${c}" ]; then UV="${c}"; break; fi
done
if [ -z "${UV}" ]; then
  info "uv가 없어서 설치합니다 (관리자 암호 필요 없음, ~/.local/bin 에 설치)"
  if ! curl -LsSf https://astral.sh/uv/install.sh 2>>"${LOG}" | sh >>"${LOG}" 2>&1; then
    die "uv 설치에 실패했습니다." "인터넷 연결(github.com, astral.sh 접속)을 확인하고 다시 실행하세요."
  fi
  UV="${HOME}/.local/bin/uv"
  [ -x "${UV}" ] || die "uv를 설치했는데 찾을 수 없습니다 (${UV})."
  NEW_UV=1
fi
UV_VER="$("${UV}" --version 2>/dev/null | awk '{print $2}')"
if [ -z "${UV_VER}" ]; then
  die "uv가 설치되어 있지만 실행되지 않습니다 (${UV})." \
      "rm -f ${UV} 로 지우고 bash setup.sh 를 다시 실행하면 새로 설치합니다."
fi
if ! ver_ge "${UV_VER}" "${MIN_UV}"; then
  info "uv ${UV_VER} 은 오래되어 업데이트합니다"
  "${UV}" self update >>"${LOG}" 2>&1 || brew upgrade uv >>"${LOG}" 2>&1 || true
  UV_VER="$("${UV}" --version 2>/dev/null | awk '{print $2}')"
  ver_ge "${UV_VER}" "${MIN_UV}" || die "uv ${UV_VER} 은 너무 오래되었습니다 (${MIN_UV} 이상 필요)." \
    "curl -LsSf https://astral.sh/uv/install.sh | sh  로 다시 설치하고 터미널을 새로 연 뒤 다시 실행하세요."
fi
ok "uv ${UV_VER} (${UV})"
export PATH="$(dirname "${UV}"):${PATH}"   # 방금 설치했어도 아래 단계에서 uv를 찾게

# ---------------------------------------------------------------------------
step "4/7" "실습 패키지 설치 (Python ${PY_VERSION}, 처음 한 번 3~10분)"

# 폴더를 옮겼거나 예전에 만든 .venv가 깨져 있으면 새로 만든다
if [ -d .venv ] && ! .venv/bin/python -c 'import sys' >/dev/null 2>&1; then
  info "기존 .venv가 깨져 있어 새로 만듭니다"
  rm -rf .venv
fi
# --inexact: 학생이 직접 더 설치한 패키지(uv pip install ...)는 지우지 않는다
if ! logged "${UV}" sync --inexact; then
  die "패키지 설치(uv sync)에 실패했습니다." \
      "인터넷 연결을 확인하고 bash setup.sh 를 다시 실행하세요 (받은 것은 이어서 받습니다)." \
      "계속 같은 곳에서 멈추면: rm -rf .venv 후 다시 실행"
fi

VENV_PY=".venv/bin/python"
[ -x "${VENV_PY}" ] || die "설치는 끝났는데 .venv/bin/python이 없습니다."
VENV_VER="$("${VENV_PY}" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')"
case "${VENV_VER}" in
  "${PY_VERSION}".*) ok "실습용 Python ${VENV_VER} (labs/.venv)" ;;
  *) die "실습용 Python이 ${VENV_VER} 입니다 (${PY_VERSION} 이어야 함)." "rm -rf .venv 후 다시 실행하세요." ;;
esac
if "${VENV_PY}" -m pip --version >/dev/null 2>&1; then
  ok "실습용 pip $("${VENV_PY}" -m pip --version | awk '{print $2}')"
else
  die "실습용 pip가 없습니다." "rm -rf .venv 후 다시 실행하세요."
fi

# 핵심 패키지를 실제로 불러와 본다
if ! "${VENV_PY}" - >>"${LOG}" 2>&1 <<'PYEOF'
import importlib, sys
mods = ["numpy", "pandas", "pyarrow", "matplotlib", "sklearn", "torch", "gradio",
        "openai", "PIL", "jupyterlab", "ipykernel", "koreanize_matplotlib", "psycopg", "boto3"]
bad = []
for m in mods:
    try:
        importlib.import_module(m)
    except Exception as e:  # noqa: BLE001
        bad.append(f"{m}: {e}")
print("\n".join(bad) or "모든 패키지 OK")
sys.exit(1 if bad else 0)
PYEOF
then
  tail -5 "${LOG}"
  die "일부 패키지를 불러오지 못했습니다 (위 목록)." "rm -rf .venv 후 bash setup.sh 를 다시 실행하세요."
fi
ok "핵심 패키지 14개 불러오기 확인 (numpy, pandas, torch, gradio, jupyterlab ...)"

# ---------------------------------------------------------------------------
step "5/7" "실습 데이터"

if [ -f data/power/power_1h.parquet ] && [ -f data/power/anomalies.csv ]; then
  ok "수업용 전력 데이터 있음 (data/power/)"
else
  info "수업용 전력 데이터를 만듭니다 (약 20초, 누가 만들어도 같은 데이터)"
  logged "${VENV_PY}" tools/generate_power.py || die "데이터 생성에 실패했습니다."
  ok "data/power/ 생성 완료"
fi
if [ ! -f .env ]; then
  cp .env.example .env
  ok ".env 파일을 만들었습니다. Gemini·Upstage API 키는 가이드 4-2를 보고 채웁니다"
else
  ok ".env 있음"
fi

# ---------------------------------------------------------------------------
step "6/7" "Ollama(로컬 LLM) 모델"

ollama_up() { curl -fsS -m 3 http://localhost:11434/api/version >/dev/null 2>&1; }

if ! command -v ollama >/dev/null 2>&1 && [ "${OS}" = mac ] && [ -d /Applications/Ollama.app ]; then
  info "Ollama 앱을 켭니다 (설치 후 한 번도 실행하지 않은 것 같습니다)"
  open -a Ollama; sleep 8
fi

if ! command -v ollama >/dev/null 2>&1 && ! ollama_up; then
  if [ "${OS}" = mac ]; then
    warn "Ollama가 없습니다. https://ollama.com/download 에서 설치·실행한 뒤 bash setup.sh 를 다시 실행하세요"
  else
    warn "Ollama가 없습니다. 아래 명령으로 설치한 뒤 bash setup.sh 를 다시 실행하세요 (Ubuntu 비밀번호 필요)"
    info "sudo apt install -y zstd && curl -fsSL https://ollama.com/install.sh | sh"
  fi
else
  if ! ollama_up; then
    info "Ollama가 꺼져 있어 켭니다"
    if [ "${OS}" = mac ]; then
      open -a Ollama 2>/dev/null || (nohup ollama serve >/dev/null 2>&1 &)
    else
      nohup ollama serve > "${HOME}/.ollama-serve.log" 2>&1 &
    fi
    for _ in $(seq 1 20); do ollama_up && break; sleep 1; done
  fi
  if ! ollama_up; then
    warn "Ollama를 켜지 못했습니다. 다른 창에서 'ollama serve'(macOS는 Ollama 앱 실행) 후 다시 실행하세요"
  else
    ok "Ollama 켜짐 ($(ollama --version 2>/dev/null | awk '{print $NF}'))"
    if [ "${OS}" = mac ] && [ "${MEM_GB}" -lt 8 ]; then CHAT_MODEL="gemma3:1b"
    elif [ "${OS}" != mac ] && [ "${MEM_GB}" -lt 4 ]; then CHAT_MODEL="gemma3:1b"
    else CHAT_MODEL="gemma3:4b"; fi
    if [ -n "${SKIP_MODELS:-}" ]; then
      warn "SKIP_MODELS=1 이라 모델 내려받기를 건너뜁니다 (필요: ${CHAT_MODEL}, bge-m3)"
    else
      for m in "${CHAT_MODEL}" bge-m3; do
        if ollama list 2>/dev/null | awk '{print $1}' | grep -qx -e "${m}" -e "${m}:latest"; then
          ok "${m} 있음"
        else
          info "${m} 내려받는 중 (gemma3:4b 3.3GB, bge-m3 1.2GB. 끊겨도 다시 실행하면 이어 받습니다)"
          if ollama pull "${m}"; then ok "${m} 받음"; echo "ollama pull ${m} 완료" >> "${LOG}"
          else warn "${m} 내려받기 실패. 인터넷 확인 후 다시 실행하세요"; fi
        fi
      done
      if [ "${CHAT_MODEL}" = "gemma3:4b" ] && [ -f .env ] && grep -q '^OLLAMA_MODEL=gemma3:1b # setup.sh' .env \
         && ollama list 2>/dev/null | awk '{print $1}' | grep -qx 'gemma3:4b'; then
        sed -i.bak 's/^OLLAMA_MODEL=.*/OLLAMA_MODEL=/' .env && rm -f .env.bak
        info "메모리가 넉넉해져 .env 의 OLLAMA_MODEL 을 기본(gemma3:4b)으로 되돌렸습니다"
      fi
      if [ "${CHAT_MODEL}" = "gemma3:1b" ] && [ -f .env ]; then
        if grep -q '^OLLAMA_MODEL=' .env; then sed -i.bak 's/^OLLAMA_MODEL=.*/OLLAMA_MODEL=gemma3:1b # setup.sh/' .env && rm -f .env.bak
        else echo "OLLAMA_MODEL=gemma3:1b # setup.sh" >> .env; fi
        info "메모리가 작아 gemma3:1b를 받고 .env 에 OLLAMA_MODEL=gemma3:1b 로 적었습니다 (로컬 LLM은 이 모델을 씁니다. 이미지는 Gemini로)"
      fi
    fi
  fi
fi

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  ok "Docker 켜짐 (3·4일차에 씁니다)"
else
  warn "Docker가 없거나 꺼져 있습니다. 3일차 전까지 Docker Desktop을 설치·실행하세요 (가이드 5단계)"
fi

# ---------------------------------------------------------------------------
step "7/7" "전체 점검 (uv run check.py --quick)"
"${UV}" run check.py --quick 2>&1 | tee -a "${LOG}"
CHECK_RC=${PIPESTATUS[0]}

say ""
echo "=== 성공 (주의 ${WARNS}개, check.py 종료 코드 ${CHECK_RC})" >> "${LOG}"
say "${G}${B}✅ 실습 Python 환경 준비 끝${N} (주의 ${WARNS}개)"
if [ "${CHECK_RC}" -ne 0 ]; then
  say "   위 점검의 [실패] 항목(Kiro, API 키, Docker 등)은 가이드 3~5단계를 하면 해결됩니다. 1일차 첫 시간에는 정상입니다."
fi
[ -n "${NEW_UV:-}" ] && say "   uv를 방금 설치했습니다. ${B}터미널을 닫았다 다시 열어야${N} 'uv' 명령이 보입니다."
say ""
say "   다음에 노트북을 열 때:  cd $(pwd) && uv run jupyter lab"
say "   (Kiro IDE로 열려면 가이드의 '실습 노트북 여는 법 → 방법 2')"

if [ -n "${NO_LAUNCH:-}" ] || [ ! -t 0 ]; then exit 0; fi

STEP="JupyterLab 실행"
say ""
say "JupyterLab을 띄웁니다. 끝낼 때는 이 창에서 Ctrl+C 를 두 번 누릅니다."
if [ "${OS}" = wsl ]; then
  say "   브라우저가 안 열리면 아래에 나오는 http://localhost:8888/lab?token=... 주소를 Windows 브라우저에 붙여 넣으세요."
  exec "${UV}" run jupyter lab --no-browser
elif [ "${OS}" = mac ]; then
  # caffeinate: 실습 중 맥이 잠들지 않게 한다
  exec caffeinate -i "${UV}" run jupyter lab
else
  exec "${UV}" run jupyter lab
fi
