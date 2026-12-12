// API 계층: POST /api/chat  — 공장 데이터를 아는 AI 챗봇 (Vercel AI SDK)
// 키는 서버(이 파일)에서만 읽는다. 화면(브라우저) 코드에는 절대 넣지 않는다.
import { streamText, convertToModelMessages, createUIMessageStreamResponse, toUIMessageStream, type UIMessage } from "ai";
import { createGoogleGenerativeAI } from "@ai-sdk/google";
import { createOpenAI } from "@ai-sdk/openai";
import { getUsage } from "@/lib/power";

function pickModel() {
  const provider = (process.env.LLM_PROVIDER ?? "gemini").toLowerCase();
  if (provider === "ollama") {
    // 로컬 개발 전용 (내 노트북의 Ollama). Vercel 배포에서는 쓸 수 없다.
    const ollama = createOpenAI({ baseURL: process.env.OLLAMA_BASE_URL ?? "http://localhost:11434/v1", apiKey: "ollama" });
    return { model: ollama.chat(process.env.OLLAMA_MODEL ?? "gemma3:4b") };
  }
  if (provider === "upstage") {
    const apiKey = process.env.UPSTAGE_API_KEY;
    if (!apiKey) return { error: "UPSTAGE_API_KEY 가 없습니다. https://console.upstage.ai/api-keys 에서 발급해 환경변수에 넣으세요." };
    const upstage = createOpenAI({ baseURL: "https://api.upstage.ai/v1", apiKey });
    return { model: upstage.chat(process.env.UPSTAGE_MODEL ?? "solar-mini-4-5") };
  }
  const apiKey = process.env.GOOGLE_GENERATIVE_AI_API_KEY;
  if (!apiKey) return { error: "GOOGLE_GENERATIVE_AI_API_KEY 가 없습니다. https://aistudio.google.com/apikey 에서 발급해 환경변수에 넣으세요." };
  const google = createGoogleGenerativeAI({ apiKey });
  return { model: google(process.env.GEMINI_MODEL ?? "gemini-3.5-flash-lite") };
}

export async function POST(request: Request) {
  const picked = pickModel();
  if ("error" in picked) return Response.json({ error: picked.error }, { status: 500 });

  const { messages }: { messages: UIMessage[] } = await request.json();
  // 원본 데이터 대신 집계한 숫자만 LLM에 준다
  const week = await getUsage("2025-04-07", "2025-04-14");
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
