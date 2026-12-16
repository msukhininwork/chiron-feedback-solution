#!/usr/bin/env python3
"""Порівняння двох версій результатів: python3 engine/compare.py results_v1 results"""
import json, glob, sys, pathlib, collections
a, b = sys.argv[1], sys.argv[2]
ca, cb, changed = collections.Counter(), collections.Counter(), []
for f in sorted(glob.glob(f"{b}/*.json")):
    id_ = pathlib.Path(f).stem
    new = json.load(open(f))["decision"]
    old_p = pathlib.Path(a) / f"{id_}.json"
    old = json.load(open(old_p))["decision"]["decision"] if old_p.exists() else "—"
    ca[old] += 1; cb[new["decision"]] += 1
    if old != new["decision"]:
        changed.append((id_, old, new["decision"], [x["verdict"] for x in new["per_request"]]))
print("v1:", dict(ca)); print("v2:", dict(cb)); print(f"змінилось {len(changed)}:")
for c in changed: print("  ", *c)
