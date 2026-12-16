#!/usr/bin/env python3
"""Перевірка courses/<код>.json на схему лінії курсу: python3 engine/validate_course.py ChironTest1"""
import json, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
TYPES = {"lecture", "test", "homework", "project", "chiron", "participation"}
def check(code):
    d = json.loads((root / f"courses/{code}.json").read_text())
    weeks = d.get("weeks") or json.loads((root / f"portfolios/{code}.json").read_text())["course"]["weeks"]
    errs = []
    for k in ("course", "title", "note", "outcomes", "concepts", "blocks", "parked"):
        if k not in d: errs.append(f"немає поля {k}")
    los = {o["id"] for o in d.get("outcomes", [])}
    for o in d.get("outcomes", []):
        if not (1 <= o.get("bloom", 0) <= 6): errs.append(f"{o['id']}: bloom 1..6")
    cons = d.get("concepts", {})
    for c, v in cons.items():
        for r in v.get("requires", []):
            if r not in cons: errs.append(f"поняття {c} потребує невідомого {r}")
    ids = set()
    for b in d.get("blocks", []):
        bid = b.get("id", "?")
        if bid in ids: errs.append(f"дубль id {bid}")
        ids.add(bid)
        for k in ("id", "type", "title", "start", "end", "outcomes", "hours", "why"):
            if k not in b: errs.append(f"{bid}: немає {k}")
        if b.get("type") not in TYPES: errs.append(f"{bid}: тип {b.get('type')}")
        for k in ("start", "end", "deadline", "heldout_week", "defense_week"):
            if k in b and not (1 <= b[k] <= weeks): errs.append(f"{bid}: {k}={b[k]} поза 1..{weeks}")
        if b.get("start", 1) > b.get("end", 99): errs.append(f"{bid}: start > end")
        for o in b.get("outcomes", []):
            if o not in los: errs.append(f"{bid}: невідомий результат {o}")
        for c in b.get("introduces", []) + b.get("requires", []) + b.get("retrieves", []) + b.get("mixes", []):
            if c not in cons: errs.append(f"{bid}: невідоме поняття {c}")
        if b.get("type") == "chiron":
            for k in ("case", "weight", "deadline", "bloom", "aias"):
                if k not in b: errs.append(f"{bid}: завдання Хірона без {k}")
        if b.get("type") == "lecture" and "session" not in b: errs.append(f"{bid}: лекція без session")
        if b.get("type") in ("test", "homework", "project", "chiron") and "weight" not in b: errs.append(f"{bid}: без ваги")
    return errs
if __name__ == "__main__":
    bad = 0
    for code in sys.argv[1:] or [p.stem for p in sorted((root / "courses").glob("*.json"))]:
        e = check(code); bad += bool(e)
        print(f"{code}: {'ok' if not e else str(len(e)) + ' помилок'}"); [print("  -", x) for x in e]
    sys.exit(1 if bad else 0)
