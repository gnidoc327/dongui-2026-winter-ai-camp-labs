# 설계: 설비별 사용량 보기

## 바뀌는 곳 (3계층)

| 계층 | 파일 | 바꾸는 것 |
|---|---|---|
| 화면 | `src/app/components/UsagePanel.tsx` | 그래프 위에 `<select>` 추가. 고른 값으로 `/api/usage?equipment=...` 호출 |
| API | `src/app/api/usage/route.ts` | `equipment` 쿼리 값 받기. 목록에 없으면 400 |
| 데이터 | `src/lib/power.ts` | 설비 목록 함수 `listEquipment()`, 설비 하나의 시간별 kW 함수 `equipmentSeries()` 추가 (`power_hourly` + `equipment` 테이블) |

## API

- `GET /api/usage?start=2025-04-07&end=2025-04-14` — 지금과 같음 (공장 전체)
- `GET /api/usage?start=...&end=...&equipment=3호기` — `hourly`가 그 설비의 시간별 kW로 바뀜
- 응답에 `equipmentList: string[]` 추가 (드롭다운용)

## 오류 처리

- 설비 이름은 DB의 목록과 비교해 확인한다 (SQL에 그대로 붙이지 않고 `$1` 자리표시자 사용)
- DB 연결 실패는 지금처럼 "DB에 연결하지 못했습니다"

## 확인 방법

- `npm run build` 통과
- 로컬에서 3호기 선택 → 2025-02-10~15 구간을 넣었을 때 그래프가 그려짐
