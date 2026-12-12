# Kiro Specs 예시

4일차 미니 프로젝트용 예시 스펙입니다. "설비를 골라 사용량을 보는 드롭다운"을 만드는 요구사항 → 설계 → 작업 목록입니다.

쓰는 법:

1. `equipment-dropdown` 폴더를 내 서비스 폴더(예: `~/my-energy-service`)의 `.kiro/specs/` 아래에 복사합니다.

   ```bash
   cd ~/dongui-2026-winter-ai-camp-labs/labs/day4/specs-example
   mkdir -p ~/my-energy-service/.kiro/specs
   cp -r equipment-dropdown ~/my-energy-service/.kiro/specs/
   ```

2. Kiro IDE로 `~/my-energy-service`를 열면 Specs 패널에 나타납니다. `tasks.md`의 작업 옆 **Start task**를 눌러 하나씩 시킵니다.
3. 내 기능을 만들 때는 Kiro 채팅에서 **Spec** 모드로 "시간대별 요금을 보여 주는 /api/cost를 만들고 싶어"처럼 말하면 같은 세 파일을 만들어 줍니다. 만들어진 요구사항을 먼저 읽고 고친 뒤 다음 단계로 넘어가세요.

| 파일 | 내용 | 쓰는 말 |
|---|---|---|
| `requirements.md` | 무엇을, 왜 (사용자 이야기와 인수 조건) | EARS: `WHEN ... THE SYSTEM SHALL ...` |
| `design.md` | 어디를 어떻게 바꾸나 (3계층별 파일, API, 오류 처리) | |
| `tasks.md` | 작업 순서 (체크박스, 요구사항 번호 연결) | |
