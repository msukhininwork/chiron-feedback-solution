"""Портфоліо викладача -> профіль, який читають агенти лінії курсу (viewer/agents.js)."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent

def course_profile(code):
    port = json.loads((ROOT / f"portfolios/{code}.json").read_text())
    c, t = port["course"], port["teacher"]
    return port, {
        "ects": c["ects"], "hours_per_credit": c["hours_per_credit"], "contact_hours_per_week": c["contact_hours_per_week"],
        "students": c["students"], "tas": c["tas"], "defense": c["defense"], "biglan_hard": t["discipline"]["biglan_hard"],
    }
