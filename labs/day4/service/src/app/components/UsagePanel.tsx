"use client";
// 화면 계층: 공장 전체 시간별 전력 그래프 + 설비별 표 (/api/usage 사용)
import { useEffect, useState } from "react";

type Usage = {
  hourly: { ts: string; total_kw: number }[];
  byEquipment: { equipment: string; kwh: number; avg_kw: number; power_factor: number }[];
  error?: string;
};

export default function UsagePanel() {
  const [start, setStart] = useState("2025-04-07");
  const [end, setEnd] = useState("2025-04-14");
  const [data, setData] = useState<Usage | null>(null);

  useEffect(() => {
    fetch(`/api/usage?start=${start}&end=${end}`)
      .then(async (r) => {
        const text = await r.text();
        try {
          return JSON.parse(text) as Usage;
        } catch {
          return { hourly: [], byEquipment: [], error: `서버 응답 오류 (HTTP ${r.status}). /check 화면에서 어디가 문제인지 확인하세요.` };
        }
      })
      .catch((e) => ({ hourly: [], byEquipment: [], error: `서버에 연결하지 못했습니다: ${String(e)}` }))
      .then(setData);
  }, [start, end]);

  const dateInputs = (
    <>
      <label>시작 <input type="date" value={start} onChange={(e) => setStart(e.target.value)} /></label>
      <label>끝 <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} /></label>
    </>
  );
  if (!data) return <section className="card">불러오는 중...</section>;
  // 오류여도 날짜 칸은 남겨 둔다 (날짜를 지웠다가 다시 고를 수 있게)
  if (data.error) return <section className="card"><div className="row">{dateInputs}</div><p className="error">{data.error}</p></section>;

  // 간단한 선 그래프 (SVG). 차트 라이브러리 없이 그린다.
  const W = 720, H = 200;
  const max = Math.max(...data.hourly.map((p) => p.total_kw), 1);
  const points = data.hourly
    .map((p, i) => `${(i / Math.max(data.hourly.length - 1, 1)) * W},${H - (p.total_kw / max) * H}`)
    .join(" ");
  const totalKwh = data.byEquipment.reduce((s, e) => s + e.kwh, 0);

  return (
    <section className="card">
      <h2>공장 전체 전력 (1시간 평균, kW)</h2>
      <div className="row">
        {dateInputs}
        <span className="muted">총 사용량 {totalKwh.toLocaleString()} kWh · 최대 {max.toFixed(1)} kW</span>
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="chart" preserveAspectRatio="none">
        <polyline points={points} fill="none" stroke="currentColor" strokeWidth="1.5" />
      </svg>
      <table>
        <thead><tr><th>설비</th><th>사용량(kWh)</th><th>평균(kW)</th><th>역률(%)</th></tr></thead>
        <tbody>
          {data.byEquipment.map((e) => (
            <tr key={e.equipment}>
              <td>{e.equipment}</td><td>{e.kwh.toLocaleString()}</td><td>{e.avg_kw}</td>
              <td className={e.power_factor < 80 ? "warn" : ""}>{e.power_factor}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
