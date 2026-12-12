// 데이터 계층: PostgreSQL 연결 (로컬은 docker compose, 배포는 Neon)
import { Pool } from "pg";

const url = process.env.DATABASE_URL ?? "postgresql://app:app@localhost:5432/factory";

// 개발 서버가 파일을 다시 불러와도 연결을 하나만 쓰도록 전역에 보관
const g = globalThis as unknown as { pgPool?: Pool };
export const pool = g.pgPool ?? new Pool({ connectionString: url, max: 5 });
if (process.env.NODE_ENV !== "production") g.pgPool = pool;
