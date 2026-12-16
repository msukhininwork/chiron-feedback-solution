#!/usr/bin/env python3
"""Збирає results/*.json + назви завдань у самодостатній viewer/index.html (відкривається без сервера)."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
index = json.loads((root / "cases/index.json").read_text())
out = []
for c in index:
    r = root / "results" / f"{c['id']}.json"
    title = (root / c["assignment"]).read_text().splitlines()[0].lstrip("# ").split(" · ", 1)[-1]
    data = json.loads(r.read_text()) if r.exists() else None
    out.append({"id": c["id"], "title": title, "feedback_file": c["feedback"],
                "feedback_text": (root / c["feedback"]).read_text(), "result": data})
data = "window.CASES = " + json.dumps(out, ensure_ascii=False).replace("</", "<\\/") + ";"
tpl = (root / "viewer/template.html").read_text()
(root / "viewer/index.html").write_text(tpl.replace("/*DATA*/", data))
print(f"{sum(1 for x in out if x['result'])}/{len(out)} кейсів з результатом")
