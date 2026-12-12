// 터미널에서 배포 검사: /api/check 를 불러 결과를 보여 준다. 하나라도 ❌ 이면 실패(종료 코드 1).
//   npm run check                                   로컬 (npm run dev 를 켠 상태에서)
//   npm run check -- https://내-프로젝트.vercel.app   Vercel
//   npm run check -- https://내-프로젝트.vercel.app --llm   LLM 까지
const args = process.argv.slice(2);
// 주소는 https:// 없이 붙여도 되고(my-app.vercel.app), /check 같은 뒤쪽 경로가 붙어 있어도 된다
const addr = args.find((a) => !a.startsWith("--"));
const base = addr ? new URL(/^https?:\/\//.test(addr) ? addr : `https://${addr}`).origin : "http://localhost:3000";
const llm = args.includes("--llm");
const ICON = { ok: "✅", warn: "⚠️ ", fail: "❌", skip: "⏭️ " };

let res;
try {
  res = await fetch(`${base}/api/check${llm ? "?llm=1" : ""}`, { signal: AbortSignal.timeout(90000) });
} catch (e) {
  console.log(`❌ ${base} 에 연결하지 못했습니다 (${e.cause?.code ?? e.message})`);
  console.log(base.includes("localhost") ? "     → 다른 터미널에서 npm run dev 가 켜져 있는지" : "     → 주소를 확인하세요 (Vercel 프로젝트의 Domains)");
  process.exit(1);
}
if (res.status === 401 || res.status === 403) {
  console.log(`❌ HTTP ${res.status}: Vercel 로그인 화면이 막고 있습니다`);
  console.log("     → 미리보기 주소(...-git-...vercel.app) 대신 Production 주소(프로젝트이름.vercel.app)로 검사");
  process.exit(1);
}
if (res.status === 404) {
  console.log("❌ HTTP 404: /api/check 가 없습니다 → 최신 코드를 GitHub 에 올렸는지(git push), Vercel 배포가 끝났는지 확인");
  process.exit(1);
}
const raw = await res.text();
let r;
try {
  r = JSON.parse(raw);
} catch {
  console.log(`❌ HTTP ${res.status}: 검사 결과가 아닌 응답이 왔습니다 (서버가 죽었거나 빌드 오류)`);
  console.log(`     ${raw.replace(/\s+/g, " ").slice(0, 200)}`);
  console.log(base.includes("localhost") ? "     → npm run dev 터미널의 빨간 오류를 확인" : "     → Vercel 프로젝트 → Deployments → 최신 배포의 Logs 확인");
  process.exit(1);
}
console.log(`[검사 대상] ${r.where} · ${base}\n`);
for (const c of r.checks) {
  console.log(`${ICON[c.status]} ${c.id} ${c.layer} · ${c.title} — ${c.detail}`);
  if (c.hint && (c.status === "fail" || c.status === "warn")) console.log(`     → 고치는 법: ${c.hint}`);
}
const s = r.summary;
console.log(`\n✅ ${s.ok}  ⚠️  ${s.warn}  ❌ ${s.fail}  ⏭️  ${s.skip}`);
const first = r.checks.find((c) => c.status === "fail");
if (first) {
  console.log(`처음 ❌ 난 ${first.id} ${first.title} 부터 고치세요.`);
  process.exit(1);
}
console.log(llm ? "모두 통과" : "모두 통과 (LLM 까지 보려면 --llm)");
