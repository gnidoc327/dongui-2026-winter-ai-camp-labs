"""LLM 호출 공통 함수 — Ollama(로컬) / Upstage / Gemini 를 같은 코드로 씁니다.

세 곳 모두 OpenAI 방식 API를 지원하므로, 어디를 쓸지는 설정(.env)만 바꾸면 됩니다.

설정 (labs/.env, 예시는 labs/.env.example):
    LLM_PROVIDER=gemini        # gemini | upstage | ollama
    LLM_MODEL=                 # 비우면 기본 모델 (LLM_PROVIDER 쪽 모델 이름)
    OLLAMA_MODEL=gemma3:4b     # 로컬 모델 (메모리가 작으면 setup.sh 가 gemma3:1b 로 적어 둠)
    UPSTAGE_API_KEY=...
    GEMINI_API_KEY=...

사용:
    from common.llm import chat
    print(chat("이번 주 전력 사용량을 한 문단으로 요약해 줘: 설비A 1200kWh, 설비B 800kWh"))
    print(chat("이 부품의 결함을 설명해 줘", images=["불량사진.png"]))   # 이미지: ollama(gemma3:4b), gemini

터미널에서 바로 시험:
    uv run python -m common.llm "안녕하세요"
    uv run python -m common.llm --provider gemini "안녕하세요"

주의: 원본 데이터는 보내지 말고 집계한 숫자만 넣으세요.
      무료 등급(Gemini 등)은 보낸 내용이 서비스 개선에 쓰일 수 있습니다.
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    default_model: str
    key_env: str | None  # API 키 환경변수 이름 (Ollama는 없음)
    signup: str


PROVIDERS = {
    "ollama": Provider("ollama", "http://localhost:11434/v1", "gemma3:4b", None,
                       "https://ollama.com/download"),
    "upstage": Provider("upstage", "https://api.upstage.ai/v1", "solar-mini-4-5", "UPSTAGE_API_KEY",
                        "https://console.upstage.ai/api-keys"),
    "gemini": Provider("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/",
                       "gemini-3.5-flash-lite", "GEMINI_API_KEY", "https://aistudio.google.com/apikey"),
}


class LLMConfigError(RuntimeError):
    """설정(공급자 이름, API 키)이 잘못됐을 때."""


def load_env(path: Path = ENV_FILE) -> None:
    """labs/.env 를 읽어 환경변수로 넣는다. 이미 값이 있는 환경변수는 덮어쓰지 않는다."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")
        # 빈 줄(GEMINI_API_KEY=)은 건너뛰고, 아직 비어 있는 값은 채운다.
        # 그래서 키를 파일 아래에 따로 붙여 넣어도, 노트북 실행 중에 키를 넣어도 다음 호출부터 반영된다.
        if value and not os.environ.get(key):
            os.environ[key] = value


_warned_fallback = False


def get_provider(name: str | None = None) -> Provider:
    """공급자를 고른다. .env 의 공급자 키가 아직 없으면(1일차 키 발급 전) 로컬 ollama 로 대신 답한다.
    provider="gemini" 처럼 직접 고른 경우에는 대신하지 않고 키 안내 오류를 낸다."""
    global _warned_fallback
    load_env()
    explicit = name is not None
    name = (name or os.environ.get("LLM_PROVIDER") or "ollama").strip().lower()
    if name not in PROVIDERS:
        raise LLMConfigError(f"LLM_PROVIDER='{name}'는 지원하지 않습니다. ollama, upstage, gemini 중 하나를 쓰세요.")
    p = PROVIDERS[name]
    if not explicit and p.key_env and not os.environ.get(p.key_env, "").strip():
        # 다른 클라우드 키가 있으면 그것을, 없으면 로컬 ollama 를 쓴다
        other = next((q for q in PROVIDERS.values() if q.key_env and os.environ.get(q.key_env, "").strip()), None)
        sub = other or PROVIDERS["ollama"]
        if not _warned_fallback:
            what = f"{sub.name}" if other else f"로컬 ollama({ollama_model()})"
            print(f"[안내] labs/.env 에 {p.key_env} 가 아직 없어 {what}로 대신 답합니다. "
                  f"키 발급: {p.signup} (세팅 가이드 4-2)", file=sys.stderr)
            _warned_fallback = True
        return sub
    return p


def ollama_model() -> str:
    load_env()
    return os.environ.get("OLLAMA_MODEL", "").strip() or PROVIDERS["ollama"].default_model


