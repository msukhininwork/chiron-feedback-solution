#!/usr/bin/env python3
"""Цикл відгуку на блоці лінії курсу.

1. В інтерфейсі лінії викладач пише відгук до блоку → «Експортувати чергу» → feedback-queue-<курс>.json.
2. python3 engine/process_feedback.py feedback-queue-ChironTest2.json
   - для кожного відгуку готує пару «пропозиція + відгук» у feedback/inbox/
     (для завдання Хірона — оригінальна пропозиція; для лекції/тесту — опис блоку з courses/<курс>.json);
   - запускає агента feedback-analyst через Claude Code CLI (`claude -p`), той пише results/feedback/<ID>.json і викликає decide.py;
   - перебудовує сторінку курсу: рішення з'являється в панелі блоку.
   --dry-run: лише підготувати inbox і показати команди (аналіз можна запустити будь-яким агентом, напр. субагентом Claude Code).
   --finalize: аналіз уже зроблено іншим способом — лише дописати метадані й перебудувати сторінку.
"""
import json, sys, pathlib, subprocess, datetime
root = pathlib.Path(__file__).resolve().parent.parent
index = {c["id"]: c for c in json.loads((root / "cases/index.json").read_text())}

def block_brief(course, b):
    """Опис не-Хіронового блоку як «пропозиції», щоб той самий аналітик міг його оцінити."""
    los = {o["id"]: o["text"] for o in course["outcomes"]}
    lines = [f"# {course['course']}-{b['id']} · {b['title']}", "", f"{course['course']} · {course['title']}", "",
             f"**Block type:** {b['type']}. **Weeks:** {b['start']}–{b.get('deadline', b['end'])}. **Student hours:** {b.get('hours')}.",
             f"**Weight:** {b.get('weight', 0)} points." if b.get("weight") else "",
             "**Learning outcomes:** " + "; ".join(f"{o}: {los.get(o, '')}" for o in b.get("outcomes", [])),
             f"**Why it is here (composer):** {b.get('why', '')}",
             f"**Session:** {json.dumps(b['session'])}" if b.get("session") else ""]
    return "\n".join(l for l in lines if l is not None)

def main(queue_path, dry=False, finalize=False):
    q = json.loads(pathlib.Path(queue_path).read_text())
    done = []
    for item in q["items"]:
        code, bid = q["course"], item["block"]
        course = json.loads((root / f"courses/{code}.json").read_text())
        b = next(x for x in course["blocks"] if x["id"] == bid)
        n = len(list((root / "results/feedback").glob(f"{code}-{bid}-F*.json"))) + (0 if finalize else 1)
        fid = f"{code}-{bid}-F{n}"
        if finalize:
            proposal = None
        elif b.get("case") and b["case"] in index:
            proposal = index[b["case"]]["assignment"]
        else:
            proposal = f"feedback/inbox/{fid}.md"
            (root / proposal).write_text(block_brief(course, b))
        fb = f"feedback/inbox/{fid}.feedback.txt"
        if not finalize:
            (root / fb).write_text(item["text"])
        prompt = (f"Read .claude/agents/feedback-analyst.md — it is your full instruction. Process ONE case: id {fid}, "
                  f"proposal {proposal}, feedback {fb}. Write results/feedback/{fid}.json (steps 1–3), run "
                  f"python3 engine/decide.py results/feedback/{fid}.json. Only write that file.")
        cmd = ["claude", "-p", prompt, "--allowedTools", "Read,Write,Grep,Bash(python3 engine/decide.py:*)"]
        print(f"{fid}: {proposal} + {fb}")
        if dry:
            print("  " + " ".join(cmd[:2]) + ' "…"')
            continue
        out = root / f"results/feedback/{fid}.json"
        if finalize:
            n_exist = sorted((root / "results/feedback").glob(f"{code}-{bid}-F*.json"))
            out = n_exist[-1] if n_exist else out
            r = subprocess.CompletedProcess(cmd, 0, "", "")
        else:
            r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=900)
        if r.returncode != 0 or not out.exists():
            print("  помилка:", (r.stderr or r.stdout)[-500:]); continue
        d = json.loads(out.read_text())
        if not b.get("case"):   # лекція/тест — матеріал викладача, не Хірона: правку виконує компонувальник
            d["message"]["to"] = "course-composer"
        d["submitted_at"] = item.get("at"); d["block"] = bid; d["block_title"] = b["title"]
        out.write_text(json.dumps(d, ensure_ascii=False, indent=2))
        print("  →", d["decision"]["decision"]); done.append(fid)
    if done:
        subprocess.run([sys.executable, str(root / "engine/build_course.py"), q["course"]], cwd=root)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], dry="--dry-run" in sys.argv, finalize="--finalize" in sys.argv)
