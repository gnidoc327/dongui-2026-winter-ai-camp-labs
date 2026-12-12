// API 계층: POST /api/chat  — 공장 데이터를 아는 AI 챗봇 (Vercel AI SDK)
// 키는 서버(이 파일)에서만 읽는다. 화면(브라우저) 코드에는 절대 넣지 않는다.
import { streamText, convertToModelMessages, createUIMessageStreamResponse, toUIMessageStream, type UIMessage } from "ai";
import { pickModel } from "@/lib/llm";
import { getUsage } from "@/lib/power";

export async function POST(request: Request) {
  const picked = pickModel();
  if ("error" in picked) return Response.json({ error: picked.error }, { status: 500 });

  const { messages }: { messages: UIMessage[] } = await request.json();
  // 원본 데이터 대신 집계한 숫자만 LLM에 준다
  let week;
  try {
    week = await getUsage("2025-04-07", "2025-04-14");
  } catch {
    return Response.json({ error: "DB에서 사용량을 읽지 못했습니다. /check 화면의 DB 칸을 먼저 확인하세요." }, { status: 500 });
  }
  const context = week.byEquipment.map((e) => `${e.equipment}: ${e.kwh}kWh, 평균 ${e.avg_kw}kW, 역률 ${e.power_factor}%`).join("\n");

  const result = streamText({
    model: picked.model,
    instructions:
      "당신은 공장 에너지 관리 도우미입니다. 항상 한국어로, 아래 데이터에 있는 숫자만 근거로 짧게 답하세요. " +
      "데이터에 없는 내용은 모른다고 답하세요.\n\n[2025-04-07 ~ 04-13 설비별 사용량]\n" + context,
    messages: await convertToModelMessages(messages),
  });
  return createUIMessageStreamResponse({ stream: toUIMessageStream({ stream: result.stream }) });
}
