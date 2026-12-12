// LLM 고르기: 환경변수 LLM_PROVIDER 로 gemini(기본) | upstage | ollama. 챗봇(/api/chat)과 검사(/api/check)가 같이 쓴다.
// 키는 서버에서만 읽는다. 화면(브라우저) 코드에는 절대 넣지 않는다.
import { createGoogleGenerativeAI } from "@ai-sdk/google";
import { createOpenAI } from "@ai-sdk/openai";

export function pickModel() {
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
