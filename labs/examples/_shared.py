"""예제 앱들이 같이 쓰는 도우미.

- labs 폴더를 import 경로에 넣어 `common.*` 을 쓸 수 있게 한다
- 데이터 출처(sim: 수업용 생성 데이터 / daton: 실제 수집 데이터)를 고르는 선택지
- Gradio 서버 실행 (포트는 환경변수 GRADIO_SERVER_PORT, 없으면 7860)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

LABS = Path(__file__).resolve().parent.parent
if str(LABS) not in sys.path:
    sys.path.insert(0, str(LABS))

import koreanize_matplotlib  # noqa: E402,F401  그래프 한글
import matplotlib  # noqa: E402

matplotlib.use("Agg")  # 화면 없는 서버에서도 그림을 그리게

from common.data import load_power  # noqa: E402

SOURCES = {"수업용 데이터": "sim", "데이톤 실제 데이터": "daton"}
DEFAULT_SOURCE = "데이톤 실제 데이터" if os.environ.get("POWER_SOURCE") == "daton" else "수업용 데이터"


def available_sources() -> list[str]:
    """받아 둔 데이터만 선택지에 보여 준다."""
    out = []
    for label, key in SOURCES.items():
        try:
            load_power("1h", source=key, equipment="PM-3", end="2024-12-02")
            out.append(label)
        except FileNotFoundError:
            pass
    return out or ["수업용 데이터"]


def power(label: str, freq: str = "1h", **kwargs):
    for k in ("start", "end"):   # 날짜를 잘못 적으면 이유 없는 "Error" 대신 알아볼 수 있는 안내
        if kwargs.get(k):
            try:
                pd.Timestamp(kwargs[k])
            except ValueError:
                import gradio as gr
                raise gr.Error(f"날짜 '{kwargs[k]}' 를 읽지 못했습니다. 2025-03-03 처럼 적어 주세요.") from None
    return load_power(freq, source=SOURCES.get(label, "sim"), **kwargs)


def launch(demo) -> None:
    demo.launch(server_name="127.0.0.1", inbrowser=True,
                server_port=int(os.environ.get("GRADIO_SERVER_PORT", "7860")))
