-- 공장 전력 서비스 DB (로컬: docker compose 의 postgres / 배포: Neon)
CREATE TABLE IF NOT EXISTS equipment (
    equipment_id INTEGER PRIMARY KEY,
    equipment    TEXT NOT NULL,
    kind         TEXT,
    description  TEXT
);

-- 설비별 1시간 단위 전력 (labs/data/power/power_1h.parquet)
CREATE TABLE IF NOT EXISTS power_hourly (
    equipment_id  INTEGER NOT NULL REFERENCES equipment(equipment_id),
    ts            TIMESTAMP NOT NULL,          -- 현지 시각(KST)
    active_kw     REAL,
    peak_kw       REAL,
    energy_kwh    REAL,
    power_factor  REAL,                        -- %
    reactive_kvar REAL,
    voltage_v     REAL,
    current_a     REAL,
    PRIMARY KEY (equipment_id, ts)
);
CREATE INDEX IF NOT EXISTS power_hourly_ts ON power_hourly (ts);

-- 화면에서 쓰는 공장 전체 합계
CREATE OR REPLACE VIEW factory_hourly AS
SELECT ts, SUM(active_kw) AS total_kw, SUM(energy_kwh) AS total_kwh
FROM power_hourly GROUP BY ts;
