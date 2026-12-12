"use client";
// 화면 계층: 예측 모델(AWS Lambda) 호출 결과 (/api/predict 사용)
import { useState } from "react";

type ModelInfo = { test_mae_kw?: number; source?: string; trained_at?: string };
type Result = {
  prediction_kw?: number; actual_kw?: number | null; features?: Record<string, number>; model?: ModelInfo; error?: string;
};

export default function PredictPanel() {
  const [ts, setTs] = useState("2025-04-09T14:00");
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    try {
      const res = await fetch(`/api/predict?ts=${ts}`);
      const text = await res.text();
      try {
        setResult(JSON.parse(text));
      } catch {
        setResult({ error: `서버 응답 오류 (HTTP ${res.status}). /check 화면에서 어디가 문제인지 확인하세요.` });
      }
    } catch (e) {
      setResult({ error: `서버에 연결하지 못했습니다: ${String(e)}` });
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <h2>사용량 예측 (AWS Lambda 모델)</h2>
      <div className="row">
        <input type="datetime-local" value={ts} onChange={(e) => setTs(e.target.value)} />
        <button onClick={run} disabled={loading}>{loading ? "예측 중..." : "예측하기"}</button>
      </div>
      {result?.error && <p className="error">{result.error}</p>}
      {result?.prediction_kw !== undefined && (
        <p className="big">
          예측 <b>{result.prediction_kw} kW</b>
          {result.actual_kw != null && <> · 실제 <b>{result.actual_kw.toFixed(1)} kW</b></>}
        </p>
      )}
      {result?.features && <p className="muted">입력: {JSON.stringify(result.features)}</p>}
      {result?.model && (
        <p className="muted">
          모델: {result.model.source ?? "image"} · 4월 오차(MAE) {result.model.test_mae_kw} kW
          {result.model.trained_at && <> · 학습 {result.model.trained_at}</>}
        </p>
      )}
    </section>
  );
}
