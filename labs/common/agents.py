"""에이전트 = LLM + 도구 + 반복.  3일차 멀티에이전트·증류 실습에서 함께 씁니다.

    from common.agents import make_specialists, Orchestrator
    experts = make_specialists()                 # 사용량 분석가(예측 포함), 설비 진단가(이상탐지), 문서 담당(검색)
    boss = Orchestrator(experts)
    boss.route("3월 12일에 분쇄기(1)이 이상했어?")   # 누구에게 보낼지 (JSON)
    boss.ask("3월 12일에 분쇄기(1)이 이상했어?")     # 전문가들에게 시키고 합친 리포트

도구 호출은 JSON 형식({"tool": ..., "args": ...})으로 주고받는 방식이라
Gemini, Upstage, 작은 로컬 모델(Ollama) 어디서나 같은 코드로 돕니다.
"""
from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable

import pandas as pd

from common.data import load_power
from common.llm import chat, chat_json
from common.tariff import add_cost


DATE_HINT = "데이터 기간은 2024-12-01 ~ 2025-04-29 입니다. 연도가 없는 날짜는 12월이면 2024년, 1~4월이면 2025년으로 보고 YYYY-MM-DD 로 씁니다."

# ───────────────────────── 데이터 (한 번만 읽기) ─────────────────────────
@lru_cache(maxsize=1)
def _hourly() -> pd.DataFrame:
    h = add_cost(load_power("1h"))
    h["date"] = h.ts.dt.strftime("%Y-%m-%d")
    h["dow"], h["hour"] = h.ts.dt.day_of_week, h.ts.dt.hour
    g = h.groupby(["equipment", "dow", "hour"])
    h["normal_kw"] = g.active_kw.transform("median")
    h["spread_kw"] = g.active_kw.transform("std").clip(lower=0.3)
    h["normal_pf"] = g.power_factor.transform("median")
    return h


def equipment_names() -> list[str]:
    return sorted(_hourly().equipment.unique())


def _check_equipment(equipment: str) -> None:
    if equipment not in equipment_names():
        raise ValueError(f"설비 이름 '{equipment}'가 없습니다. 다음 중 하나: {equipment_names()}")


def _day(day: str) -> pd.DataFrame:
    d = _hourly()
    d = d[d.date == day]
    if d.empty:
        raise ValueError(f"{day} 데이터가 없습니다. {DATE_HINT}")
    if d.hour.nunique() < 20:   # 데이터 마지막 날(4/30)처럼 몇 시간만 있는 날은 하루치로 보면 틀림
        raise ValueError(f"{day} 는 데이터가 {d.hour.nunique()}시간뿐이라 하루치로 볼 수 없습니다. {DATE_HINT}")
    return d


# ───────────────────────── 도구: 사용량 분석가 ─────────────────────────
def get_usage(day: str, equipment: str = "") -> dict:
    """특정 날짜의 사용량(kWh)·요금(원)·탄소(kg). equipment를 비우면 공장 전체."""
    d = _day(day)
    if equipment:
        _check_equipment(equipment)
        d = d[d.equipment == equipment]
    return {"kwh": round(d.energy_kwh.sum(), 1), "cost_krw": int(d.cost_krw.sum()), "co2_kg": round(d.co2_kg.sum(), 1)}


def get_top_equipment(day: str, n: int = 3) -> list:
    """그날 사용량이 많은 설비 n개와 요금."""
    d = _day(day)
    top = d.groupby("equipment")[["energy_kwh", "cost_krw"]].sum().nlargest(int(n), "energy_kwh").round(0)
    return top.reset_index().to_dict("records")


def compare_last_week(day: str, equipment: str = "") -> dict:
    """그날 사용량을 지난주 같은 요일과 비교(%). equipment를 비우면 공장 전체."""
    prev = (pd.Timestamp(day) - pd.Timedelta(days=7)).strftime("%Y-%m-%d")
    a, b = get_usage(day, equipment)["kwh"], get_usage(prev, equipment)["kwh"]
    return {"오늘_kwh": a, "지난주_kwh": b, "변화율_%": round((a / b - 1) * 100, 1) if b else None}


