"""실습 데이터 불러오기.

    from common.data import load_power
    df = load_power("1h")                    # 수업용 생성 데이터, 1시간 단위
    df = load_power("1min", source="daton")  # 데이톤 실제 데이터(받아 둔 경우), 1분 단위

데이터가 없으면 `uv run python tools/generate_power.py` 를 먼저 실행하세요.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
SOURCES = {"sim": DATA / "power", "daton": DATA / "power_daton"}
FILES = {"1h": "power_1h.parquet", "1min": "power_1min.parquet", "5s": "power_5s_sample.parquet"}


def _path(source: str, name: str) -> Path:
    if source not in SOURCES:
        raise ValueError(f"source는 {list(SOURCES)} 중 하나입니다")
    p = SOURCES[source] / name
    if not p.is_file():
        hint = ("labs 폴더에서 `uv run python tools/generate_power.py` 를 실행하세요."
                if source == "sim" else "데이톤 데이터를 받아 labs/data/power_daton/ 에 두세요.")
        raise FileNotFoundError(f"{p} 가 없습니다. {hint}")
    return p


def load_power(freq: str = "1h", source: str = "sim", equipment: str | list[str] | None = None,
               start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """전력 데이터. freq: '1h' | '1min' | '5s', source: 'sim'(수업용) | 'daton'(실제)."""
    if freq not in FILES:
        raise ValueError(f"freq는 {list(FILES)} 중 하나입니다")
    df = pd.read_parquet(_path(source, FILES[freq]))
    if equipment is not None:
        df = df[df.equipment.isin([equipment] if isinstance(equipment, str) else equipment)]
    if start is not None:
        df = df[df.ts >= pd.Timestamp(start)]
    if end is not None:
        df = df[df.ts < pd.Timestamp(end)]
    return df.reset_index(drop=True)


def load_anomalies() -> pd.DataFrame:
    """수업용 데이터에 넣어 둔 이상 구간의 정답표."""
    return pd.read_csv(_path("sim", "anomalies.csv"), parse_dates=["start", "end"])


def load_production() -> pd.DataFrame:
    """생산 설비별 일일 생산량 (MES·ERP 연결 실습용)."""
    return pd.read_csv(_path("sim", "production_daily.csv"), parse_dates=["date"])


def load_equipment() -> pd.DataFrame:
    return pd.read_csv(_path("sim", "equipment.csv"))
