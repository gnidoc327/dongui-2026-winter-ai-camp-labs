# 작업 목록: 설비별 사용량 보기

- [ ] 1. `src/lib/power.ts`에 `listEquipment()`와 `equipmentSeries(start, end, equipment)` 추가
  - _요구사항: 1.2, 1.3, 2.1_
- [ ] 2. `src/app/api/usage/route.ts`에서 `equipment` 값 받기, 목록에 없으면 400, 응답에 `equipmentList` 추가
  - _요구사항: 1.3, 2.2_
- [ ] 3. `src/app/components/UsagePanel.tsx`에 드롭다운 추가, 기본값 "공장 전체"
  - _요구사항: 1.1, 1.4_
- [ ] 4. `npm run build`로 확인하고, 로컬에서 3호기·공장 전체를 번갈아 골라 보기
  - _요구사항: 전체_
