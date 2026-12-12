// API 계층: GET /api/predict?ts=2025-04-09T14:00
// DB에서 피처를 만들어 AWS Lambda(예측 모델)에 보내고, 실제값과 함께 돌려준다.
import { getFeatures } from "@/lib/power";

export async function GET(request: Request) {
  const ts = new URL(request.url).searchParams.get("ts") ?? "2025-04-09T14:00";
  const predictUrl = process.env.PREDICT_URL;
  if (!predictUrl) {
    return Response.json(
      { error: "PREDICT_URL 이 설정되지 않았습니다. Lambda 함수 URL 을 .env.local(로컬) 또는 Vercel 환경변수에 넣으세요." },
      { status: 503 },
    );
  }
  try {
    const { features, actual } = await getFeatures(ts);
    if (Object.values(features).some((v) => v === null)) {
      return Response.json({ error: `${ts} 의 앞쪽 데이터가 부족해 예측할 수 없습니다 (최소 1주 전 데이터 필요).` }, { status: 400 });
    }
    const res = await fetch(predictUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(features),
    });
    const body = await res.json();
    if (!res.ok) return Response.json({ error: "예측 서버 오류", detail: body }, { status: 502 });
    return Response.json({ ts, features, prediction_kw: body.predictions[0], actual_kw: actual, model: body.model });
  } catch (e) {
    return Response.json({ error: "예측 서버(Lambda)에 연결하지 못했습니다.", detail: String(e) }, { status: 502 });
  }
}
