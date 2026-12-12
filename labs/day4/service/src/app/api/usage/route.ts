// API 계층: GET /api/usage?start=2025-04-07&end=2025-04-14
import { getUsage } from "@/lib/power";

export async function GET(request: Request) {
  const url = new URL(request.url);
  const start = url.searchParams.get("start") ?? "2025-04-07";
  const end = url.searchParams.get("end") ?? "2025-04-14";
  try {
    return Response.json(await getUsage(start, end));
  } catch (e) {
    return Response.json(
      { error: "DB에 연결하지 못했습니다. DATABASE_URL 과 데이터 적재를 확인하세요.", detail: String(e) },
      { status: 500 },
    );
  }
}
