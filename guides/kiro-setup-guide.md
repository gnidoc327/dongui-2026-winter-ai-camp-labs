# Kiro 설치·로그인 가이드 (IDE + CLI)

Kiro IDE 설치·로그인 절차에 **Kiro CLI** 설치·로그인을 추가한 학생용 안내입니다.


## 이 가이드에서 쓰는 값

| 항목 | 값 | 비고 |
|---|---|---|
| Start URL | `<과정 Start URL — 강사가 슬랙으로 안내>` | 수업 전에 강사가 슬랙으로 안내 |
| Region | `us-east-1` | |
| 사용자 이름 | 각자 신청한 **이메일 주소** | |

## 전체 순서

| 단계 | 내용 | Windows | macOS |
|---|---|---|---|
| 1 | 계정 활성화 (비밀번호 설정) | 공통 | 공통 |
| 2 | Access Portal 로그인 확인 | 공통 | 공통 |
| 3 | Kiro IDE 설치·로그인 | Windows용 설치 파일 | macOS용 설치 파일 |
| 4 | Kiro CLI 설치·로그인 | **WSL2(Ubuntu) 안에서** | 터미널에서 |
| 5 | 동작 확인 | 공통 | 공통 |
| 6 | Powers·MCP 연결 (AWS 지식, 브라우저) | IDE와 CLI에 **각각** 등록 | 한 번 등록하면 IDE·CLI 공통 |

---

## 1. 계정 활성화

1. 데이톤(운영자)이 Kiro에 등록하면 `no-reply@login.awsapps.com`에서 **"Reset your password for AWS IAM Identity Center"** 메일이 옵니다. **안 보이면 스팸함을 꼭 확인**하세요.
2. 메일의 **Reset password** 버튼을 눌러 새 비밀번호를 정합니다.
   - 8~64자, 대문자·소문자·숫자·기호를 모두 포함
3. 메일 링크는 **1시간 뒤 만료**됩니다. 만료됐으면 강사(또는 데이톤)에게 재등록을 요청하세요.

## 2. Access Portal 로그인 확인

1. 브라우저에서 Start URL(`<과정 Start URL — 강사가 슬랙으로 안내>`)을 엽니다.
2. 사용자 이름(이메일)과 방금 정한 비밀번호로 로그인합니다.
3. "AWS 액세스 포털로 이동했습니다" 화면이 나오면 성공입니다.


## 3. Kiro IDE 설치·로그인

### 설치

1. https://kiro.dev/downloads/ 에서 내 OS용 파일을 받습니다.
   - **Windows 10·11**: **User Installer**를 고릅니다(관리자 권한 없이 설치됨).
   - **macOS**: Apple Silicon(M1 이후)·Intel 중 내 노트북에 맞는 것.
2. 설치 후 Kiro를 실행합니다.

![kiro.dev/downloads 페이지의 IDE 칸. macOS는 Download IDE(또는 내 칩에 맞는 DMG), Windows는 Windows 탭을 누릅니다. 페이지 위쪽의 CLI·Crew 칸은 IDE가 아닙니다](img/kiro-01-download.jpg)

### 로그인

1. 첫 화면에서 **Sign in**을 누릅니다.
2. 로그인 방법 중 **Your organization**을 고릅니다.
3. 이메일 입력 화면 아래의 **Sign in via IAM Identity Center instead**를 누릅니다.
4. 다음 값을 넣고 **Continue**:
   - Start URL: `<과정 Start URL — 강사가 슬랙으로 안내>` (칸에 예시 주소가 들어 있으면 지우고 이 값으로)
   - Region: `us-east-1`
5. 브라우저가 열리면 2단계 계정으로 로그인하고, **"Kiro IDE이(가) 데이터에 액세스하도록 허용하시겠습니까?"** 에서 **액세스 허용**을 누릅니다.
6. Kiro로 돌아와 로그인·구독 확인이 되면 끝입니다.

## 4. Kiro CLI 설치·로그인

CLI는 터미널에서 Kiro와 대화하며 코드를 만드는 도구입니다. 이 과정에서는 **Windows도 WSL2(Ubuntu) 안에서** 설치해, 맥과 같은 명령으로 실습합니다.

> Windows 11은 PowerShell용 CLI도 있지만, Windows 10은 지원하지 않습니다. 수업에서는 모두 WSL2로 통일합니다.

### 4-1. 터미널 열기

| Windows | macOS |
|---|---|
| 시작 메뉴에서 **Ubuntu** 실행 (1일차 2교시에 WSL2 설치 완료 상태) | **터미널** 앱 실행 |

