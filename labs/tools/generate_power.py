"""수업용 공장 전력 데이터를 만든다 (현실적인 패턴 + 정답이 있는 이상 구간).

제공받은 실제 수집 데이터(data/power_daton)는 설비·시간대 차이가 거의 없어 예측·탐색 실습에 쓰기 어렵다.
그래서 같은 설비 13대·같은 기간·같은 열 형식으로, 공장다운 패턴을 넣은 수업용 데이터를 만든다.

사용 (실습 폴더 labs 에서, 약 20초):
    uv run python tools/generate_power.py

시드가 고정돼 있어 누가 실행해도 똑같은 데이터가 나옵니다.

만드는 파일
    power_1min.parquet       설비별 1분 단위 (약 280만 행)
    power_1h.parquet         설비별 1시간 단위 (약 4.7만 행)
    power_5s_sample.parquet  2025-03-04 하루치 5초 단위 (센서 데이터 구조 설명용)
    anomalies.csv            넣어 둔 이상 구간의 정답표
    production_daily.csv     생산 설비별 일일 생산량 (MES·ERP 연결 실습용)
    equipment.csv            설비 목록과 설명

열 (데이톤 원본을 줄인 power_daton 과 같음)
    equipment_id, equipment, ts, active_kw, peak_kw, energy_kwh,
    power_factor(%), reactive_kvar, voltage_v, current_a, n_samples
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261228
START, END = "2024-12-01 00:00", "2025-04-30 00:00"
HOLIDAYS = pd.to_datetime([
    "2024-12-25", "2025-01-01", "2025-01-27", "2025-01-28", "2025-01-29", "2025-01-30",
    "2025-03-01", "2025-03-03",
])
V_LL = 380.0  # 선간전압

# (id, 이름, 종류, 설명)
EQUIPMENT = [
    (1, "PM-3", "press", "프레스 라인 3번. 2교대(08~24시) 가동"),
    (2, "L-1전등", "light", "1공장 조명. 근무 시간 점등"),
    (3, "분쇄기(2)", "crusher", "원료 분쇄기 2번. 주간 간헐 가동"),
    (4, "분쇄기(1)", "crusher", "원료 분쇄기 1번. 주간 간헐 가동 (3월 베어링 마모)"),
    (5, "좌측분전반", "panel", "좌측 분전반. 공용 부하(공조·콘센트) 합계"),
    (11, "우측분전반1", "panel", "우측 분전반 1. 공용 부하 합계"),
    (12, "4호기", "molding", "성형기 4호기. 2교대"),
    (13, "3호기", "molding", "성형기 3호기. 2교대 (2월 역률 저하)"),
    (14, "2호기", "molding", "성형기 2호기. 2교대 (센서 끊김 구간 있음)"),
    (15, "예비건조기", "dryer", "예비 건조기. 추운 날·성수기에만 가동"),
    (16, "호이스트", "hoist", "호이스트(크레인). 짧게 자주 가동"),
    (17, "6호기", "molding", "성형기 6호기. 3교대(24시간)"),
    (18, "우측분전반2", "panel", "우측 분전반 2. 공용 부하 합계"),
]


def daily_temperature(days: pd.DatetimeIndex, rng: np.random.Generator) -> np.ndarray:
    """부산 근처 겨울~봄 일평균 기온(대략). 1월 중순이 가장 춥다."""
    doy = (days - pd.Timestamp("2025-01-15")).days.values
    base = 3.5 + 7.5 * (1 - np.cos(np.clip(doy, -60, 120) / 120 * np.pi)) / 2 * 1.6
    noise = np.convolve(rng.normal(0, 2.0, len(days)), np.ones(3) / 3, mode="same")
    return base + noise


def schedule(minutes: pd.DatetimeIndex, kind: str) -> np.ndarray:
    """0~1 가동 계획 (교대·주말·공휴일)."""
    h = minutes.hour.values + minutes.minute.values / 60
    dow = minutes.day_of_week.values
    day = minutes.normalize()
    holiday = day.isin(HOLIDAYS)
    weekday = (dow < 5) & ~holiday
    saturday = (dow == 5) & ~holiday
    two_shift = ((h >= 8) & (h < 24))
    if kind in ("press", "molding"):
        on = np.where(weekday, two_shift, np.where(saturday, (h >= 8) & (h < 17), False))
        return on.astype(float)
    if kind == "molding3":
        return np.where(holiday, 0.0, np.where(dow == 6, 0.3, 1.0))
    if kind in ("crusher", "hoist"):
        on = np.where(weekday, (h >= 8) & (h < 18), np.where(saturday, (h >= 8) & (h < 12), False))
        return on.astype(float)
    if kind == "light":
        on = np.where(weekday, (h >= 7) & (h < 23.5), np.where(saturday, (h >= 7) & (h < 18), False))
        return on.astype(float)
    if kind == "panel":
        work = np.where(weekday, (h >= 7) & (h < 24), np.where(saturday, (h >= 7) & (h < 18), False))
        return 0.35 + 0.65 * work
    return np.ones(len(minutes))


def smooth(x: np.ndarray, n: int) -> np.ndarray:
    return np.convolve(x, np.ones(n) / n, mode="same")


def ar1(n: int, phi: float, sigma: float, rng: np.random.Generator) -> np.ndarray:
    e = rng.normal(0, sigma, n)
    out = np.empty(n)
    acc = 0.0
    for i in range(n):  # 216k — 설비 13대라도 수 초
        acc = phi * acc + e[i]
        out[i] = acc
    return out


def make_equipment(eid, name, kind, minutes, temp_min, rng):
    n = len(minutes)
    noise = ar1(n, 0.97, 0.04, rng)  # 천천히 흔들리는 잡음
    if kind == "press":
        sch = schedule(minutes, kind)
        cyc = (np.sin(np.arange(n) * 2 * np.pi / 3) > 0).astype(float)  # 3분 주기 프레스 사이클
        kw = 2.0 + sch * (16 + 6 * cyc) * (1 + noise)
    elif kind == "molding":
        sch = schedule(minutes, "molding3" if name == "6호기" else kind)
        scale = {"4호기": 14, "3호기": 12, "2호기": 11, "6호기": 13}[name]
        heat = smooth(sch, 40)  # 가동 시작 때 히터 예열로 천천히 올라감
        kw = 1.2 + scale * heat * (1 + noise) + 2.0 * np.clip(np.diff(heat, prepend=0) * 40, 0, None)
    elif kind == "crusher":
        sch = schedule(minutes, kind)
        run = (rng.random(n) < 0.02).astype(float)
        run = np.clip(np.convolve(run, np.ones(25), mode="same"), 0, 1)  # 20~30분씩 돌림
        scale = 32 if name == "분쇄기(1)" else 28
        kw = 0.4 + sch * run * scale * (1 + noise)
    elif kind == "hoist":
        sch = schedule(minutes, kind)
        burst = (rng.random(n) < 0.08).astype(float) * rng.uniform(6, 14, n)
        kw = 0.2 + sch * burst
    elif kind == "light":
        sch = schedule(minutes, kind)
        kw = 0.3 + sch * 3.2 * (1 + 0.2 * noise)
    elif kind == "panel":
        sch = schedule(minutes, kind)
        heating = np.clip(8 - temp_min, 0, None) * 0.55  # 추울수록 난방 부하
        base = {"좌측분전반": 6, "우측분전반1": 5, "우측분전반2": 4}[name]
        kw = (base + heating) * sch * (1 + noise)
    elif kind == "dryer":
        day = minutes.normalize()
        cold_days = pd.Index(day.unique())[daily_flags_cold]
        on = day.isin(cold_days) & (minutes.hour.values >= 6) & (minutes.hour.values < 22)
        kw = 0.3 + on * 9.5 * (1 + 0.5 * noise)
    else:
        raise ValueError(kind)
    return np.clip(kw, 0.05, None)


def power_factor(kw, kind, rng):
    full = {"press": 22, "molding": 15, "crusher": 32, "hoist": 14, "light": 3.5, "panel": 12, "dryer": 10}[kind]
    load = np.clip(kw / full, 0, 1.2)
    pf = 0.62 + 0.32 * (1 - np.exp(-4 * load)) + rng.normal(0, 0.005, len(kw))  # 가벼운 부하일수록 역률 낮음
    return np.clip(pf, 0.5, 0.99)


def main(out: Path) -> None:
    rng = np.random.default_rng(SEED)
    out.mkdir(parents=True, exist_ok=True)
    minutes = pd.date_range(START, END, freq="1min")
    days = pd.date_range(START, END, freq="1D")
    temp_day = daily_temperature(days, rng)
    temp_min = np.interp(minutes.asi8, days.asi8, temp_day) + 3 * np.sin((minutes.hour.values - 9) / 24 * 2 * np.pi)
    global daily_flags_cold
    daily_flags_cold = temp_day < 2.5  # 예비건조기는 일평균 2.5도 미만인 날 가동

    anomalies = []
    frames = []
    for eid, name, kind, _ in EQUIPMENT:
        kw = make_equipment(eid, name, kind, minutes, temp_min, rng)
        pf = power_factor(kw, kind, rng)

        # ── 넣어 두는 이상 구간 (정답표에 기록) ──
        if name == "분쇄기(1)":  # 베어링 마모: 3/3~3/17 전력이 서서히 증가 → 3/18 정지
            s, e = pd.Timestamp("2025-03-03"), pd.Timestamp("2025-03-18")
            m = (minutes >= s) & (minutes < e)
            ramp = np.linspace(0, 1, m.sum())
            running = kw[m] > 1
            kw[m] = np.where(running, kw[m] * (1 + 0.45 * ramp), kw[m] + 2.6 * ramp)  # 가동 중 +45%, 공회전도 마찰로 증가
            stop = (minutes >= e) & (minutes < e + pd.Timedelta(days=2))
            kw[stop] = 0.4
            anomalies += [dict(equipment=name, start=s, end=e, type="베어링 마모",
                               description="2주 동안 가동 중 전력이 최대 45%, 쉬는 동안 전력도 0.4→3kW로 서서히 증가"),
                          dict(equipment=name, start=e, end=e + pd.Timedelta(days=2), type="고장 정지",
                               description="베어링 교체로 이틀간 정지")]
        if name == "3호기":  # 역률 저하: 콘덴서 이상
            s, e = pd.Timestamp("2025-02-10"), pd.Timestamp("2025-02-15")
            m = (minutes >= s) & (minutes < e)
            pf[m] = pf[m] - 0.18
            anomalies.append(dict(equipment=name, start=s, end=e, type="역률 저하",
                                  description="진상 콘덴서 이상으로 역률이 약 18%p 떨어짐 (요금 할증 원인)"))
        if name == "4호기":  # 순간 과부하 스파이크
            idx = rng.choice(np.where(kw > 5)[0], 12, replace=False)
            for i in sorted(idx):
                kw[i:i + 3] *= 2.4
                anomalies.append(dict(equipment=name, start=minutes[i], end=minutes[i] + pd.Timedelta(minutes=3),
                                      type="순간 과부하", description="3분간 평소의 약 2.4배"))
        if name == "호이스트":  # 주말 밤 대기 전력 이상 (전원 미차단)
            s, e = pd.Timestamp("2025-01-11 18:00"), pd.Timestamp("2025-01-13 07:00")
            m = (minutes >= s) & (minutes < e)
            kw[m] = 3.5 + rng.normal(0, 0.1, m.sum())
            anomalies.append(dict(equipment=name, start=s, end=e, type="전원 미차단",
                                  description="주말 동안 전원이 켜진 채 대기 전력 3.5kW 소비"))
        if name == "L-1전등":  # 설 연휴 조명 미소등
            s, e = pd.Timestamp("2025-01-28 00:00"), pd.Timestamp("2025-01-30 12:00")
            m = (minutes >= s) & (minutes < e)
            kw[m] = 3.4 + rng.normal(0, 0.05, m.sum())
            anomalies.append(dict(equipment=name, start=s, end=e, type="소등 누락",
                                  description="설 연휴에 조명이 켜져 있음"))

        pf = np.clip(pf, 0.4, 0.99)
        q = kw * np.tan(np.arccos(pf))
        volt = 220 + ar1(len(kw), 0.99, 0.15, rng) + rng.normal(0, 0.4, len(kw))
        cur = kw * 1000 / (np.sqrt(3) * V_LL * pf)
        df = pd.DataFrame({
            "equipment_id": eid, "equipment": name, "ts": minutes,
            "active_kw": kw.round(3), "peak_kw": (kw * (1 + np.abs(rng.normal(0, 0.03, len(kw))))).round(3),
            "energy_kwh": (kw / 60).round(4), "power_factor": (pf * 100).round(2),
            "reactive_kvar": q.round(3), "voltage_v": volt.round(2), "current_a": cur.round(2), "n_samples": 12,
        })
        if name == "2호기":  # 센서 통신 끊김: 값이 비어 있음
            s, e = pd.Timestamp("2025-02-20 13:00"), pd.Timestamp("2025-02-20 19:30")
            m = (df.ts >= s) & (df.ts < e)
            df.loc[m, ["active_kw", "peak_kw", "energy_kwh", "power_factor", "reactive_kvar", "voltage_v", "current_a"]] = np.nan
            df.loc[m, "n_samples"] = 0
            anomalies.append(dict(equipment=name, start=s, end=e, type="센서 끊김",
                                  description="통신 장애로 6시간 30분 동안 값이 없음 (결측치)"))
        frames.append(df)

    p1m = pd.concat(frames, ignore_index=True)
    p1m.to_parquet(out / "power_1min.parquet", compression="zstd", index=False)

    g = p1m.set_index("ts").groupby(["equipment_id", "equipment"])
    p1h = g.resample("1h").agg({
        "active_kw": "mean", "peak_kw": "max", "energy_kwh": "sum", "power_factor": "mean",
        "reactive_kvar": "mean", "voltage_v": "mean", "current_a": "mean", "n_samples": "sum"}).reset_index()
    p1h = p1h.round({"active_kw": 3, "energy_kwh": 3, "power_factor": 2, "reactive_kvar": 3, "voltage_v": 2, "current_a": 2})
    p1h.to_parquet(out / "power_1h.parquet", compression="zstd", index=False)

    # 5초 표본: 2025-03-04 하루, 1분 값을 5초로 늘리고 짧은 흔들림을 더함
    day = p1m[(p1m.ts >= "2025-03-04") & (p1m.ts < "2025-03-05")]
    rows = []
    for k in range(12):
        d = day.copy()
        d["ts"] = d.ts + pd.Timedelta(seconds=5 * k)
        jitter = 1 + rng.normal(0, 0.04, len(d))
        for c in ("active_kw", "current_a", "reactive_kvar"):
            d[c] = (d[c] * jitter).round(3)
        rows.append(d)
    s5 = pd.concat(rows).drop(columns=["peak_kw", "energy_kwh", "n_samples"]).sort_values(["equipment_id", "ts"])
    s5.to_parquet(out / "power_5s_sample.parquet", compression="zstd", index=False)

    pd.DataFrame(anomalies).to_csv(out / "anomalies.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(EQUIPMENT, columns=["equipment_id", "equipment", "kind", "description"]).to_csv(
        out / "equipment.csv", index=False, encoding="utf-8-sig")

    # 생산량: 생산 설비의 가동 시간에 비례 (제품 단위 전기 원가 계산용)
    prod = []
    per_hour = {"PM-3": ("브래킷-A", 120), "2호기": ("커버-B", 55), "3호기": ("커버-B", 60),
                "4호기": ("하우징-C", 48), "6호기": ("하우징-C", 45)}
    daily = p1h.assign(date=p1h.ts.dt.date)
    for name, (product, rate) in per_hour.items():
        d = daily[daily.equipment == name].groupby("date").active_kw.apply(lambda x: (x > 5).sum())
        qty = (d * rate * rng.uniform(0.9, 1.05, len(d))).round().astype(int)
        prod.append(pd.DataFrame({"date": d.index, "equipment": name, "product": product,
                                  "run_hours": d.values, "quantity": qty.values}))
    pd.concat(prod).to_csv(out / "production_daily.csv", index=False, encoding="utf-8-sig")

    print(f"power_1min: {len(p1m):,} rows, power_1h: {len(p1h):,} rows, 5s sample: {len(s5):,} rows")
    print(f"anomalies: {len(anomalies)}, production rows: {sum(len(x) for x in prod):,}")


daily_flags_cold = None
if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data" / "power")
