"""증류 실습용: 질문 만들기와 스승(지휘자) 판단 저장.

    from common.distill import make_questions, load_or_label
    qs = make_questions()                       # [{question, template, category, split}]
    data = load_or_label(qs, teacher=team.route)  # labels.jsonl 이 있으면 그대로, 없으면 스승에게 물어 저장

학습 자료(labels.jsonl)는 미리 만들어 두었습니다. 지우면 다시 스승에게 묻습니다(로컬 모델로 수 분).
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Callable

LABELS = Path(__file__).resolve().parent.parent / "data" / "distill" / "labels.jsonl"
EXPERTS = ["사용량 분석가", "설비 진단가", "문서 담당"]

DATES = ["12월 3일", "12월 17일", "1월 8일", "1월 21일", "2월 5일", "2월 12일", "2월 26일",
         "3월 5일", "3월 12일", "3월 14일", "3월 25일", "4월 2일", "4월 16일", "4월 23일"]
PREFIXES = ["", "혹시 ", "급한데 ", "팀장님이 물어보시는데 ", "간단히 ", "확인 부탁해요. "]
EQUIPS = ["PM-3", "2호기", "3호기", "4호기", "6호기", "분쇄기(1)", "분쇄기(2)", "호이스트",
          "L-1전등", "예비건조기", "좌측분전반"]

# 범주마다 템플릿 5개: 앞 4개는 학습에 쓰고(본 유형), 마지막 1개는 평가에만 씀(처음 보는 유형)
TEMPLATES = {
    "사용량": [
        "{date} 공장 전체 전기요금이 얼마였어?",
        "{date}에 {equip}이 전기를 얼마나 썼어?",
        "{date} 사용량이 가장 많은 설비 세 개 알려 줘",
        "{date} 탄소배출량은 몇 kg이야?",
        "{date}에 {equip} 사용량이 지난주보다 늘었어 줄었어?",
    ],
    "진단": [
        "{date}에 {equip}에 이상 징후가 있었어?",
        "{date} {equip} 역률이 평소와 비교해 어땠어?",
        "{equip} 최근 2주 전력 추세가 이상하지 않아? {date} 기준으로",
        "{date}에 평소와 다르게 움직인 설비가 있어?",
        "{equip}이 {date}에 고장 날 조짐이 보였어?",
    ],
    "문서": [
        "겨울철 최대부하 시간대 단가가 얼마야?",
        "{equip} 점검은 어떤 순서로 해야 해?",
        "역률이 90% 아래로 떨어지면 요금이 어떻게 돼?",
        "피크 시간대 사용을 줄이는 방법을 알려 줘",
        "베어링 마모가 의심될 때 무엇을 해야 하는지 매뉴얼에 뭐라고 돼 있어?",
    ],
    "진단+문서": [
        "{date}에 {equip}이 이상했는데 원인과 조치 방법을 알려 줘",
        "{equip} 역률이 {date}에 떨어졌다면 무엇을 점검해야 해?",
        "{date} {equip} 상태가 안 좋아 보이는데 매뉴얼대로 어떻게 대응해?",
        "{equip}에 {date} 순간 과부하가 있었는지 보고 대처법도 알려 줘",
        "{date}에 {equip}이 평소와 달랐다면 규정상 어떤 조치를 해야 하는지 같이 정리해 줘",
    ],
    "사용량+진단": [
        "{date} {equip} 사용량과 이상 여부를 같이 봐 줘",
        "{date}에 요금이 많이 나왔는데 이상 있는 설비 때문이야?",
        "{equip}이 {date}에 전기를 많이 썼는데 고장 징후도 있어?",
        "{date} 공장 전체 사용량이랑 이상 설비를 한 번에 보고해 줘",
        "{equip}의 {date} 요금 변화와 설비 상태를 함께 분석해 줘",
    ],
}


def make_questions(per_template: int = 10, seed: int = 0) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for cat, temps in TEMPLATES.items():
        for ti, t in enumerate(temps):
            seen = set()
            for _ in range(per_template * 3):
                q = rng.choice(PREFIXES) + t.format(date=rng.choice(DATES), equip=rng.choice(EQUIPS))
                if q in seen:
                    continue
                seen.add(q)
                rows.append({"question": q, "template": f"{cat}#{ti}", "category": cat,
                             "split": "처음 보는 유형" if ti == len(temps) - 1 else "본 유형"})
                if len(seen) >= per_template:
                    break
    return rows


def load_or_label(questions: list[dict], teacher: Callable[[str], list[str]], path: Path = LABELS,
                  verbose: bool = True) -> list[dict]:
    """저장된 스승 판단을 읽고, 없는 질문만 스승에게 물어 추가 저장한다."""
    cache = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            cache[r["question"]] = r["experts"]
    todo = [q for q in questions if q["question"] not in cache]
    if todo:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            for i, q in enumerate(todo):
                experts = sorted(teacher(q["question"]))
                cache[q["question"]] = experts
                f.write(json.dumps({"question": q["question"], "experts": experts}, ensure_ascii=False) + "\n")
                if verbose and (i + 1) % 25 == 0:
                    print(f"  스승 판단 {i + 1}/{len(todo)}")
    return [{**q, "experts": cache[q["question"]]} for q in questions]