**Windows(WSL)만**: 먼저 Ubuntu 버전을 확인합니다. Kiro CLI는 glibc 2.34 이상이 필요해서 **Ubuntu 22.04 이상**이어야 합니다.

```bash
lsb_release -d     # Ubuntu 22.04 또는 24.04면 OK (20.04면 강사에게 알려주세요)
sudo apt update && sudo apt install -y curl unzip
```

### 4-2. 설치

Windows(WSL)·macOS 공통:

```bash
curl -fsSL https://cli.kiro.dev/install | bash
```

설치가 끝나면 터미널을 **닫았다가 다시 열고** 확인합니다.

```bash
kiro-cli --version
```

`command not found`가 나오면 경로를 추가합니다(설치 위치는 `~/.local/bin`).

```bash
# Windows(WSL, 터미널 가이드대로 zsh로 바꾼 경우)
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
# macOS(zsh)
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

> `kiro`는 IDE를 여는 명령이고, CLI는 **`kiro-cli`** 입니다. 헷갈리지 마세요.

### 4-3. 로그인

```bash
kiro-cli login
```

1. 로그인 방법 목록에서 **Use with Your Organization**을 고릅니다.
2. Start URL `<과정 Start URL — 강사가 슬랙으로 안내>`, Region `us-east-1`을 입력합니다.
3. 브라우저가 열리면 2단계 계정으로 로그인하고 **액세스 허용**을 누릅니다.
   - **브라우저가 안 열리면**(WSL에서 흔함) 화면에 나온 **URL과 1회용 코드**를 Windows 브라우저에 직접 열어 코드를 입력합니다.
   - 처음부터 코드 방식으로 하려면:

```bash
kiro-cli login --use-device-flow
```

한 줄로 값을 넘기는 방법도 있습니다.

```bash
# "..." 안의 주소를 강사가 알려 준 Start URL로 바꿔 넣으세요
kiro-cli login --license pro --identity-provider "슬랙으로_받은_Start_URL" --region us-east-1
```

## 5. 동작 확인

```bash
kiro-cli whoami
# "Logged in with IAM Identity Center (<과정 Start URL — 강사가 슬랙으로 안내>)" 비슷한 문구가 나오면 성공

