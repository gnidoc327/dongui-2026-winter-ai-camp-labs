# 개발환경 세팅 가이드 (Windows 10·11 / macOS)

1일차(12/28)에 함께 진행합니다. 집에서 미리 해 와도 좋습니다.
막히면 손을 들고, 마지막에 `uv run check.py` 결과의 **요약 줄**을 현황판에 붙여 넣어 주세요.

| 단계 | 내용 | 걸리는 시간(대략) |
|---|---|---|
| 1단계 | 기본 환경: Windows는 WSL2(리눅스) 설치, 이어서 공통으로 터미널 설정(zsh·Oh My Zsh·Homebrew·플러그인) | Windows 60~90분 (재부팅 포함), macOS 30~40분 |
| 2단계 | Python(uv)과 실습 저장소 | 15~20분 |
| 3단계 | Kiro IDE·CLI 설치와 로그인, MCP 연결(AWS 지식·브라우저) | 30~40분 |
| 4단계 | LLM: Ollama(로컬)와 모델 받기, Upstage·Gemini API 키 발급 | 25~40분 (인터넷 속도에 따라) |
| 5단계 | AWS CLI, Docker, 실습 데이터 | 20~30분 |

> **Windows 사용자**: 2단계부터는 **모든 명령을 Ubuntu(WSL) 창에서** 실행합니다. PowerShell·명령 프롬프트가 아닙니다.
> 명령 앞의 `$`는 입력하지 않습니다. 회색 상자 안의 명령을 그대로 복사해 붙여 넣으세요.

## 시작 전 확인

- 충전기를 꼭 챙기세요. 저장 공간은 **20GB 이상** 비워 두세요.
- **macOS는 Apple 칩(M1 이후) + macOS 14(Sonoma) 이상**이어야 합니다. 실습 패키지(torch)와 Ollama가 그 이상만 지원합니다. Intel 칩 맥이거나 macOS를 올릴 수 없으면 **수업 전에 강사에게 알려 주세요**.
- 내 노트북 메모리 확인
  - Windows: `설정 → 시스템 → 정보 → 설치된 RAM`
  - macOS:  ` → 이 Mac에 관하여 → 메모리`
- Kiro 등록 메일(`no-reply@login.awsapps.com`)이 왔으면 [Kiro 가이드](kiro-setup-guide.md) 1단계(비밀번호 설정)를 먼저 해 두세요. 링크는 1시간 뒤 만료됩니다.

---

## 1단계. 기본 환경

### WSL2가 뭔가요? (Windows 사용자)

**WSL2**(Windows Subsystem for Linux 2)는 Windows 안에서 **진짜 리눅스(Ubuntu)를 함께 돌리는 Windows 기본 기능**입니다. 마이크로소프트가 만들었고 무료입니다.