def get_cost_by_load_type(day: str) -> dict:
    """그날 요금을 경부하·중간부하·최대부하로 나눈 값(원)."""
    d = _day(day)
    return {k: int(v) for k, v in d.groupby("load_type").cost_krw.sum().items()}


def forecast_usage(day: str, equipment: str = "") -> dict:
    """그날 하루 사용량(kWh)을 예측. 그날 이전 4주의 같은 요일·시각 평균으로 계산하고(미래 데이터는 쓰지 않음), 실제값이 있으면 오차도 준다. equipment를 비우면 공장 전체."""
    h = _hourly()
    t = pd.Timestamp(day)
    if equipment:
        _check_equipment(equipment)
        h = h[h.equipment == equipment]
    past = h[(h.ts < t) & (h.ts >= t - pd.Timedelta(days=28)) & (h.dow == t.day_of_week)]
    if past.date.nunique() < 2:
        raise ValueError(f"{day} 이전 4주 데이터가 부족합니다. {DATE_HINT}")
    pred = past.groupby(["date", "hour"]).energy_kwh.sum().groupby("hour").mean().sum()
    today = h[h.date == day]
    actual = today.energy_kwh.sum() if today.hour.nunique() >= 20 else 0   # 몇 시간만 있는 날(4/30)은 실제값 비교 안 함
    out = {"예측_kwh": round(float(pred), 1), "방법": f"이전 {past.date.nunique()}주 같은 요일 평균"}
    if actual > 0:
        out.update(실제_kwh=round(float(actual), 1), 오차_퍼센트=round(float(pred / actual - 1) * 100, 1))
    return out


# ───────────────────────── 도구: 설비 진단가 ─────────────────────────
def find_anomalies(day: str, equipment: str = "", threshold: float = 3.0) -> list:
    """그날 평소(같은 요일·시각)보다 크게 벗어난 시간을 설비별로. 전력(z-점수)과 역률 하락을 함께 본다. equipment를 주면 그 설비만."""
    d = _day(day).copy()
    if equipment:
        _check_equipment(equipment)
        d = d[d.equipment == equipment]
    threshold = min(float(threshold), 4.0)   # 같은 요일·시각 표본이 20개 남짓이라 z가 4.7을 넘기 어려움 → 너무 크면 늘 "이상 없음"
    d["z"] = (d.active_kw - d.normal_kw) / d.spread_kw
    d["pf_drop"] = d.normal_pf - d.power_factor
    flag = (d.z.abs() > threshold) | (d.pf_drop > 10)
    out = (d[flag].groupby("equipment")
           .agg(시간수=("hour", "count"), 최대z=("z", lambda s: round(s.abs().max(), 1)),
                최대역률하락=("pf_drop", lambda s: round(s.max(), 1)))
           .reset_index())
    return out.to_dict("records")


def get_power_factor(day: str, equipment: str) -> dict:
    """특정 설비의 그날 평균 역률(%)과 평소(같은 요일·시각) 역률."""
    _check_equipment(equipment)
    d = _day(day)
    d = d[d.equipment == equipment]
    return {"오늘_역률": round(d.power_factor.mean(), 1), "평소_역률": round(d.normal_pf.mean(), 1)}


