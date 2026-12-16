#!/usr/bin/env python3
"""Голосування для погранично-стійких кейсів.

Для кожного results/<ID>.json з decision.borderline=true шукає results/runs/<ID>.r*.json (незалежні прогони),
рахує більшість і впевненість = частка прогонів, що збіглися з основним рішенням. Записує в decision.votes.
"""
import json, glob, pathlib, collections
root = pathlib.Path(__file__).resolve().parent.parent
for f in sorted(glob.glob(str(root / "results/*.json"))):
    p = pathlib.Path(f); d = json.loads(p.read_text())
    if d["decision"].get("votes", {}).get("replaced_main"):
        continue   # основний прогін уже замінено прогоном більшості; повторне голосування рахувало б його двічі
    main = d["decision"]["decision"]
    run_docs = [json.loads(pathlib.Path(x).read_text())
                for x in sorted(glob.glob(str(root / f"results/runs/{d['id']}.r*.json")))]
    runs = [r["decision"]["decision"] for r in run_docs]
    allv = [main] + runs
    c = collections.Counter(allv)
    majority, n = c.most_common(1)[0]
    if majority != main:   # основний прогін у меншості -> фінальний текст беремо з прогону більшості
        d = next(r for r in run_docs if r["decision"]["decision"] == majority)
    d["decision"]["votes"] = {"runs": allv, "majority": majority, "confidence": round(c[majority] / len(allv), 2),
                              "replaced_main": majority != main}
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2))
    if len(allv) > 1:
        print(d["id"], allv, "->", majority, "confidence", d["decision"]["votes"]["confidence"])