왜 쓰나요?
- AI·데이터 도구(Python 패키지, Docker, Ollama, Kiro CLI, AWS)는 대부분 **리눅스와 macOS에서 먼저, 가장 잘** 돌아갑니다. Windows에서 바로 설치하면 경로(`C:\` vs `/`), 줄바꿈, 권한 차이로 자주 막힙니다.
- 실제 서비스 서버도 대부분 리눅스입니다. 4일차에 배포하는 AWS Lambda도 리눅스에서 돕니다.
- 그래서 Windows 사용자는 WSL2의 Ubuntu에서, macOS 사용자는 터미널에서 **같은 명령**으로 실습합니다. 가이드의 명령이 하나로 통일됩니다.

어떻게 생겼나요?

```
┌──────────────── Windows ────────────────┐
│  Kiro IDE, 브라우저, 탐색기 (평소처럼)    │
│                                         │
│  ┌──────── WSL2: Ubuntu ────────┐        │
│  │ 터미널 창 하나 = 리눅스 컴퓨터  │        │
│  │ uv · Python · Ollama · 실습 코드 │      │
│  │ 내 폴더: /home/내이름 (~)      │        │
│  └───────────────────────────────┘      │
└─────────────────────────────────────────┘
```

- 가상 머신처럼 리눅스가 따로 돌지만 **켜는 데 몇 초**면 되고, 메모리를 필요한 만큼만 씁니다.
- 시작 메뉴의 **Ubuntu**를 누르면 리눅스 터미널이 열립니다. 이 창이 macOS의 "터미널"과 같은 역할입니다.
- **Windows 브라우저에서 `localhost` 주소로 WSL 안의 프로그램(JupyterLab, Gradio)을 열 수 있습니다.**
- 파일은 서로 볼 수 있습니다. Windows 탐색기 주소창에 `\\wsl$`를 치면 Ubuntu 폴더가 보이고, Ubuntu에서는 `/mnt/c/`가 Windows의 C 드라이브입니다. 단, **실습 폴더는 Ubuntu 쪽(`~`)에 둡니다.** `/mnt/c/` 안에서 실습하면 매우 느립니다.
- "WSL1"은 예전 방식입니다. Docker 등이 안 되니 반드시 **2**인지 확인합니다(아래 6번).

### Windows 10·11 — WSL2 설치

1. **Windows 버전 확인**: `Win + R` → `winver` 입력
   - Windows 11: 그대로 진행
   - Windows 10: **버전 2004 이상(빌드 19041 이상)** 이어야 합니다. 낮으면 Windows 업데이트부터 하세요. 최신(22H2)을 권장합니다.
2. **Windows 업데이트**를 최신으로 해 둡니다(설정 → Windows 업데이트).
3. 시작 메뉴에서 **PowerShell**을 찾아 **마우스 오른쪽 → 관리자 권한으로 실행**:

```powershell
wsl --install
```

4. 끝나면 **재부팅**합니다.
5. 재부팅 후 Ubuntu 창이 열리면 **사용자 이름**(영문 소문자)과 **비밀번호**를 정합니다. 비밀번호는 입력해도 화면에 안 보이는 게 정상입니다. 잊지 마세요(설치 때 계속 씁니다).
6. 확인 — PowerShell에서:

```powershell
wsl -l -v
```

`Ubuntu`의 `VERSION`이 **2**면 성공입니다.

7. 이어서 [터미널 설정 가이드](terminal-guide.md)를 처음부터 따라 합니다(기본 도구, zsh, Oh My Zsh, Homebrew, 테마, 플러그인). **2단계(uv)보다 먼저** 해야 경로 설정이 꼬이지 않습니다.

**Windows에서 자주 생기는 문제**

| 증상 | 해결 |
|---|---|
| `0x80370102` 오류, "가상 머신 플랫폼을 사용하도록 설정" 안내 | BIOS에서 **가상화(Intel VT-x / AMD SVM)** 를 켜야 합니다. 노트북 제조사마다 방법이 달라 강사와 함께 합니다 |
| `wsl -l -v`의 VERSION이 1 | PowerShell(관리자)에서 `wsl --set-version Ubuntu 2` |
| 예전에 설치한 Ubuntu가 20.04 | Kiro CLI가 동작하지 않습니다. `wsl --install -d Ubuntu-24.04`로 새로 설치한 뒤 `wsl --set-default Ubuntu-24.04`. 이후 이 가이드의 `Ubuntu`는 `Ubuntu-24.04`로 바꿔 읽습니다(시작 메뉴, Docker WSL Integration, `\\wsl.localhost\Ubuntu-24.04\...`). 이름은 `wsl -l -v`로 확인 |
| `wsl --install`이 도움말만 출력 | WSL이 이미 일부 설치된 상태. `wsl --install -d Ubuntu-24.04` |
| 메모리 8GB 노트북에서 느림 | 아래 "WSL 메모리 늘리기" 참고 |

**WSL 메모리 늘리기 (8GB 노트북만, 필요할 때)**

WSL은 기본으로 노트북 메모리의 절반만 씁니다. 로컬 LLM이 너무 느리면 Windows 탐색기 주소창에 `%UserProfile%`을 입력해 열린 폴더에 `.wslconfig` 파일을 만들고 아래 내용을 넣은 뒤, PowerShell에서 `wsl --shutdown` 후 Ubuntu를 다시 엽니다.

```ini
[wsl2]
memory=6GB
```

### macOS — 터미널 준비

1. `Command + Space` → **터미널** 실행
2. [터미널 설정 가이드](terminal-guide.md)를 처음부터 따라 합니다(git, zsh 확인, Oh My Zsh, Homebrew, 테마, 플러그인). **2단계(uv)보다 먼저** 해야 경로 설정이 꼬이지 않습니다.

---

## 2단계. Python(uv)과 실습 저장소

### 빠른 길: setup.sh 한 번 (권장)

git 이름·이메일만 등록하고(아래 3번), 실습 저장소를 받아 `setup.sh`를 실행하면 2단계와 4단계(Ollama 모델), 실습 데이터까지 한 번에 준비됩니다. Windows는 Ubuntu 창, macOS는 터미널에서:

```bash
cd ~
git clone https://github.com/gnidoc327/dongui-2026-winter-ai-camp-labs.git
cd dongui-2026-winter-ai-camp-labs/labs
bash setup.sh
```

![setup.sh를 실행한 화면. [1/7]부터 차례로 ✅가 붙으며 진행됩니다](img/setup-01-start.jpg)

끝나면 JupyterLab이 브라우저에 뜨고(Windows는 화면에 나온 `http://localhost:8888/...` 주소를 브라우저에 붙여 넣기), 이 터미널은 JupyterLab이 차지합니다. 다음 명령은 **터미널 창(탭)을 하나 더 열어서** 입력하세요. JupyterLab을 끄려면 이 창에서 `Ctrl + C`를 두 번 누릅니다.

`setup.sh`가 하는 일 (여러 번 실행해도 됩니다. 이미 된 단계는 건너뜁니다):

| 단계 | 내용 |
|---|---|
| 1/7 컴퓨터 확인 | macOS / WSL2 구분, WSL1·Git Bash·`/mnt/c` 안에서 실행하면 멈추고 안내, 메모리·저장 공간, curl·git |
| 2/7 Python·pip 확인 | 컴퓨터에 원래 있던 `python3`·`pip` 버전을 **확인만** 하고 건드리지 않음. 켜져 있는 conda·가상환경은 설치 동안만 무시 |
| 3/7 uv | 없으면 설치(관리자 암호 필요 없음), 오래됐으면 업데이트 |
| 4/7 실습 패키지 | Python 3.12와 패키지를 `labs/.venv`에만 설치. Python 버전·pip·핵심 패키지를 실제로 불러와 확인. 깨진 `.venv`는 새로 만듦 |
| 5/7 실습 데이터 | 수업용 전력 데이터 생성, `.env` 파일 만들기 |
| 6/7 Ollama | 꺼져 있으면 켜고, `gemma3:4b`·`bge-m3` 내려받기(약 4.5GB). Docker 확인 |
| 7/7 점검 | `uv run check.py --quick` 결과 출력 → JupyterLab 실행 |

- 처음엔 5~30분 걸립니다(대부분 모델 내려받기). 인터넷이 느리면 `SKIP_MODELS=1 bash setup.sh`로 모델을 건너뛰고 나중에 다시 실행합니다.
- 7/7 점검에서 Kiro·API 키·Docker가 `[실패]`로 나오는 건 3~5단계를 아직 안 해서입니다. 정상입니다.

![setup.sh가 끝난 화면. 3단계(Kiro)가 [실패], API 키가 [주의]인 것은 아직 안 한 단계라서 정상. 마지막 ✅ 줄이 나오면 성공](img/setup-02-end.jpg)

- 멈추면 화면의 `❌` 메시지와 같은 폴더의 **`setup.log`** 파일을 강사에게 보여 주세요.
- Ollama가 없다면 setup.sh가 설치 방법을 알려 줍니다(4-1 참고). 설치 후 `bash setup.sh`를 다시 실행하면 모델을 받습니다.

**setup.sh가 멈출 때**

| 메시지 | 해결 |
|---|---|
| `Git Bash(또는 MSYS)에서 실행했습니다` | 시작 메뉴에서 **Ubuntu**를 열고 그 창에서 실행 |
| `WSL 1에서 실행 중입니다` | PowerShell(관리자)에서 `wsl --set-version Ubuntu 2` |
| `Windows 드라이브(/mnt/c/...) 안에서 실행했습니다` | `cd ~` 후 저장소를 다시 받기 (화면 안내 그대로) |
| `'curl'(또는 git) 명령이 없습니다` | Ubuntu: `sudo apt update && sudo apt install -y curl git` / macOS: `xcode-select --install` |
| `uv 설치에 실패했습니다`, `패키지 설치(uv sync)에 실패했습니다` | 인터넷(학교 Wi-Fi 로그인 등) 확인 후 다시 실행. 받은 것은 이어서 받습니다 |
| `저장 공간이 ...GB 남았습니다` | 공간을 비우고 다시 실행 (권장 20GB) |
| `일부 패키지를 불러오지 못했습니다` | `rm -rf .venv` 후 `bash setup.sh` |
| `uv가 설치되어 있지만 실행되지 않습니다` | 화면의 `rm -f ...` 명령 실행 후 다시 |
| 끝났는데 새 창에서 `uv: command not found` | 터미널(Ubuntu 창)을 닫았다 다시 열기 |

**Python을 따로 설치하지 않아도 됩니다**

| | 위치 | 바뀌는 것 |
|---|---|---|
| 컴퓨터에 원래 있는 Python (macOS 3.9, Ubuntu 3.10·3.12 등) | `/usr/bin/python3` | 그대로 둡니다 |
| 실습용 Python 3.12 | uv가 관리 (`~/.local/share/uv`) | 새로 받습니다. 관리자 암호 필요 없음 |
| 실습 패키지, 실습용 pip | `labs/.venv/` | 여기에만 설치합니다 |

- 터미널에서 `python3 --version`을 치면 실습 뒤에도 원래 버전이 나옵니다. 정상입니다.
- 그래서 실습 명령은 항상 **`uv run ...`** 으로 시작합니다. 그냥 `python3 ...`이나 `pip install ...`을 치면 원래 있던 Python으로 실행되어 `SyntaxError`, `No module named ...`, `externally-managed-environment` 같은 오류가 납니다.
- 패키지를 더 설치하고 싶으면 `labs` 폴더에서 `uv pip install 패키지이름`. (`setup.sh`를 다시 실행해도 지워지지 않습니다. 저장소 파일은 바뀌지 않아 `git pull`도 문제없습니다)
- JupyterLab·Kiro 노트북 안에서는 신경 쓸 필요가 없습니다. 노트북은 `labs/.venv`의 Python 3.12로 돕니다.

아래 1~6은 setup.sh가 하는 일을 하나씩 직접 하는 방법입니다. setup.sh가 끝났다면 3번(git 등록)만 하고 3단계로 넘어가세요.

### 직접 하기

1. uv 설치 (Windows는 Ubuntu 창, macOS는 터미널):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. **터미널(Ubuntu 창)을 닫았다가 다시 열고** 확인:

```bash
uv --version
```

3. git에 내 이름·이메일 등록(팀 프로젝트용):

```bash
git config --global user.name "홍길동"
git config --global user.email "내이메일@example.com"
```

4. 실습 저장소 받기:

```bash
cd ~
git clone https://github.com/gnidoc327/dongui-2026-winter-ai-camp-labs.git
cd dongui-2026-winter-ai-camp-labs/labs
```

> **Windows**: 반드시 WSL 홈(`~`)에 받으세요. `/mnt/c/...`(Windows 드라이브)에 받으면 매우 느립니다.

5. 실습 패키지 설치(처음 한 번, 수 분 걸림):

```bash
uv sync --inexact
```

6. 점검:

> **Python 파일은 항상 `uv run ...`으로 실행하세요.** `python3 check.py`처럼 실행하면 노트북에 원래 깔린 오래된 Python(예: 3.9)이 쓰여 오류가 납니다. `check.py`는 이 경우 "Python 버전이 너무 낮습니다"라는 안내를 띄우고 멈춥니다.

```bash
uv run check.py --quick
```

1·2단계가 `OK`면 성공입니다. 아직 안 한 3~5단계는 `실패`·`주의`로 나오는 게 정상입니다.

---

## 3단계. Kiro IDE·CLI

[Kiro 설치·로그인 가이드](kiro-setup-guide.md)를 따라 합니다.

- **IDE**: Windows·macOS용 설치 파일로 설치 (Windows도 IDE는 Windows에 설치)
- **CLI**: Windows는 **Ubuntu 창에서**, macOS는 터미널에서 설치
- 둘 다 **Your Organization → IAM Identity Center**로 로그인
- 이어서 가이드 6단계로 **Node.js 설치와 MCP 연결**(`aws-knowledge`, `playwright`)까지 합니다

확인:

```bash
kiro-cli whoami
node --version            # v20 이상
kiro-cli mcp list         # aws-knowledge, playwright가 보이면 OK
```

---

## 4단계. LLM (Ollama · Upstage · Gemini)

### 4-1. Ollama(로컬 LLM)

노트북 안에서 돌아가는 작은 AI 모델입니다. 인터넷·API 키 없이 씁니다.

#### 설치

| Windows (Ubuntu 창) | macOS |
|---|---|
| `sudo apt install -y zstd && curl -fsSL https://ollama.com/install.sh \| sh` | https://ollama.com/download 에서 **Download manually**를 눌러 앱(.dmg)을 받아 설치하고 실행 |

![Ollama 다운로드 화면(macOS). 앱은 회색 명령 상자 아래 Download manually에서 받습니다](img/setup-03-ollama-download.jpg)

#### 모델 받기

한국어와 이미지를 모두 이해하는 **gemma3:4b**를 씁니다.

| 노트북 메모리 | 받을 모델 | 크기 |
|---|---|---|
| macOS 8GB 이상, Windows는 WSL이 쓰는 메모리 4GB 이상(WSL은 노트북 메모리의 약 절반을 씀. setup.sh가 알아서 판단) | `ollama pull gemma3:4b` | 약 3.3GB |
| 그보다 작음 | `ollama pull gemma3:1b` (한국어만, 이미지 불가) | 약 0.8GB |

`gemma3:1b`를 쓴다면 `labs/.env`에 `OLLAMA_MODEL=gemma3:1b`를 적어 둡니다(setup.sh는 자동으로 적어 줍니다). 나중에 메모리를 늘려 4b를 쓰게 되면 이 줄을 `OLLAMA_MODEL=`로 비웁니다.

#### 임베딩 모델 받기 (3일차 RAG용, 약 1.2GB)

```bash
ollama pull bge-m3
```

#### 확인

```bash
ollama run gemma3:4b "공장 전력 데이터를 분석할 때 먼저 볼 것을 한 문장으로 알려 줘"
```

![ollama run 결과. 한국어 답이 한 문장 나오면 성공](img/setup-04-ollama-run.jpg)

답이 나오면 성공입니다. 대화 모드에 들어갔다면 `/bye`로 나옵니다.

| 증상 | 해결 |
|---|---|
| `could not connect to ollama` (Windows) | Ubuntu 창을 하나 더 열어 `ollama serve`를 실행해 둔 채로 다시 시도 |
| `could not connect to ollama` (macOS) | Ollama 앱을 실행(메뉴 막대에 라마 아이콘) |
| 답이 너무 느림 | `ollama pull gemma3:1b` 후 `labs/.env`에 `OLLAMA_MODEL=gemma3:1b`. 브라우저 탭과 다른 프로그램도 닫기 |

작은 로컬 모델은 빠르고 무료지만 사실을 틀리게 말할 때가 있습니다. 정확한 답이 필요한 리포트·설명은 아래 클라우드 API(Gemini, Upstage)를 씁니다.

### 4-2. 클라우드 LLM API 키 (Upstage, Gemini)

둘 다 가입만 하면 무료로 쓸 수 있습니다. **둘 다** 발급해 두면 한쪽 한도가 차도 바로 바꿔 쓸 수 있습니다.

| 서비스 | 특징 | 키 발급 |
|---|---|---|
| **Upstage (Solar)** | 한국어 글을 잘함(이미지 실습은 Gemini 사용). 신규 가입 시 무료 크레딧 | https://console.upstage.ai/api-keys |
| **Google Gemini** (기본) | 한국어 + **이미지** 이해. Google 계정으로 바로 발급, 무료 등급(하루 사용량 제한) | https://aistudio.google.com/apikey |

1. 위 주소에서 각각 로그인 → **API 키 만들기** → 키를 복사합니다.

   ![Google AI Studio의 API 키 화면. 오른쪽 위 "API 키 만들기"를 누릅니다(키 값은 가렸습니다)](img/setup-05-gemini-apikey.jpg)

   !["새 키 만들기" 창. 이름은 그대로 두고 "키 만들기" → 만들어진 키를 복사](img/setup-06-gemini-create.jpg)

2. 실습 폴더에서 설정 파일을 만듭니다.

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
cp -n .env.example .env     # setup.sh를 했다면 이미 있어서 아무 일도 안 일어납니다(덮어쓰지 않음)
```

3. `.env` 파일을 열어 키를 붙여 넣습니다(따옴표 없이).

```
UPSTAGE_API_KEY=발급받은키
GEMINI_API_KEY=발급받은키
```

4. 확인:

```bash
uv run python -m common.llm --provider upstage "한 문장으로 인사해 줘"
uv run python -m common.llm --provider gemini "한 문장으로 인사해 줘"
```

> **API 키는 비밀번호와 같습니다.** 다른 사람에게 보내거나 GitHub에 올리지 마세요(`.env`는 git에 올라가지 않게 설정돼 있습니다).
> 무료 등급은 보낸 내용이 서비스 개선에 쓰일 수 있으니, 실습 데이터는 **집계한 숫자만** 보냅니다.

---

## 5단계. AWS CLI, Docker, 실습 데이터

### AWS CLI 설치

**Windows (Ubuntu 창)**

```bash
cd ~
curl "https://awscli.amazonaws.com/awscli-exe-linux-$(uname -m).zip" -o awscliv2.zip   # 대부분 x86_64, ARM 노트북은 aarch64
unzip -q awscliv2.zip && sudo ./aws/install --update && rm -rf aws awscliv2.zip
aws --version
```

**macOS (터미널)**

```bash
cd ~
curl "https://awscli.amazonaws.com/AWSCLIV2.pkg" -o AWSCLIV2.pkg
sudo installer -pkg AWSCLIV2.pkg -target / && rm AWSCLIV2.pkg
aws --version
```

자격 증명(`aws configure`)은 AWS 계정을 안내받은 뒤 설정합니다. 지금은 설치만 합니다.

### Docker 설치

Docker는 프로그램을 실행 환경째 묶어(이미지) 어디서나 똑같이 실행하게 해 주는 도구입니다. 3일차에는 DB(PostgreSQL)를 띄우는 데 쓰고, 4일차에는 이미지를 만들어 AWS에 서버리스로 배포해 봅니다.

| Windows | macOS |
|---|---|
| https://www.docker.com/products/docker-desktop/ 에서 **Docker Desktop for Windows** 설치 → 설정 → Resources → **WSL Integration**에서 Ubuntu 켜기 | 같은 주소에서 **Docker Desktop for Mac**(Apple 칩 / Intel 칩 중 내 맥에 맞는 것) 설치 |

설치 후 Docker Desktop을 실행해 두고, Ubuntu 창(Windows) 또는 터미널(macOS)에서 확인합니다.

```bash
docker --version
docker run --rm hello-world      # "Hello from Docker!" 가 나오면 성공
```

![docker 확인 화면. Hello from Docker!가 보이면 성공](img/setup-07-docker.jpg)

| 증상 | 해결 |
|---|---|
| `Cannot connect to the Docker daemon` | Docker Desktop 앱이 켜져 있는지 확인 |
| (Windows) Ubuntu에서 `docker` 명령을 못 찾음 | Docker Desktop 설정 → Resources → WSL Integration → Ubuntu 켜기 → Apply |
| 노트북이 많이 느려짐 | 실습하지 않을 때는 Docker Desktop을 종료 |

### 실습 데이터

수업용 전력 데이터는 내려받지 않고 **직접 만듭니다**(약 20초). 누가 만들어도 똑같은 데이터가 나옵니다.

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
uv run python tools/generate_power.py
```

`labs/data/power/` 에 아래 파일이 생깁니다.

| 파일 | 내용 |
|---|---|
| `power_1h.parquet` | 설비 13대, 1시간 단위 (2024.12 ~ 2025.4) |
| `power_1min.parquet` | 설비 13대, 1분 단위 |
| `power_5s_sample.parquet` | 하루치 5초 단위 (센서 원본 모양) |
| `anomalies.csv` | 일부러 넣어 둔 이상 구간의 정답표 |
| `production_daily.csv` | 생산 설비별 일일 생산량 |
| `equipment.csv` | 설비 목록과 설명 |

**데이톤 실제 데이터**(같은 형식)는 프로젝트 때 씁니다. 강사가 안내하는 링크로 받아 `labs/data/power_daton/`에 둡니다. 교육용으로 받은 데이터라 외부에 올리지 않습니다.

---

## 실습 노트북 여는 법

실습은 Jupyter 노트북(`.ipynb`)으로 합니다. 편한 방법 하나를 고르세요. 둘 다 같은 실습 환경(`labs/.venv`)을 씁니다.

### 방법 1. 브라우저 (JupyterLab)

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
uv run jupyter lab
```

브라우저가 열리면 왼쪽 목록에서 노트북을 엽니다. 셀을 고르고 **Shift + Enter**로 실행합니다. 끝낼 때는 터미널에서 `Ctrl + C`.

![JupyterLab에서 00_check_notebook을 실행한 화면. "실습 환경(.venv) 사용: True"가 보이면 준비 완료](img/setup-08-jupyterlab.jpg)

> Windows(WSL)에서 브라우저가 자동으로 안 열리면, 터미널에 나온 `http://localhost:8888/lab?token=...` 주소를 Windows 브라우저에 붙여 넣습니다.

### 방법 2. Kiro IDE

1. **확장 설치** (처음 한 번): Kiro 왼쪽 확장(Extensions) 메뉴에서 **Python**(ms-python)과 **Jupyter**(ms-toolsai)를 검색해 설치합니다. 터미널로 하려면(macOS 터미널, Windows는 PowerShell):

```bash
kiro --install-extension ms-python.python
kiro --install-extension ms-toolsai.jupyter
```

> macOS에서 `kiro: command not found`가 나오면 확장 메뉴에서 설치하면 됩니다(또는 Kiro에서 `Cmd + Shift + P` → `Shell Command: Install 'kiro' command in PATH` 후 터미널을 다시 엽니다).

2. **Restricted Mode(제한 모드) 끄기** (처음 한 번): Kiro는 처음 여는 폴더를 제한 모드로 열어 Python·Jupyter 확장을 꺼 둡니다. 실습 중 계속 뜨지 않게 꺼 둡니다.
   - `Cmd/Ctrl + ,` 로 설정 열기 → 검색창에 `workspace trust` → **Security › Workspace › Trust: Enabled** 체크 해제
   - 설정 파일로 하려면 Kiro 사용자 설정(`settings.json`)에 `"security.workspace.trust.enabled": false` 를 넣습니다.
   - 이 설정은 Kiro로 여는 **모든 폴더**에 적용됩니다. 출처를 모르는 저장소를 열 때는 조심하고, 과정이 끝나면 다시 켜도 됩니다.
3. Kiro에서 **`labs` 폴더**를 엽니다(File → Open Folder).
4. 확장을 방금 설치했다면 `Cmd/Ctrl + Shift + P` → **Developer: Reload Window** 로 창을 다시 불러옵니다.
5. `00_check_notebook.ipynb`를 열고 오른쪽 위 **Select Kernel** → **Python Environments...** → **`.venv`** 를 고릅니다.
6. 셀을 **Shift + Enter**로 실행해 `실습 환경(.venv) 사용: True`가 나오면 완료입니다. 막히면 같은 화면에서 Kiro 채팅으로 바로 질문할 수 있습니다.

![Kiro IDE에서 labs 폴더와 00_check_notebook을 연 화면. 커널은 오른쪽 위 Select Kernel에서 고릅니다](img/setup-09-kiro-notebook.jpg)

| 증상 | 해결 |
|---|---|
| 커널 목록에 "Install Python"만 보임 | 화면 아래 **Restricted Mode** 표시가 있으면 2번(제한 모드 끄기)을 하고 Reload Window |
| 확장을 설치했는데 커널 목록이 비어 있음 | Reload Window |
| 목록에 `.venv`가 없음 | 터미널에서 `uv sync --inexact` 후 Reload Window. 그래도 없으면 `Python: Select Interpreter` → Enter interpreter path → `labs/.venv/bin/python` |

> **Windows**: Kiro IDE는 Windows에, 실습 폴더는 WSL(Ubuntu) 안에 있습니다.
> - Kiro IDE에서 File → Open Folder → 주소창에 `\\wsl.localhost\Ubuntu\home\내이름\dongui-2026-winter-ai-camp-labs\labs` 를 넣어 엽니다(`내이름`은 Ubuntu 사용자 이름. Ubuntu 창에서 `explorer.exe .`를 치면 지금 폴더가 탐색기로 열려 주소를 복사할 수 있습니다).
> - 이렇게 열면 **파일 보기·고치기, Kiro 채팅, Steering, Specs**는 그대로 됩니다.
> - **노트북 실행**은 Kiro가 WSL 안의 `.venv`를 잡지 못할 수 있어 **방법 1(브라우저)** 을 씁니다.
> - Hook이 실행하는 명령(예: `uv run ...`)은 Windows 쪽에서 돌아 `uv`를 찾지 못할 수 있습니다. 2일차 Hook 실습이 안 되면 강사 화면으로 함께 봅니다.

## 마지막 점검

```bash
cd ~/dongui-2026-winter-ai-camp-labs/labs
uv run check.py
```

맨 아래 **요약** 줄을 현황판에 붙여 넣습니다. 예:

```
my-laptop · wsl2 · 1단계 OK | 2단계 OK | 3단계 OK | 4단계 OK | 5단계 주의
```

- `실패`가 있으면 맨 아래에 빨간 **[실패] 문제가 있습니다** 줄이 나옵니다. 그 단계의 `→` 안내를 따라 고친 뒤 다시 실행하세요. 해결이 안 되면 화면 전체를 캡처해 강사에게 보여주세요.
- `주의`는 대부분 지금은 괜찮습니다(예: AWS 자격 증명, 데이터 미배포).

## 다 끝났다면 — 자율 실습

1. **Ollama와 대화하기**: 터미널에서 `ollama run gemma3:4b`로 대화해 보고, 같은 질문을 Python에서 보내 보기(`labs/day1/` 예제)
2. **Kiro에게 코드 시키기**: Kiro에게 "전력 샘플 데이터의 설비별 평균 사용량을 그래프로 그려줘"라고 요청하고 결과를 고쳐 달라고 해 보기
3. **둘을 연결하기**: 2에서 구한 숫자를 Ollama에 넣어 한 문단 요약을 받아 화면에 띄우기
4. 옆 사람이 막혀 있으면 도와주세요. 가장 빠른 도움이 됩니다.
