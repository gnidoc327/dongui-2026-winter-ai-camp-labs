"""수업용 전력 데이터(1시간 단위)를 PostgreSQL에 넣는다. 로컬(docker compose)과 Neon 모두 같은 명령.

    # labs 폴더에서
    uv run python day4/db/load_to_postgres.py
    # Neon 등 다른 DB: --ask 를 붙이면 주소를 물어본다 (화면·명령 기록에 남지 않음)
    uv run python day4/db/load_to_postgres.py --ask

DATABASE_URL 이 없으면 로컬 기본값(docker compose 의 postgres)을 쓴다.
같은 데이터를 다시 넣으면 기존 행을 지우고 새로 넣는다.
"""
import os
import sys
from pathlib import Path

import pandas as pd
import psycopg

HERE = Path(__file__).resolve().parent
LABS = HERE.parent.parent
sys.path.insert(0, str(LABS))
from common.data import load_equipment, load_power  # noqa: E402

URL = os.environ.get("DATABASE_URL", "postgresql://app:app@localhost:5432/factory")
if "--ask" in sys.argv:
    import getpass
    URL = getpass.getpass("DATABASE_URL 붙여 넣기 (화면에 안 보임) 후 Enter: ").strip().strip('"').strip("'")
    if not URL.startswith("postgres"):
        sys.exit("❌ 주소가 비었거나 postgresql:// 로 시작하지 않습니다. Vercel 의 DATABASE_URL 값을 다시 복사해 붙여 넣으세요.")
COLS = ["equipment_id", "ts", "active_kw", "peak_kw", "energy_kwh", "power_factor",
        "reactive_kvar", "voltage_v", "current_a"]


def main() -> None:
    eq = load_equipment()
    h = load_power("1h")[COLS]
    h = h.astype(object).where(pd.notna(h), None)  # NaN(센서 끊김) → NULL
    print(f"DB: {URL.split('@')[-1]}  /  {len(h):,}행 넣는 중...")
    try:
        conn = psycopg.connect(URL, connect_timeout=10)
    except psycopg.Error as e:  # 메시지에 비밀번호 조각이 섞일 수 있어 형식 오류는 내용을 찍지 않음
        if not isinstance(e, psycopg.OperationalError):
            sys.exit("❌ DB 주소 형식이 올바르지 않습니다.\n→ Neon 화면의 주소(postgresql://...)를 처음부터 끝까지 다시 복사해 --ask 로 붙여 넣기")
        where = "Neon 주소를 끝까지 정확히 복사했는지" if "localhost" not in URL else \
                "labs 폴더에서 (cd day4 && docker compose up -d --wait) 로 postgres 가 켜져(healthy) 있는지"
        sys.exit(f"❌ DB에 연결하지 못했습니다: {str(e).strip().splitlines()[0][:150]}\n→ {where} 확인 후 다시")
    with conn, conn.cursor() as cur:
        cur.execute((HERE / "schema.sql").read_text(encoding="utf-8"))
        cur.execute("TRUNCATE power_hourly, equipment")
        with cur.copy("COPY equipment (equipment_id, equipment, kind, description) FROM STDIN") as cp:
            for r in eq.itertuples(index=False):
                cp.write_row(tuple(r))
        with cur.copy(f"COPY power_hourly ({', '.join(COLS)}) FROM STDIN") as cp:
            for r in h.itertuples(index=False):
                cp.write_row(tuple(r))
        cur.execute("SELECT count(*), min(ts), max(ts) FROM power_hourly")
        n, a, b = cur.fetchone()
    print(f"완료: {n:,}행 ({a} ~ {b})")


if __name__ == "__main__":
    main()