def get_client(provider: str | None = None):
    """(OpenAI 클라이언트, 모델 이름)을 돌려준다."""
    from openai import OpenAI  # 실습 환경(uv sync)에 들어 있음

    p = get_provider(provider)
    if p.key_env:
        key = os.environ.get(p.key_env, "").strip()
        if not key:
            raise LLMConfigError(
                f"{p.key_env}가 없습니다. {p.signup} 에서 키를 만들고 labs/.env 에 "
                f"{p.key_env}=발급받은키 를 넣으세요."
            )
    else:
        key = "ollama"  # Ollama는 키가 필요 없지만 값은 있어야 함
    model = ""
    env_name = (os.environ.get("LLM_PROVIDER") or "ollama").strip().lower()
    if p.name == env_name and (provider is None or provider.strip().lower() == env_name):
        model = os.environ.get("LLM_MODEL", "").strip()   # 대신 ollama 로 왔으면 LLM_MODEL(다른 공급자 모델)은 쓰지 않음
    if p.name == "ollama" and not model:
        model = ollama_model()
    return OpenAI(base_url=p.base_url, api_key=key, timeout=120), (model or p.default_model)


DEFAULT_SYSTEM = "당신은 제조 현장 데이터를 돕는 조수입니다. 항상 한국어로 답하세요."
IMAGE_PROVIDERS = {"ollama", "gemini"}  # 이 과정에서 이미지 입력을 확인한 공급자


def _image_part(path: str | Path) -> dict:
    p = Path(path)
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".bmp": "image/bmp", ".webp": "image/webp"}.get(p.suffix.lower(), "image/png")
    data = base64.b64encode(p.read_bytes()).decode()
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}


def chat(prompt: str, *, images: list[str | Path] | None = None, system: str | None = DEFAULT_SYSTEM,
         provider: str | None = None, model: str | None = None,
         max_tokens: int = 512, temperature: float = 0.3) -> str:
    """질문 하나(+이미지 여러 장)를 보내고 답 문자열을 돌려준다."""
    p = get_provider(provider)
    if images and p.name not in IMAGE_PROVIDERS:
        raise LLMConfigError(f"이미지 입력은 {', '.join(sorted(IMAGE_PROVIDERS))}로 실습합니다. --provider gemini 처럼 바꿔 주세요.")
    client, default_model = get_client(provider)
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    if images:
        content = [{"type": "text", "text": prompt}] + [_image_part(i) for i in images]
        messages.append({"role": "user", "content": content})
    else:
        messages.append({"role": "user", "content": prompt})
    res = client.chat.completions.create(
        model=model or default_model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return (res.choices[0].message.content or "").strip()


def extract_json(text: str):
    """LLM 답에서 JSON 부분만 꺼내 파이썬 값으로 바꾼다 (```json 코드 블록, 앞뒤 설명 무시)."""
    import json
    import re

    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    body = m.group(1) if m else text
    start = min([i for i in (body.find("{"), body.find("[")) if i >= 0], default=-1)
    if start < 0:
        raise ValueError(f"JSON을 찾지 못했습니다: {text[:200]}")
    end = max(body.rfind("}"), body.rfind("]"))
    return json.loads(body[start:end + 1])


def chat_json(prompt: str, *, retries: int = 2, safe: bool = False, **kwargs):
    """JSON으로만 답하게 하고 파이썬 dict/list로 돌려준다. 형식이 틀리면 다시 시킨다.
    safe=True 이면 끝내 JSON을 못 받아도 멈추지 않고 None 을 돌려준다(에이전트 반복용)."""
    ask = prompt + "\n\n설명 없이 JSON만 출력하세요."
    last = ""
    for _ in range(retries + 1):
        last = chat(ask, temperature=0.0, **kwargs)
        try:
            return extract_json(last)
        except ValueError:
            ask = prompt + "\n\n앞의 답이 올바른 JSON이 아니었습니다. 다른 글 없이 JSON만 출력하세요."
    if safe:
        return None
    raise ValueError(f"JSON 답을 받지 못했습니다: {last[:200]}")


def main() -> int:
    ap = argparse.ArgumentParser(description="LLM 한 번 호출해 보기")
    ap.add_argument("prompt", nargs="?", default="공장 전력 데이터를 분석할 때 가장 먼저 확인할 것을 두 문장으로 알려 줘.")
    ap.add_argument("--provider", choices=sorted(PROVIDERS), help="비우면 .env의 LLM_PROVIDER")
    ap.add_argument("--model", help="비우면 공급자 기본 모델")
    ap.add_argument("--image", action="append", help="이미지 파일 (여러 번 지정 가능)")
    args = ap.parse_args()

    try:
        p = get_provider(args.provider)
        t0 = time.time()
        answer = chat(args.prompt, images=args.image, provider=args.provider, model=args.model)
    except LLMConfigError as e:
        print(f"[설정 오류] {e}", file=sys.stderr)
        return 1
    except Exception as e:  # noqa: BLE001 — 네트워크·인증 오류를 그대로 보여준다
        print(f"[호출 실패] {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print(f"[{p.name} · {args.model or get_client(args.provider)[1]} · {time.time() - t0:.1f}초]")
    print(answer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