kiro-cli chat --no-interactive "안녕하세요. 한 문장으로 자기소개 해줘"
```

IDE는 채팅 창에 "안녕하세요"를 보내 답이 오면 성공입니다.

| 확인 | 명령 / 방법 |
|---|---|
| CLI 버전 | `kiro-cli --version` |
| CLI 로그인 상태 | `kiro-cli whoami` |
| CLI 대화 시작 | `kiro-cli` (또는 `kiro-cli chat`) |
| CLI 업데이트 | `kiro-cli update` |
| CLI 로그아웃 | `kiro-cli logout` |
| 문제 진단 | `kiro-cli diagnostic` |
| IDE 로그아웃 | 명령 팔레트 → `Kiro: Sign Out` |

## 6. Powers와 MCP 연결

Kiro가 바깥 도구를 쓰게 하는 방법이 두 가지 있습니다.

| 용어 | 뜻 |
|---|---|
| **MCP** | AI가 외부 도구(AWS 문서, 브라우저, DB 등)를 호출할 수 있게 연결하는 표준 방식. "MCP 서버"를 하나 등록하면 그 도구를 Kiro가 쓸 수 있음 |
| **Powers** | MCP 연결·사용 지침·작업 요령을 한 묶음으로 만든 **설치형 패키지**. 대화 주제에 맞는 Power만 그때그때 불러와서, 도구가 많아도 AI가 헷갈리지 않게 함 |

이 과정에서는 MCP 서버 두 개를 연결합니다.

| 이름 | 하는 일 | 필요한 것 |
|---|---|---|
| `aws-knowledge` | AWS 공식 문서·모범 사례를 찾아 답함 (AWS가 운영하는 원격 서버) | 없음 (AWS 계정·키 불필요) |
| `playwright` | 브라우저를 열어 웹페이지를 보고 클릭·입력함 (대시보드 화면 확인 등) | **Node.js 20 이상** |

### 6-1. Node.js 설치 (playwright용)

| 어디에 | 설치 |
|---|---|
| macOS | https://nodejs.org 에서 **LTS** 설치 파일(.pkg)을 받아 설치 |
| Windows — IDE용 | https://nodejs.org 에서 **LTS** Windows 설치 파일(.msi)을 받아 설치 |
| Windows — CLI용 (Ubuntu 창) | 아래 명령 |

```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt install -y nodejs
node --version     # v20 이상이면 OK
```

> **Windows는 IDE(Windows)와 CLI(WSL)가 서로 다른 컴퓨터처럼 동작**합니다. 그래서 Node.js와 MCP 설정을 양쪽에 각각 해야 합니다. macOS는 한 번이면 됩니다.

### 6-2. MCP 등록 — Kiro CLI

Windows는 Ubuntu 창, macOS는 터미널에서:

```bash
kiro-cli mcp add --name aws-knowledge --url https://knowledge-mcp.global.api.aws --scope global
kiro-cli mcp add --name playwright --command npx --args "@playwright/mcp@latest" --scope global
```

**Windows(WSL)만**: WSL에서는 브라우저 창을 띄우기 어려우니, playwright를 화면 없이(headless) 실행하도록 등록합니다.

```bash
kiro-cli mcp add --name playwright --command npx --args '["@playwright/mcp@latest","--headless"]' --scope global --force
npx -y playwright install --with-deps chrome       # playwright MCP가 기본으로 쓰는 Chrome과 필요한 라이브러리 설치 (Ubuntu 비밀번호)
```

> playwright MCP는 **Google Chrome**을 씁니다. macOS와 Windows(Kiro IDE용)에 Chrome이 없으면 설치해 두세요(https://www.google.com/chrome). WSL은 위 명령이 설치합니다.

확인: `kiro-cli`로 대화를 시작한 뒤 `/mcp`를 입력하면 연결된 서버와 도구 목록이 나옵니다.

### 6-3. MCP 등록 — Kiro IDE

> macOS는 6-2에서 등록한 설정(`~/.kiro/settings/mcp.json`)을 IDE도 같이 씁니다. **6-3은 Windows만** 하면 됩니다.

1. Kiro IDE에서 `Ctrl + Shift + P` → **Kiro: Open user MCP config (JSON)** 실행
2. 열린 파일 내용을 아래로 바꾸고 저장(`Ctrl + S`):

```json
{
  "mcpServers": {
    "aws-knowledge": {
      "url": "https://knowledge-mcp.global.api.aws"
    },
    "playwright": {
      "command": "npx",
      "args": ["@playwright/mcp@latest"]
    }
  }
}
```

3. 저장하면 자동으로 연결됩니다. Kiro 패널의 **MCP servers**에서 두 서버가 연결 상태인지 확인합니다.
4. 설정에서 "MCP"를 검색해 MCP 지원이 꺼져 있으면 켭니다.

### 6-4. 써 보기

| 서버 | Kiro에게 이렇게 물어보기 |
|---|---|
| aws-knowledge | "S3 버킷에 CSV 파일을 올리는 가장 간단한 방법을 AWS 문서 기준으로 알려줘" |
| playwright | "브라우저로 https://kiro.dev 를 열어서 첫 화면 제목을 알려줘" |
| aside (6-6, 선택) | "Aside로 내 Vercel 대시보드를 열어 my-energy-service 프로젝트의 최근 배포 상태를 알려줘" |

처음 도구를 쓸 때 Kiro가 **실행해도 되는지 물어보면 허용**을 누릅니다.

### 6-5. Powers 둘러보기 (선택)

- **IDE**: 왼쪽의 **유령 + 번개 아이콘**을 눌러 Powers 패널을 엽니다 → **Available Powers**에서 이름을 검색 → 고른 뒤 **+ Install** → **Try the power**로 사용법 안내를 따라 해 봅니다. https://kiro.dev/powers 에서 **Add to Kiro**를 눌러 설치할 수도 있습니다.
- **CLI**: `kiro-cli --v3`로 대화를 시작한 뒤 `/powers`(설치 목록), `/powers install <이름>`(설치).
- 수업에서 꼭 설치할 Power는 없습니다. 4일차 AWS 연동 시간에 같이 살펴봅니다.

### 6-6. 브라우저 MCP 하나 더: Aside (선택)

playwright는 **깨끗한 새 브라우저**를 띄웁니다. 그래서 로그인이 필요한 사이트(Vercel 대시보드, Gmail 등)는 못 들어갑니다. **Aside**는 AI 브라우저 앱으로, **내가 로그인해 둔 브라우저**를 Kiro가 그대로 쓰게 해 줍니다. 4일차에 강사가 Vercel 배포 화면을 찍을 때 이것을 썼습니다.

| | playwright MCP | Aside MCP |
|---|---|---|
| 어떤 브라우저 | 매번 새로 뜨는 빈 브라우저 (로그인 없음) | 내가 쓰는 Aside 브라우저 (로그인 그대로) |
| 비용 | 무료 (오픈소스) | 무료 등급: 주 125크레딧. 브라우저 에이전트를 많이 쓰면 크레딧 소모 |
| 설치 | Node.js + 6-2 명령 한 줄 | Aside 앱(https://aside.com/download, macOS·Windows) + `aside` 명령 |
| 잘하는 일 | 배포한 **내 사이트** 열어 보기·검사, 같은 확인을 몇 번이고 반복 | 로그인이 필요한 **대시보드 작업**(Vercel 설정, 화면 캡처) |
| 조심할 것 | 로그인 필요한 곳은 못 감 | **내 계정 권한으로 움직임**: 결제·삭제·권한 변경은 시키지 않기, 비밀번호·인증 코드는 직접 입력, 화면 캡처에 개인정보가 찍힘 |

등록 (macOS 터미널. Aside 앱을 설치하고 로그인한 뒤):

```bash
curl -fsSL https://releases.aside.com/install.sh | bash     # aside 명령 설치
kiro-cli mcp add --name aside --command aside --args mcp --scope global
```

Windows는 Aside 앱이 Windows에 있고 Kiro CLI는 WSL에 있어 연결 방법이 다릅니다. 수업에서는 강사 시연으로 봅니다.

## 7. 크레딧 아껴 쓰기

Kiro는 질문·작업마다 **크레딧**을 씁니다. 크레딧이 떨어지면 남은 기간 동안 Kiro를 못 쓸 수 있으니 처음부터 아껴 씁니다.

| 항목 | 이번 과정 계정 |
|---|---|
| 1인당 월 크레딧 | (수업 때 안내) |
| 초기화 날짜 | (수업 때 안내) |
| 다 쓰면 | (수업 때 안내) |
| 쓸 수 있는 모델 | (수업 때 안내) |

**모델과 노력치(effort) 고르는 법** (계정 조건이 확인되면 구체적인 모델 이름을 채웁니다)

| 상황 | 모델 | 노력치 |
|---|---|---|
| 평소 질문, 코드 설명, 작은 수정 | 기본값(Auto) 또는 가장 가벼운 모델 | 낮음 |
| 여러 파일을 고치는 기능 구현 | 기본값(Auto) | 보통 |
| Specs 설계, 막힌 버그 해결 | 상위 모델 | 높음 (꼭 필요할 때만) |

**크레딧을 아끼는 습관**

- 질문을 구체적으로: "에러 고쳐줘"보다 에러 메시지와 파일을 짚어서(#File) 한 번에 묻기
- 같은 대화를 너무 길게 이어가지 말고, 주제가 바뀌면 새 대화로 시작
- 단순한 일(파일 이름 바꾸기, 패키지 설치)은 직접 터미널에서
- 남은 크레딧을 매일 한 번 확인

---

## 문제 해결

| 증상 | 해결 |
|---|---|
| 비밀번호 설정 메일이 안 옴 | 스팸함 확인 → 그래도 없으면 강사에게 등록 이메일 확인 요청 |
| 메일 링크가 Time Over | 1시간이 지난 것. 강사(데이톤)에게 재등록 메일 요청 |
| 포털 로그인 시 비밀번호가 틀림 | 강사에게 비밀번호 초기화 요청 |
| IDE 로그인 중 **Local Host 오류** | 될 때까지 다시 시도. Kiro를 껐다 켜고 다시 로그인, 브라우저를 **시크릿 창**이나 다른 브라우저로 바꿔 보기 |
| IDE에 Start URL 칸이 예시 주소로 채워져 있음 | 지우고 `<과정 Start URL — 강사가 슬랙으로 안내>` 입력 |
| `kiro-cli: command not found` | 터미널 다시 열기 → 그래도 안 되면 4-2의 경로 추가 |
| WSL에서 설치 중 glibc 관련 오류 | Ubuntu 20.04일 가능성. `lsb_release -d` 결과를 강사에게 보여주기 |
| CLI 로그인 때 브라우저가 안 열림 | 화면의 URL·코드를 직접 브라우저에 입력, 또는 `kiro-cli login --use-device-flow` |
| `Already logged in` 오류 | `kiro-cli logout` 후 다시 `kiro-cli login` |
| 코드 방식 로그인이 거부됨 | 조직 설정으로 막혀 있을 수 있음 → 강사에게 알리기 |
| `/mcp`에 playwright가 실패로 나옴 | `node --version`이 20 이상인지 확인(Windows는 IDE용·WSL용 각각), WSL은 6-2의 headless 등록과 브라우저 설치 |
| Windows IDE에서 playwright만 실패 (`spawn npx ENOENT` 등) | 6-3 파일의 playwright를 `"command": "cmd", "args": ["/c", "npx", "@playwright/mcp@latest"]`로 바꾸고 저장 |
| IDE에서 MCP 서버가 안 보임 | 설정에서 MCP 지원 켜기, 6-3 파일 저장 확인, Kiro 패널 Output → "Kiro - MCP Logs" 확인 |

