# -*- coding: utf-8 -*-
# 동의대 동계 AI 교육 — 개발환경 점검 (시작 파일)
#
# 실행:  uv run check.py          (항상 이렇게 실행합니다)
#
# 이 파일은 Python 2.7, 3.5 같은 아주 오래된 Python으로 실행해도
# 문법 오류 없이 "버전이 낮다"는 안내를 띄우도록 일부러 옛 문법만 씁니다.
# 실제 점검은 _check.py 에 있습니다. 이 파일에 f-string 등 새 문법을 넣지 마세요.
import os
import sys

REQUIRED = (3, 11)
RED = "\033[31m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _find_on_path(name):
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = os.path.join(d, name)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def _color(text):
    if hasattr(sys.stdout, "isatty") and sys.stdout.isatty() and not os.environ.get("NO_COLOR"):
        return RED + BOLD + text + RESET
    return text


def _old_python_error():
    ver = "%d.%d.%d" % (sys.version_info[0], sys.version_info[1], sys.version_info[2])
    has_uv = _find_on_path("uv") is not None
    lines = [
        "",
        _color("[실패] Python 버전이 너무 낮습니다 — 점검을 시작할 수 없습니다"),
        "",
        "  지금 실행한 Python : %s" % ver,
        "  위치               : %s" % sys.executable,
        "  이 과정에 필요한 버전: %d.%d 이상" % REQUIRED,
        "",
        "  원인: `python check.py` / `python3 check.py`로 실행해서,",
        "        노트북에 원래 깔려 있던 오래된 Python이 쓰였습니다.",
        "",
    ]
    if has_uv:
        lines += [
            "  해결: 실습 폴더에서 아래처럼 실행하세요. (uv가 맞는 Python을 알아서 준비합니다)",
            "",
            "      uv run check.py",
        ]
    else:
        lines += [
            "  해결: uv가 아직 없습니다. 아래 명령으로 uv를 설치하고, 터미널을 닫았다 다시 연 뒤",
            "        실습 폴더에서 `uv run check.py`로 실행하세요. (가이드 2단계)",
            "",
            "      curl -LsSf https://astral.sh/uv/install.sh | sh",
        ]
    lines.append("")
    sys.stdout.write("\n".join(lines) + "\n")


def main():
    if tuple(sys.version_info[:2]) < REQUIRED:
        _old_python_error()
        return 1
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    import _check  # noqa: E402 — 버전 확인 뒤에 불러와야 함
    return _check.main()


if __name__ == "__main__":
    sys.exit(main())
