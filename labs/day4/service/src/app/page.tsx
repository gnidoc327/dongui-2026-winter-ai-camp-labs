// 첫 화면: 화면 계층(이 파일과 components/) → API 계층(app/api/) → 데이터 계층(Postgres, Lambda, LLM)
import Link from "next/link";
import UsagePanel from "./components/UsagePanel";
import PredictPanel from "./components/PredictPanel";
import ChatPanel from "./components/ChatPanel";

export default function Home() {
  return (
    <main>
      <header>
        <h1>공장 에너지 대시보드</h1>
        <p className="muted">동의대 동계 AI 교육 · 4일차 3계층 서비스 템플릿 · <Link href="/check">배포 검사</Link></p>
      </header>
      <div className="grid">
        <div>
          <UsagePanel />
          <PredictPanel />
        </div>
        <ChatPanel />
      </div>
    </main>
  );
}
