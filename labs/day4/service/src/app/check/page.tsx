"use client";
// 화면 계층: 배포 검사 화면 (/check). /api/check 결과를 계층별로 보여 주고, 안 된 곳의 고치는 법을 알려 준다.
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

type Check = { id: string; layer: string; title: string; status: "ok" | "warn" | "fail" | "skip"; detail: string; hint?: string };
type Result = { where: string; checkedAt: string; summary: Record<string, number>; checks: Check[] };

const ICON = { ok: "✅", warn: "⚠️", fail: "❌", skip: "⏭️" };

export default function CheckPage() {
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback((llm: boolean) =>
    fetch(`/api/check${llm ? "?llm=1" : ""}`, { cache: "no-store" })
      .then((res) => res.json())
      .then((r: Result) => { setResult(r); setError(""); })
      .catch((e) => setError(`검사 API 를 부르지 못했습니다: ${e}`))
      .finally(() => setLoading(false)), []);

  function run(llm: boolean) {
    setLoading(true);
    load(llm);
  }

  useEffect(() => { load(false); }, [load]);   // 처음 열면 한 번 검사

  const firstFail = result?.checks.find((c) => c.status === "fail");

  return (
    <main>
      <header>
        <h1>배포 검사</h1>
        <p className="muted"><Link href="/">← 대시보드</Link> · 설정 → 데이터 → 모델 → LLM 순서로 확인합니다. 키 값은 보여 주지 않습니다.</p>
      </header>
      <section className="card">
        <div className="row">
          <button onClick={() => run(false)} disabled={loading}>{loading ? "검사 중..." : "다시 검사"}</button>
          <button onClick={() => run(true)} disabled={loading}>LLM까지 검사</button>
          {result && (
            <span className="muted">
              {result.where} · ✅ {result.summary.ok} ⚠️ {result.summary.warn} ❌ {result.summary.fail} ⏭️ {result.summary.skip}
            </span>
          )}
        </div>
        {error && <p className="error">{error}</p>}
        {result && (
          <p className={firstFail ? "error" : "big"}>
            {firstFail ? `❌ ${firstFail.id} ${firstFail.title} 부터 고치세요` : "✅ 모두 통과 (⏭️ 는 건너뛴 항목)"}
          </p>
        )}
        {result && (
          <table>
            <thead><tr><th></th><th>번호</th><th>계층</th><th>항목</th><th>결과 / 고치는 법</th></tr></thead>
            <tbody>
              {result.checks.map((c) => (
                <tr key={c.id}>
                  <td>{ICON[c.status]}</td>
                  <td>{c.id}</td>
                  <td>{c.layer}</td>
                  <td>{c.title}</td>
                  <td>
                    {c.detail}
                    {c.hint && (c.status === "fail" || c.status === "warn") && <div className="warn">→ {c.hint}</div>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </main>
  );
}
