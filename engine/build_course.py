#!/usr/bin/env python3
"""Збирає лінію курсу: courses/<COURSE>.json + results/ + viewer/agents.js -> viewer/course-<COURSE>.html (один файл, без сервера).

python3 engine/build_course.py [ChironTest2 ...]   (без аргументів — усі курси з courses/)
"""
import json, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
codes = sys.argv[1:] or [p.stem for p in sorted((root / "courses").glob("*.json"))]
sys.path.insert(0, str(root / "engine"))
from course_profile import course_profile
for code in codes:
    course = json.loads((root / f"courses/{code}.json").read_text())
    portfolio, prof = course_profile(code)
    course["profile"] = prof
    course["weeks"] = course.get("weeks") or portfolio["course"]["weeks"]
    cases = [b["case"] for b in course["blocks"] + course["parked"] if b.get("case")]
    block_feedback = {}
    for f in sorted((root / "results/feedback").glob(f"{code}-*-F*.json")):
        d = json.loads(f.read_text()); bid = d.get("block") or f.stem.split("-")[1]
        by_id = {b["id"]: b for b in course["blocks"]}
        if d.get("block_title") and by_id.get(bid, {}).get("title") != d["block_title"]:
            # курс перекомпоновано й id зсунулись — шукаємо блок за назвою, інакше попереджаємо
            match = [b["id"] for b in course["blocks"] if b["title"] == d["block_title"]]
            if match: bid = match[0]
            else: print(f"  увага: відгук {f.name} — блок «{d['block_title']}» більше не на лінії")
        block_feedback.setdefault(bid, []).append(d)
    decisions = {c: json.loads((root / f"results/{c}.json").read_text()) for c in cases if (root / f"results/{c}.json").exists()}
    safe = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    all_courses = [{"code": p.stem, "title": json.loads(p.read_text())["title"]} for p in sorted((root / "courses").glob("*.json"))]
    tpl = (root / "viewer/course_template.html").read_text()
    html = tpl.replace("/*DATA*/", f"window.COURSE = {safe(course)}; window.DECISIONS = {safe(decisions)}; window.PORTFOLIO = {safe(portfolio)}; window.COURSES = {safe(all_courses)}; window.BLOCK_FEEDBACK = {safe(block_feedback)};") \
              .replace("/*AGENTS*/", (root / "viewer/agents.js").read_text())
    out = root / f"viewer/course-{code}.html"
    out.write_text(html)
    print(f"{out.relative_to(root)}: {len(course['blocks'])} блоків, {len(decisions)} рішень по відгуках")
