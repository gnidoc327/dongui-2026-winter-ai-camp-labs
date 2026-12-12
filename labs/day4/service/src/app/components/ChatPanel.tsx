"use client";
// 화면 계층: AI 챗봇 (Vercel AI SDK, /api/chat 사용)
import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport } from "ai";
import { useState } from "react";

export default function ChatPanel() {
  const { messages, sendMessage, status, error } = useChat({
    transport: new DefaultChatTransport({ api: "/api/chat" }),
  });
  const [input, setInput] = useState("");
  // 오류가 난 뒤에도(status "error") 다시 물어볼 수 있게, 답을 받는 중일 때만 막는다
  const busy = status === "submitted" || status === "streaming";

  return (
    <section className="card chat">
      <h2>에너지 도우미 (AI)</h2>
      <div className="messages">
        {messages.length === 0 && <p className="muted">예: &quot;지난주 전기를 가장 많이 쓴 설비는?&quot;</p>}
        {messages.map((m) => (
          <div key={m.id} className={m.role === "user" ? "msg user" : "msg ai"}>
            {m.parts.map((p, i) => (p.type === "text" ? <span key={i}>{p.text}</span> : null))}
          </div>
        ))}
        {error && <p className="error">오류: {error.message}</p>}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (input.trim()) {
            sendMessage({ text: input });
            setInput("");
          }
        }}
      >
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="질문을 입력하세요" disabled={busy} />
        <button type="submit" disabled={busy}>보내기</button>
      </form>
    </section>
  );
}
