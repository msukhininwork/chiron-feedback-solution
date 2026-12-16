#!/usr/bin/env python3
"""Детерміновані правила v2: аналіз агента (JSON) + профіль викладача -> рішення.

Використання: python3 engine/decide.py results/<ID>.json [...]   (дописує поле "decision")

LLM оцінює (цитати, дельти, ясність, покриття текстом), код вирішує. Зміни v2:
  * покриття: якщо все, що просить викладач, уже є в завданні -> не Хірону, а відповідь викладачу «ось де» (clarify);
  * ризик з градаціями: Δ = -1 (послаблює) дає жовту зону, -2 на вето-принципі -> червона;
  * здійсненність захисту з профілю рахується кодом і стає обмеженням для Хірона;
  * поріг-близькі випадки позначаються borderline -> для них робиться 3 незалежні прогони.
"""
import json, sys, pathlib, re

PRINCIPLES = ["open_question", "reproducible", "held_out", "ai_work", "diverse_solutions"]
VETO_PRINCIPLES = {"held_out", "open_question"}   # перевірка на нових даних і змістовний вибір студента
CLARITY_MIN = 0.5        # нижче — запит незрозумілий
VETO_DELTA = -2          # Δ ≤ -2 для вето-принципу = правка прибирає принцип
RISK_YELLOW = 0.01       # будь-яке послаблення -> жовте, прийняти лише з умовою «зберегти»
RISK_MAX = 2.5           # зважена сума втрат, вище якої правку не приймаємо
BORDER = {"clarity": 0.15, "risk": 0.75}   # відстань до порогу, в межах якої рішення нестійке

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_profile(case_id):
    """Портфоліо викладача (portfolios/<курс>.json) -> плаский профіль для правил."""
    course = case_id.split("-")[0]
    p = ROOT / "portfolios" / f"{course}.json"
    prof = {"weights": {k: 1.0 for k in PRINCIPLES}}
    if not p.exists():
        return prof
    port = json.loads(p.read_text())
    c = port["course"]
    prof["weights"].update(port["preferences"]["chiron_principle_weights"])
    prof["students"] = c["students"]
    prof["defense"] = {"sessions": c["defense"]["sessions_per_week"], "minutes_per_session": c["defense"]["minutes_per_session"]}
    return prof


def feasibility(case, prof):
    """Чи вміщується захист, який вимагає пропозиція (після правок), у пари з профілю."""
    f = case.get("feasibility") or {}
    per = f.get("defense_minutes_per_student")
    n = prof.get("students", 0)
    d = prof.get("defense", {})
    available = d.get("sessions", 0) * d.get("minutes_per_session", 0)
    if not f.get("defense_individual", False) or not n or not available:
        return {"status": "n/a"}
    if not per:
        # хвилин у тексті немає: рахуємо, скільки фактично припадає на студента
        per_avail = available / n
        status = "green" if per_avail >= 8 else "yellow" if per_avail >= 4 else "red"
        return {"status": status, "available_min": available, "minutes_per_student_available": round(per_avail, 1),
                "constraint": None if status == "green" else
                f"The brief sets no defence time; the teacher has {int(available)} min for {int(n)} students "
                f"(~{per_avail:.1f} min each). Specify a defence format that fits, keeping the new-input check."}
    needed = n * per
    ratio = needed / available if available else float("inf")
    status = "green" if ratio <= 0.9 else "yellow" if ratio <= 1.1 else "red"
    return {"status": status, "needed_min": needed, "available_min": available, "ratio": round(ratio, 2),
            "constraint": None if status == "green" else
            f"Individual defence needs ~{int(needed)} min ({int(n)} students x {per} min) but the teacher has "
            f"{int(available)} min; the defence format must fit the available time without dropping the new-input check."}


