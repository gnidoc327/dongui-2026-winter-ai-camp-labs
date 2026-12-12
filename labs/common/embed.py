"""임베딩(글 → 숫자 벡터)과 문서 나누기.

    from common.embed import embed, cosine, load_chunks
    v = embed(["최대부하 시간대 단가", "요금이 제일 비싼 시간"])   # (2, 1024) 배열
    cosine(v[0], v[1])

임베딩 모델은 Ollama의 `bge-m3`(한국어 지원, 1024차원)를 씁니다.
없으면 터미널에서 `ollama pull bge-m3` (약 1.2GB).
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")
DOCS = Path(__file__).resolve().parent.parent / "data" / "docs"


class EmbedError(RuntimeError):
    pass


def embed(texts: list[str] | str, batch: int = 32) -> np.ndarray:
    """글 목록을 (개수, 차원) 벡터 배열로. 길이 1로 정규화해서 돌려준다."""
    if isinstance(texts, str):
        texts = [texts]
    out = []
    for i in range(0, len(texts), batch):
        body = json.dumps({"model": EMBED_MODEL, "input": texts[i:i + batch]}).encode()
        req = urllib.request.Request(f"{OLLAMA_URL}/api/embed", data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                out.extend(json.load(r)["embeddings"])
        except urllib.error.HTTPError as e:
            raise EmbedError(f"임베딩 모델 '{EMBED_MODEL}'을 쓸 수 없습니다. 터미널에서 `ollama pull {EMBED_MODEL}` 실행 ({e})") from e
        except (urllib.error.URLError, OSError) as e:
            raise EmbedError("Ollama에 연결할 수 없습니다. Ollama 앱(macOS)이나 `ollama serve`(WSL)를 켜 주세요.") from e
    v = np.array(out, dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """두 벡터의 코사인 유사도 (-1 ~ 1, 클수록 뜻이 비슷)."""
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def split_markdown(text: str, max_chars: int = 600) -> list[tuple[str, str]]:
    """마크다운을 '## 제목' 단위로 나누고, 너무 길면 문단 단위로 한 번 더 자른다. [(제목, 본문)]"""
    title = re.search(r"^# (.+)$", text, re.M)
    doc_title = title.group(1).strip() if title else ""
    parts = re.split(r"^## ", text, flags=re.M)
    chunks = []
    for part in parts[1:]:
        head, _, body = part.partition("\n")
        head = f"{doc_title} > {head.strip()}"
        body = body.strip()
        buf = ""
        for para in re.split(r"\n\s*\n", body):
            if buf and len(buf) + len(para) > max_chars:
                chunks.append((head, buf.strip()))
                buf = ""
            buf += para + "\n\n"
        if buf.strip():
            chunks.append((head, buf.strip()))
    return chunks


def load_chunks(folder: Path = DOCS, max_chars: int = 600) -> list[dict]:
    """수업 문서 폴더의 모든 .md 를 나눠 [{source, title, text}] 로."""
    rows = []
    for f in sorted(Path(folder).glob("*.md")):
        for title, body in split_markdown(f.read_text(encoding="utf-8"), max_chars):
            rows.append({"source": f.name, "title": title, "text": body})
    return rows
