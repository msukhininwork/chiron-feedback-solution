#!/usr/bin/env python3
"""Запуск системи на НОВІЙ парі текстів: пропозиція Хірона + відгук викладача.

    python3 engine/run_case.py path/to/proposal.md path/to/feedback.txt [--id MyCourse-A01] [--portfolio MyCourse] [--runs 3]

Що відбувається:
  1. агент feedback-analyst (.claude/agents/feedback-analyst.md) через Claude Code CLI (`claude -p`) читає обидва тексти
     і пише results/new/<ID>.json: сегменти відгуку, окремі прохання, оцінки за 5 принципами Хірона, цитати;
  2. engine/decide.py детерміновано ухвалює рішення (revise / reject_change / clarify / close_approved / close_declined);
  3. агент дописує текст для адресата (коментар Хірону або відповідь викладачу).
  --runs 3: якщо випадок граничний (decision.borderline), робить ще 2 незалежні прогони й голосує більшістю (як engine/vote.py).
  --portfolio: код курсу з portfolios/ (студенти, пари на захист, ваги принципів). Без нього — нейтральні ваги, без перевірки часу захистів.
"""
import argparse, json, pathlib, subprocess, sys, collections, shutil

root = pathlib.Path(__file__).resolve().parent.parent

def run_agent(case_id, proposal, feedback, out):
    prompt = (f"Read .claude/agents/feedback-analyst.md — it is your full instruction. Process ONE case: id {case_id}, "
              f"proposal {proposal}, feedback {feedback}. Write {out} (steps 1–3), then run python3 engine/decide.py {out}. "
              f"Only write that file.")
    cmd = ["claude", "-p", prompt, "--allowedTools", "Read,Write,Grep,Bash(python3 engine/decide.py:*)"]
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not (root / out).exists():
        sys.exit("Агент не відпрацював: " + (r.stderr or r.stdout)[-800:])
    return json.loads((root / out).read_text())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proposal"); ap.add_argument("feedback")
    ap.add_argument("--id"); ap.add_argument("--portfolio"); ap.add_argument("--runs", type=int, default=1)
    a = ap.parse_args()
    if not shutil.which("claude"):
        sys.exit("Потрібен Claude Code CLI (`npm i -g @anthropic-ai/claude-code`) з входом (`claude` → /login) або ANTHROPIC_API_KEY.")
    stem = pathlib.Path(a.proposal).stem
    # decide.py знаходить портфоліо за префіксом ID (до першого «-»)
    case_id = a.id or f"{a.portfolio or 'NEW'}-{stem}"
    if a.portfolio and not case_id.startswith(a.portfolio + "-"):
        case_id = f"{a.portfolio}-{case_id}"
    (root / "results/new").mkdir(parents=True, exist_ok=True)
    rel = lambda p: str(pathlib.Path(p).resolve().relative_to(root)) if pathlib.Path(p).resolve().is_relative_to(root) else str(pathlib.Path(p).resolve())
    out = f"results/new/{case_id}.json"
    d = run_agent(case_id, rel(a.proposal), rel(a.feedback), out)
    if a.runs > 1 and d["decision"].get("borderline"):
        runs = [d]
        for k in range(2, a.runs + 1):
            runs.append(run_agent(case_id, rel(a.proposal), rel(a.feedback), f"results/new/{case_id}.r{k}.json"))
        votes = [r["decision"]["decision"] for r in runs]
        maj, n = collections.Counter(votes).most_common(1)[0]
        best = next(r for r in runs if r["decision"]["decision"] == maj)
        best["decision"]["votes"] = {"runs": votes, "majority": maj, "confidence": round(n / len(votes), 2), "replaced_main": best is not d}
        (root / out).write_text(json.dumps(best, ensure_ascii=False, indent=2)); d = best
    dec = d["decision"]
    print(f"{case_id}: {dec['decision']}  (адресат: {dec.get('addressee')})")
    for p in dec.get("per_request", []):
        print(f"  {p.get('id', '')} {p['verdict']:<7} {p['zone']}")
    print("\n" + (d.get("message") or {}).get("text", ""))
    if d.get("teacher_note"):
        print("\n--- викладачу ---\n" + d["teacher_note"])
    print(f"\nПовний результат: {out}")

if __name__ == "__main__":
    main()