def judge_request(r, w):
    d = r.get("deltas", {})
    risk = sum(w.get(k, 1.0) * -min(d.get(k, 0), 0) for k in PRINCIPLES)
    gain = sum(w.get(k, 1.0) * max(d.get(k, 0), 0) for k in PRINCIPLES)
    vetoed = [k for k in VETO_PRINCIPLES if d.get(k, 0) <= VETO_DELTA]
    clarity = r.get("clarity", 1)
    coverage = r.get("coverage", "full" if r.get("already_in_proposal", {}).get("found") else "none")

    if clarity < CLARITY_MIN:
        verdict, why = "clarify", f"ясність {clarity} < {CLARITY_MIN}"
    elif vetoed or risk > RISK_MAX:
        verdict = "reject"
        why = f"вето: {', '.join(vetoed)}" if vetoed else f"ризик {risk:.1f} > {RISK_MAX}"
    elif coverage == "full":
        verdict, why = "point", "уже є в завданні — показати викладачу де"
    else:
        verdict = "accept"
        why = f"ризик {risk:.1f}, виграш {gain:.1f}" + ("; частково вже є в тексті" if coverage == "partial" else "")
    zone = "red" if verdict == "reject" else "yellow" if (risk >= RISK_YELLOW or verdict == "clarify") else "green"

    # нестійке, лише якщо рішення реально тримається на порогу (вето — не поріг, а правило)
    borderline = not vetoed and (abs(clarity - CLARITY_MIN) <= BORDER["clarity"]
                                 or abs(risk - RISK_MAX) <= BORDER["risk"]
                                 or any(d.get(k, 0) == -1 for k in VETO_PRINCIPLES))
    return {"request": r["id"], "verdict": verdict, "zone": zone, "risk": round(risk, 2), "gain": round(gain, 2),
            "coverage": coverage, "why": why, "borderline": borderline}


def decide(case):
    prof = load_profile(case["id"])
    w = prof["weights"]
    stance = case.get("teacher_stance")
    reqs = case.get("requests", [])
    per = [judge_request(r, w) for r in reqs]
    # запити однієї редакції: якщо викладач подав їх як ціле, а частину відхилено — відхиляється все ціле
    by_id = {p["request"]: p for p in per}
    for r in reqs:
        for dep in r.get("depends_on") or []:
            if by_id.get(dep, {}).get("verdict") == "reject" and by_id[r["id"]]["verdict"] in ("accept", "point"):
                by_id[r["id"]].update(verdict="reject", zone="red", why=f"частина однієї редакції з {dep}, який відхилено")
    v = [p["verdict"] for p in per]

    if not reqs:
        out = {"approve": "close_approved", "decline": "close_declined"}.get(stance, "clarify")
    elif "accept" in v:
        out = "revise"            # нове/змінене йде Хірону; решта — нотатка викладачу
    elif "clarify" in v:
        out = "clarify"
    elif "point" in v and "reject" not in v:
        out = "clarify"           # усе вже є: показати де й спитати, чи цього достатньо
    elif "point" in v:
        out = "reject_change"     # частину відхилено, решта вже є в тексті
    else:
        out = "reject_change"

    addressee = {"revise": "chiron", "close_approved": "log", "close_declined": "log"}.get(out, "teacher")
    feas = feasibility(case, prof)
    return {
        "version": 2,
        "decision": out,
        "addressee": addressee,
        "teacher_note_needed": out == "revise" and any(x in ("reject", "clarify", "point") for x in v),
        "pointer_only": out == "clarify" and set(v) <= {"point"},
        "per_request": per,
        "feasibility": feas,
        "constraints_for_chiron": [feas["constraint"]] if out == "revise" and feas.get("constraint") else [],
        "borderline": any(p["borderline"] for p in per) or (not reqs and stance not in ("approve", "decline")),
        "weights": w,
        "thresholds": {"clarity_min": CLARITY_MIN, "veto_delta": VETO_DELTA, "risk_max": RISK_MAX},
    }


if __name__ == "__main__":
    for path in sys.argv[1:]:
        p = pathlib.Path(path)
        case = json.loads(p.read_text())
        old_votes = (case.get("decision") or {}).get("votes")
        case["decision"] = decide(case)
        if old_votes:
            case["decision"]["votes"] = old_votes   # голосування — окремий етап (vote.py), не перезаписуємо
        msg = case.get("message") or {}
        if case["decision"]["decision"] == "revise" and msg.get("text"):
            missing = [c for c in case["decision"]["constraints_for_chiron"] if c not in msg["text"]]
            if missing:
                msg["text"] += "\n\nConstraints (added by engine):\n" + "\n".join(f"- {c}" for c in missing)
        p.write_text(json.dumps(case, ensure_ascii=False, indent=2))
        d = case["decision"]
        print(case["id"], d["decision"], [x["verdict"] for x in d["per_request"]],
              "feas:", d["feasibility"]["status"], "borderline" if d["borderline"] else "")