def get_trend(equipment: str, end_day: str, days: int = 14) -> dict:
    """설비의 최근 며칠간 일평균 전력(kW) 추세. 서서히 늘어나는지(마모 등) 볼 때."""
    _check_equipment(equipment)
    h = _hourly()
    end = pd.Timestamp(end_day) + pd.Timedelta(days=1)
    d = h[(h.equipment == equipment) & (h.ts >= end - pd.Timedelta(days=int(days))) & (h.ts < end)]
    daily = d.groupby("date").active_kw.mean().round(2)
    # 쉬는 날(주말·공휴일)이 앞뒤 한쪽에 몰리면 마모가 아니라 달력 때문에 변화율이 커진다 → 일하는 날만 비교
    # 공휴일 목록 없이: 월~금 중 공장 전체가 평소의 절반도 안 쓴 날을 쉬는 날로 본다
    total = h[(h.ts >= end - pd.Timedelta(days=int(days))) & (h.ts < end)].groupby("date").active_kw.sum()
    workday = (pd.to_datetime(total.index).day_of_week < 5) & (total > total.median() * 0.5)
    work = daily[daily.index.isin(total.index[workday])]
    if len(work) < 2:
        raise ValueError(f"{end_day} 앞 {days}일에 비교할 일하는 날이 부족합니다. {DATE_HINT}")
    first, last = work.iloc[: len(work) // 2].mean(), work.iloc[len(work) // 2:].mean()
    return {"일평균_kW": daily.to_dict(), "비교한_날": f"일하는 날 {len(work)}일 (주말·쉬는 날 뺌)",
            "앞쪽평균": round(first, 2), "뒤쪽평균": round(last, 2),
            "변화율_%": round((last / first - 1) * 100, 1) if first else None}


# ───────────────────────── 도구: 문서 담당 ─────────────────────────
def search_docs(query: str, k: int = 3) -> list:
    """공장 문서(요금 규정, 설비 매뉴얼, 절감 가이드, 역률 지침)에서 질문과 관련된 부분 찾기."""
    from common.embed import embed
    from common.vectordb import connect, search

    with connect() as conn:
        hits = search(conn, embed(query)[0], int(k))
    return [{"출처": f"{h['source']} · {h['title']}", "내용": h["text"][:500]} for h in hits]


# ───────────────────────── 에이전트 ─────────────────────────
def describe_tools(tools: dict[str, Callable]) -> str:
    lines = []
    for name, f in tools.items():
        params = ", ".join(f"{p.name}" + ("" if p.default is inspect._empty else f"={p.default!r}")
                           for p in inspect.signature(f).parameters.values())
        lines.append(f"- {name}({params}): {inspect.getdoc(f)}")
    return "\n".join(lines)



def _ask_json(prompt: str, **kwargs):
    """chat_json + 작은 모델이 형식을 어겨도 멈추지 않게: 실패하면 {}, [{...}] 처럼 싸서 주면 꺼내 쓴다."""
    try:
        out = chat_json(prompt, **kwargs)
    except ValueError:
        return {}
    if isinstance(out, list) and len(out) == 1 and isinstance(out[0], dict):
        return out[0]
    return out

@dataclass
class Agent:
    name: str
    role: str
    tools: dict[str, Callable]
    provider: str | None = None
    log: list = field(default_factory=list)

    def run(self, question: str, max_steps: int = 4, verbose: bool = True) -> str:
        """도구를 골라 쓰고(반복) 최종 답을 낸다."""
        self.log = []
        for step in range(max_steps):
            decision = _ask_json(
                f"""당신은 '{self.name}'입니다. {self.role}
{DATE_HINT}
쓸 수 있는 도구:
{describe_tools(self.tools)}

질문: {question}
지금까지 얻은 결과: {json.dumps(self.log, ensure_ascii=False, default=str)}

도구가 더 필요하면 {{"tool": "도구이름", "args": {{...}}}},
충분하면 {{"answer": "최종 답(한국어, 세 문장 이내)"}} 형식으로만 답하세요.
규칙: 숫자는 '지금까지 얻은 결과'에 있는 것만 씁니다. 없는 숫자는 지어내지 말고 도구로 확인하세요.""",
                provider=self.provider)
            if isinstance(decision, dict) and "answer" in decision:
                if not any("tool" in x for x in self.log):  # 도구 없이 답하면 숫자를 지어내기 쉬움 → 한 번은 도구를 쓰게 함
                    self.log.append({"알림": "아직 도구를 하나도 쓰지 않았습니다. 먼저 도구로 사실을 확인하세요."})
                    continue
                return str(decision["answer"])
            name = decision.get("tool") if isinstance(decision, dict) else None
            args = decision.get("args", {}) if isinstance(decision, dict) else {}
            if verbose:
                print(f"  [{self.name}] 🔧 {step + 1}단계: {name}({args})")
            try:
                out = self.tools[name](**args)
            except Exception as e:  # 이름·인자를 틀리면 오류를 알려 주고 다시 고르게 한다
                out = f"오류: {e}"
            self.log.append({"tool": name, "args": args, "result": out})
        return "단계 제한 안에 답을 만들지 못했습니다. 얻은 결과: " + json.dumps(self.log, ensure_ascii=False, default=str)[:600]


def make_specialists(provider: str | None = None) -> dict[str, Agent]:
    return {
        "사용량 분석가": Agent("사용량 분석가", "공장 전력 사용량, 전기요금, 탄소배출을 숫자로 분석하고, 하루 사용량을 예측합니다.",
                          {f.__name__: f for f in (get_usage, get_top_equipment, compare_last_week, get_cost_by_load_type,
                                                    forecast_usage)},
                          provider),
        "설비 진단가": Agent("설비 진단가", "설비가 평소와 다르게 움직였는지(이상, 역률 저하, 마모 추세) 진단합니다.",
                         {f.__name__: f for f in (find_anomalies, get_power_factor, get_trend)}, provider),
        "문서 담당": Agent("문서 담당", "공장 문서(요금 규정, 설비 매뉴얼, 절감 가이드, 역률 지침)에서 근거와 조치 방법을 찾습니다.",
                       {f.__name__: f for f in (search_docs,)}, provider),
    }


EXPERT_GUIDE = {
    "사용량 분석가": "사용량(kWh), 요금, 탄소, 설비별 순위, 지난주 대비 증감, 사용량 예측",
    "설비 진단가": "이상 징후, 고장, 역률 저하, 마모 추세, 평소와 다른 움직임",
    "문서 담당": "규정·매뉴얼·지침 내용, 단가, 점검·조치 방법, '어떻게 해야 하나'",
}


@dataclass
class Orchestrator:
    experts: dict[str, Agent]
    provider: str | None = None

    def route(self, question: str) -> list[str]:
        """질문을 보고 필요한 전문가 이름 목록을 고른다 (지휘자의 판단 — 3-6에서 증류할 대상)."""
        guide = "\n".join(f"- {k}: {v}" for k, v in EXPERT_GUIDE.items())
        out = _ask_json(
            f"""당신은 공장 에너지 팀의 지휘자입니다. 질문에 답하는 데 필요한 전문가를 1~3명 고르세요.
전문가:
{guide}

질문: {question}
형식: {{"experts": ["전문가 이름", ...]}}""", provider=self.provider)
        names = out.get("experts", []) if isinstance(out, dict) else out
        if isinstance(names, str):     # "설비 진단가" 처럼 글자 하나로 준 경우
            names = [names]
        if not isinstance(names, list):
            names = []
        picked = [n for n in names if isinstance(n, str) and n in self.experts]
        return picked or ["사용량 분석가"]

    def ask(self, question: str, verbose: bool = True) -> dict:
        chosen = self.route(question)
        if verbose:
            print(f"🧭 지휘자: {chosen}에게 보냄")
        answers = {name: self.experts[name].run(question, verbose=verbose) for name in chosen}
        report = chat(
            f"""질문: {question}
전문가들의 답:
{json.dumps(answers, ensure_ascii=False, indent=1)}

위 답만 근거로, 공장 관리자에게 보낼 짧은 리포트를 쓰세요.
형식: 한 줄 결론 → 근거(전문가별 한 줄) → 해야 할 일 1~3개. 숫자는 전문가 답에 있는 것만 쓰세요.""",
            max_tokens=700, provider=self.provider)
        return {"experts": chosen, "answers": answers, "report": report}
