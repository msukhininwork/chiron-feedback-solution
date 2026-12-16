#!/usr/bin/env python3
"""Тести правил на синтетичних кейсах: python3 engine/test_decide.py"""
from decide import decide

def req(id="R1", clarity=0.9, coverage="none", **deltas):
    return {"id": id, "clarity": clarity, "coverage": coverage, "deltas": deltas}

def case(stance="request", reqs=(), course="ChironTest2", feas=None):
    return {"id": f"{course}-X", "teacher_stance": stance, "requests": list(reqs), "feasibility": feas or {}}

def check(name, c, expected):
    got = decide(c)["decision"]
    assert got == expected, f"{name}: очікував {expected}, отримав {got}"
    print(f"ok  {name}: {got}")

check("approve без запитів", case("approve"), "close_approved")
check("decline без запитів", case("decline"), "close_declined")
check("незрозуміла позиція", case("unclear"), "clarify")
check("слушна нова правка", case(reqs=[req(held_out=1)]), "revise")
check("розмитий запит", case(reqs=[req(clarity=0.3)]), "clarify")
check("прибирає held-out", case(reqs=[req(held_out=-2)]), "reject_change")
check("прибирає вибір студента", case(reqs=[req(open_question=-2)]), "reject_change")
check("накопичений ризик", case(reqs=[req(reproducible=-1, ai_work=-1, diverse_solutions=-1, held_out=-1)]), "reject_change")
check("все вже є в тексті", case(reqs=[req(coverage="full")]), "clarify")
check("частково є в тексті", case(reqs=[req(coverage="partial")]), "revise")
check("змішаний: слушне + вето", case(reqs=[req("R1"), req("R2", held_out=-2)]), "revise")
check("вето + вже є", case(reqs=[req("R1", coverage="full"), req("R2", held_out=-2)]), "reject_change")

d = decide(case(reqs=[req()], feas={"defense_minutes_per_student": 10, "defense_individual": True}))
assert d["feasibility"]["status"] == "red" and d["constraints_for_chiron"], d["feasibility"]
print("ok  захист 40×10 хв у 160 хв -> red + обмеження для Хірона")
d = decide(case(reqs=[req(clarity=0.55)]))
assert d["borderline"]; print("ok  ясність біля порогу -> borderline")
d = decide(case(reqs=[req("R1"), req("R2", coverage="full")]))
assert d["teacher_note_needed"]; print("ok  revise + «вже є» -> нотатка викладачу")
d = decide(case(reqs=[req("R1"), {**req("R2", held_out=-2)}]))
r1 = {"id": "R1", "clarity": 0.9, "coverage": "none", "deltas": {}, "depends_on": ["R2"]}
check("залежний запит від відхиленого", case(reqs=[r1, req("R2", held_out=-2)]), "reject_change")
d = decide(case(reqs=[req(held_out=-2, reproducible=-1)]))
assert not d["borderline"]; print("ok  вето не робить кейс пограничним")
d = decide(case(reqs=[req()], feas={"defense_individual": True}))
assert d["feasibility"]["status"] == "yellow" and d["constraints_for_chiron"], d["feasibility"]; print("ok  хвилин немає: 160/40 = 4 хв -> yellow + обмеження")
print("усі тести пройдено")
