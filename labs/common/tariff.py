"""전기요금(시간대별)과 탄소배출 계산.

⚠️ 아래 단가와 배출계수는 **수업용 예시 값**입니다. 실제 청구서와 다를 수 있습니다.
   - 요금: 산업용(을) 고압A 선택Ⅱ의 시간대별 단가를 정리한 공개 자료(2026년 기준 정리) 값을 겨울·봄에 단순 적용
   - 배출계수: 국가 전력 배출계수 예시 값
   실제 값으로 바꾸려면 이 파일의 숫자만 고치면 모든 실습에 반영됩니다.

    from common.tariff import add_cost
    df = add_cost(load_power("1h"))   # load_type, rate_krw, cost_krw, co2_kg 열이 붙음
"""
from __future__ import annotations

import pandas as pd

# 원/kWh — 겨울(11~2월), 봄(3~5월). 수업용 예시
RATE = {
    "winter": {"경부하": 123.0, "중간부하": 164.0, "최대부하": 204.6},
    "spring": {"경부하": 101.0, "중간부하": 127.0, "최대부하": 156.0},
}
BASE_KRW_PER_KW = 8320  # 기본요금 원/kW (계약전력 기준, 월)
CO2_KG_PER_KWH = 0.4594  # 수업용 예시 배출계수 (tCO2/MWh = kgCO2/kWh)

# 시간대 구분 (시 단위, [시작, 끝))
BLOCKS = {
    "winter": {"최대부하": [(9, 12), (16, 19)], "중간부하": [(8, 9), (12, 16), (19, 22)]},
    "spring": {"최대부하": [(11, 12), (13, 18)], "중간부하": [(8, 11), (12, 13), (18, 22)]},
}


def season(ts: pd.Series) -> pd.Series:
    return ts.dt.month.map(lambda m: "winter" if m in (11, 12, 1, 2) else "spring")


def load_type(ts: pd.Series) -> pd.Series:
    """각 시각의 부하 구분(경부하·중간부하·최대부하). 주말·공휴일 구분은 수업에서 생략."""
    hours = ts.dt.hour
    seasons = season(ts)
    out = pd.Series("경부하", index=ts.index)
    for s, blocks in BLOCKS.items():
        for name, ranges in blocks.items():
            for a, b in ranges:
                out[(seasons == s) & (hours >= a) & (hours < b)] = name
    return out


def add_cost(df: pd.DataFrame) -> pd.DataFrame:
    """energy_kwh 열이 있는 데이터에 요금·탄소 열을 붙인다."""
    out = df.copy()
    out["load_type"] = load_type(out.ts)
    s = season(out.ts)
    out["rate_krw"] = [RATE[a][b] for a, b in zip(s, out.load_type)]
    out["cost_krw"] = out.energy_kwh * out.rate_krw
    out["co2_kg"] = out.energy_kwh * CO2_KG_PER_KWH
    return out
