#!/usr/bin/env python3
"""Сторінка портфоліо викладачів: portfolios/*.json + courses/ + results/ -> viewer/portfolio.html"""
import json, pathlib, collections, html
root = pathlib.Path(__file__).resolve().parent.parent
E = lambda s: html.escape(str(s))
USES = [  # параметр -> хто використовує (див. portfolios/SCHEMA.md)
    ("Дисципліна: «тверда» наука (Біглан)", lambda p: p["teacher"]["discipline"]["biglan_hard"], "K6 чергування вмикається при ≥ 0.5"),
    ("ECTS × 30 год", lambda p: f'{p["course"]["ects"]:g} × {p["course"]["hours_per_credit"]}', "W1 бюджет годин"),
    ("Тижнів / аудиторних год на тиждень", lambda p: f'{p["course"]["weeks"]} / {p["course"]["contact_hours_per_week"]}', "W1, W2, лінія курсу"),
    ("Студентів / асистентів", lambda p: f'{p["course"]["students"]} / {p["course"]["tas"]}', "W7 час захистів; здійсненність у рішеннях"),
    ("Пари на захист", lambda p: f'{p["course"]["defense"]["sessions_per_week"]} × {p["course"]["defense"]["minutes_per_session"]} хв', "W7; обмеження для Хірона"),
    ("Обчислення", lambda p: p["course"]["compute"], "агент-компонувальник"),
    ("Політика ШІ", lambda p: p["course"]["ai_policy"], "I5; компонувальник"),
]
cards = []
for f in sorted((root / "portfolios").glob("*.json")):
    p = json.loads(f.read_text()); code = f.stem; c, t = p["course"], p["teacher"]
    stats = collections.Counter(json.loads(r.read_text())["decision"]["decision"] for r in (root / "results").glob(f"{code}-*.json"))
    d = t["discipline"]
    bars = "".join(f'<div class="ax"><span>{n}</span><i><b style="width:{v*100:.0f}%"></b></i><em>{v:g}</em></div>'
                   for n, v in (("тверда ↔ м\'яка", d["biglan_hard"]), ("прикладна", d["biglan_applied"]), ("жива природа", d["biglan_life"])))
    params = "".join(f"<tr><td>{n}</td><td>{E(fn(p))}</td><td class='meta'>{u}</td></tr>" for n, fn, u in USES)
    w = p["preferences"]["chiron_principle_weights"]; aw = p["preferences"]["agent_weights"]
    has_line = (root / f"courses/{code}.json").exists()
    UA = {"close_approved": "погоджено", "close_declined": "відмовився", "revise": "на доопрацювання", "reject_change": "відмова у правці", "clarify": "уточнення"}
    st = " · ".join(f"{UA.get(k, k)}: {v}" for k, v in sorted(stats.items()))
    cards.append(f'''<section class="card" id="{code}">
      <div class="meta">{E(t["id"])} · {E(t["field"])} · викладає {t["years_teaching"]} р.</div>
      <h2>{E(c["title"])} <span class="meta">{code} · {E(c["level"])} · {E(c["language"])}</span></h2>
      <div class="cols"><div><h3>Дисципліна (осі Біглана)</h3>{bars}
        <h3>Ваги принципів Хірона</h3><div class="meta">{" · ".join(f"{k} {v:g}" for k, v in w.items())}</div>
        <h3>Ваги агентів лінії</h3><div class="meta">{" · ".join(f"{k} {v:g}" for k, v in aw.items())}</div>
        <h3>Історія відгуків</h3><div class="meta">{st or "—"}</div>
        <h3>Override порогів</h3><div class="meta">{len(p["history"]["overrides"]) or "ще не було"}</div></div>
      <div><h3>Параметри курсу і де вони працюють</h3><table>{params}</table>
        <p>{f'<a href="course-{code}.html">Відкрити лінію курсу →</a>' if has_line else '<span class="meta">Лінія курсу ще не скомпонована</span>'}</p></div></div>
    </section>''')
page = f'''<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Хірон · Портфоліо викладача</title><style>
:root{{--primary:#0f6cbf;--border:#dee2e6;--muted:#6a737b;--soft:#f8f9fa}}*{{box-sizing:border-box}}
body{{margin:0;font:15px/1.5 -apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#1d2125}}a{{color:var(--primary);text-decoration:none}}
header{{height:60px;border-bottom:1px solid var(--border);display:flex;align-items:center;padding:0 20px;gap:28px;position:sticky;top:0;background:#fff}}
header b{{font-size:17px}}header nav a{{color:#1d2125;padding:19px 0;border-bottom:3px solid transparent}}header nav a.on{{border-bottom-color:var(--primary)}}
main{{padding:20px 28px 60px;max-width:1200px}}h1{{font-size:26px;font-weight:400;margin:4px 0}}h2{{font-size:19px;font-weight:400;margin:2px 0 10px}}
h3{{font-size:13px;font-weight:600;margin:14px 0 4px}}.meta{{color:var(--muted);font-size:13px}}.card{{border:1px solid var(--border);border-radius:6px;padding:16px 20px;margin:14px 0}}
.cols{{display:grid;grid-template-columns:1fr 1.4fr;gap:28px}}table{{width:100%;border-collapse:collapse;font-size:14px}}td{{padding:6px 8px;border-bottom:1px solid var(--border);vertical-align:top}}
.ax{{display:grid;grid-template-columns:120px 1fr 34px;gap:8px;align-items:center;font-size:13px;margin:3px 0}}.ax i{{height:6px;background:var(--soft);border-radius:3px;overflow:hidden}}
.ax b{{display:block;height:100%;background:var(--primary)}}.ax em{{font-style:normal;color:var(--muted)}}.note{{font-size:13px;color:var(--muted);border-left:3px solid var(--border);padding:2px 10px}}
</style></head><body><header><b>Хірон</b><nav><a class="on" href="#">Портфоліо</a> <a href="course-ChironTest2.html">Лінія курсу</a> <a href="index.html">Відгуки</a></nav></header>
<main><div class="meta">Мій профіль</div><h1>Портфоліо викладача</h1>
<p class="note">У продукті портфоліо формується при реєстрації з бази KSE / Moodle (курси, студенти, розклад), а вподобання й історія —
з роботи викладача на лінії курсу. Тут — 5 вигаданих викладачів під 5 курсів тестового, без персональних даних.</p>
{"".join(cards)}</main></body></html>'''
(root / "viewer/portfolio.html").write_text(page)
print("viewer/portfolio.html:", len(cards), "портфоліо")
