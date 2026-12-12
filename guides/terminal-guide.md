# 터미널 설정 (zsh · Oh My Zsh · Homebrew · 플러그인)

1일차 2교시에 모두 진행합니다. Windows는 WSL2(Ubuntu) 설치가 끝난 뒤 Ubuntu 창에서, macOS는 터미널에서 합니다.
Windows와 macOS가 **같은 순서, 거의 같은 명령**으로 진행됩니다. 다른 부분만 따로 표시했습니다.

> **이 가이드를 개발환경 세팅 2단계(uv 설치)보다 먼저 하세요.** Oh My Zsh가 `~/.zshrc` 파일을 새로 만들기 때문에, 먼저 설치한 프로그램의 경로 설정이 사라질 수 있습니다.

| 순서 | 내용 | 걸리는 시간 |
|---|---|---|
| 0 | 준비: 터미널 앱, 기본 도구 | 5~10분 |
| 1 | zsh | 1~3분 |
| 2 | Oh My Zsh | 2분 |
| 3 | Homebrew | 5~15분 |
| 4 | 테마: powerlevel10k + 폰트 | 10분 |
| 5 | 플러그인 | 5분 |

---

## 0. 준비

### 터미널 앱

| Windows | macOS |
|---|---|
| **Windows Terminal** (Windows 11은 기본 설치, Windows 10은 Microsoft Store에서 설치). 탭 옆 `∨` 를 눌러 **Ubuntu**를 엽니다 | 기본 **터미널** 앱. 원하면 **iTerm2** (https://iterm2.com/downloads.html) |

### 기본 도구

**Windows (Ubuntu 창)** — git, curl, 컴파일 도구를 설치합니다. 비밀번호는 WSL 설치 때 정한 것입니다.

```bash
sudo apt update && sudo apt install -y git curl unzip zstd build-essential procps file
```

**macOS (터미널)** — git을 설치합니다. 창이 뜨면 **설치**를 누르고, "이미 설치되어 있다"고 나오면 넘어갑니다.

```bash
xcode-select --install
```

## 1. zsh

zsh는 명령을 입력받는 셸의 한 종류입니다(bash와 비슷).

| Windows | macOS |
|---|---|
| Ubuntu 기본 셸은 bash라서 설치합니다:<br>`sudo apt install -y zsh` | 이미 기본 셸이 zsh입니다. 확인만 합니다:<br>`echo $SHELL` → `/bin/zsh` |

## 2. Oh My Zsh

zsh 설정·테마·플러그인을 쉽게 관리하는 도구입니다. Windows·macOS 같은 명령입니다.

```bash
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
```

- **Windows**: "기본 셸을 zsh로 바꿀까요?"라고 물으면 `Y` → 비밀번호 입력. 이제 Ubuntu 창을 열면 zsh로 시작합니다.
- 설치가 끝나면 프롬프트 모양이 바뀝니다(`➜  ~`).

## 3. Homebrew

프로그램을 `brew install 이름` 한 줄로 설치하게 해 주는 패키지 관리자입니다. macOS뿐 아니라 **WSL(Linux)에서도 같은 명령**으로 씁니다.

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

중간에 비밀번호를 묻고 Enter를 한 번 더 누르라고 합니다. 끝나면 **경로 설정**을 `~/.zshrc`에 넣습니다(내 컴퓨터에 맞는 줄 하나만).

| 컴퓨터 | 실행할 명령 |
|---|---|
| Windows (WSL) | `sed -i '1i eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"' ~/.zshrc` (파일 **맨 앞**에 넣어야 5단계 autojump가 새 창에서도 동작) |
| macOS (M1 이후, Apple 칩) | `echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zshrc` |
| macOS (Intel 칩) | `echo 'eval "$(/usr/local/bin/brew shellenv)"' >> ~/.zshrc` |

적용하고 확인합니다.

```bash
source ~/.zshrc
brew --version
brew install wget
```

> 설치 끝에 화면에 나오는 **Next steps** 안내도 같은 내용입니다. 안내에 다른 경로가 나오면 그 경로를 따르세요.
> Windows 노트북 중 ARM 칩(Snapdragon 등)은 Homebrew 지원이 불안정할 수 있습니다. 설치가 안 되면 강사에게 알려주세요.

## 4. 테마: powerlevel10k

프롬프트에 현재 폴더, git 브랜치, 실행 결과 등을 보기 좋게 보여주는 테마입니다.

### 4-1. 폰트 설치 (먼저)

아이콘과 한글이 깨지지 않으려면 **MesloLGS NF** 폰트가 필요합니다. 아래 4개를 **모두** 받아 더블클릭해서 설치합니다.

- [MesloLGS NF Regular](https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Regular.ttf)
- [MesloLGS NF Bold](https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Bold.ttf)
- [MesloLGS NF Italic](https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Italic.ttf)
- [MesloLGS NF Bold Italic](https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Bold%20Italic.ttf)

> **Windows**: 폰트는 Ubuntu가 아니라 **Windows에** 설치합니다(브라우저로 받아 더블클릭 → 설치).

설치한 뒤 터미널 글꼴을 **MesloLGS NF**로 바꿉니다.

| 터미널 | 글꼴 바꾸는 곳 |
|---|---|
| Windows Terminal | 설정 → 프로필 **Ubuntu** → 모양 → 글꼴 |
| macOS 기본 터미널 | 설정 → 프로필 → 텍스트 → 서체 |
| iTerm2 | Settings → Profiles → Text → Font |
| Kiro / VS Code 터미널 | 설정에서 `terminal.integrated.fontFamily` 검색 → `MesloLGS NF` |

### 4-2. 테마 설치

brew로 설치하면 꼬이는 경우가 있어서 git으로 받습니다.

```bash
git clone --depth=1 https://github.com/romkatv/powerlevel10k.git "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/themes/powerlevel10k"
```

`~/.zshrc`의 `ZSH_THEME` 줄을 바꿉니다(아래 명령이 대신 바꿔 줍니다).

```bash
sed -i.bak 's|^ZSH_THEME=.*|ZSH_THEME="powerlevel10k/powerlevel10k"|' ~/.zshrc
```

터미널을 닫았다 다시 열면 설정 질문이 시작됩니다. 화면을 보며 마음에 드는 모양을 고르면 됩니다.
나중에 다시 설정하려면 `p10k configure`를 실행합니다.

## 5. 플러그인

| 플러그인 | 하는 일 | 설치 |
|---|---|---|
| `git` | git 명령 줄임말(`gst`, `gco` 등) | 기본 포함 |
| `autojump` | 한 번 갔던 폴더는 `j 키워드`만으로 이동 | brew |
| `zsh-autosuggestions` | 전에 쳤던 명령을 회색으로 추천 (→ 키로 완성) | git |
| `zsh-syntax-highlighting` | 없는 명령은 빨간색, 맞는 명령은 초록색으로 표시 | git |

### 5-1. 설치 (Windows·macOS 공통)

```bash
brew install autojump
git clone https://github.com/zsh-users/zsh-autosuggestions ${ZSH_CUSTOM:-~/.oh-my-zsh/custom}/plugins/zsh-autosuggestions
git clone https://github.com/zsh-users/zsh-syntax-highlighting.git ${ZSH_CUSTOM:-~/.oh-my-zsh/custom}/plugins/zsh-syntax-highlighting
```

### 5-2. 켜기

`~/.zshrc`에서 `plugins=(git)` 줄을 찾아 아래처럼 바꿉니다. `zsh-syntax-highlighting`은 **맨 뒤에** 둡니다.

```bash
plugins=(
        git
        autojump
        zsh-autosuggestions
        zsh-syntax-highlighting
)
```

> 파일 편집이 익숙하지 않으면 Kiro로 `~/.zshrc`를 열어 고쳐도 됩니다. 터미널에서는 `nano ~/.zshrc` (저장 `Ctrl+O` → Enter, 나가기 `Ctrl+X`).

저장한 뒤 적용합니다.

```bash
source ~/.zshrc
```

나중에 쓰는 도구가 늘면 Oh My Zsh에 들어 있는 플러그인을 이름만 추가해서 켤 수 있습니다(예: `docker`, `kubectl`, `terraform`).
플러그인이 너무 많으면 터미널이 느려지니 꼭 필요한 것만 쓰세요. 자동완성이 느려지면 명령 기록(`~/.zsh_history`)을 비우면 빨라집니다.

---

## 다 됐는지 확인

```bash
echo $SHELL        # .../zsh
brew --version     # Homebrew 버전
j --help           # autojump 도움말이 나오면 OK
```

명령을 치는 동안 회색 추천 글자와 초록·빨간색 표시가 보이면 플러그인까지 완료입니다.

## 문제 해결

| 증상 | 해결 |
|---|---|
| `brew: command not found` | 3단계의 경로 설정(`echo 'eval ...' >> ~/.zshrc`) 후 `source ~/.zshrc` |
| `uv`, `kiro-cli` 를 못 찾음 (먼저 설치한 경우) | `~/.zshrc` 맨 아래에 `export PATH="$HOME/.local/bin:$PATH"` 추가 후 `source ~/.zshrc` |
| 예전 설정이 필요함 | Oh My Zsh 설치 전 파일이 `~/.zshrc.pre-oh-my-zsh`로 남아 있습니다. 필요한 줄을 옮겨 오세요 |
| `p10k` 명령을 못 찾음 | `~/.zshrc`의 `ZSH_THEME` 줄 확인 → 터미널 다시 열기 |
| 아이콘이 네모(□)나 물음표로 보임 | 4-1의 폰트 4개 설치, 터미널 글꼴을 MesloLGS NF로 변경 |
| (Windows) Ubuntu 창을 열면 여전히 bash | `chsh -s $(which zsh)` 실행 후 Ubuntu 창 다시 열기 |
| (Windows) Homebrew 설치 중 오류 | 0단계의 기본 도구(`build-essential` 등)를 설치했는지 확인 |
