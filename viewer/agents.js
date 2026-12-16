// Агенти лінії курсу: детерміновані метрики над структурою курсу.
// Пороги — евристики з docs/research-course-design.md; адаптуються під викладача (крім policy-метрик).
// Кожна метрика: {id, agent, name, value, fmt, dir, g, y, policy, issues:[{block,text}], source}
(function (global) {
  const AGENTS = {
    workload: "Навантаження",
    structure: "Структура",
    chain: "Ланцюжок знань",
    quality: "Якість оцінювання",
    integrity: "Принципи Хірона",
    engagement: "Активне навчання",
  };

  // Сила доказів (docs/agents-evidence.md): A — метааналізи/RCT, B — емпіричні дослідження, C — рамки й рекомендації, P — політика.
  const EVIDENCE = { W1:"C", W2:"B", W4:"C", W7:"P", S1:"C", S2:"P", S3:"P", S4:"C", S6:"B", S7:"C", K1:"B", K3:"B", K5:"A", K6:"A",
                     Q1:"B", Q2:"B", Q3:"C", Q4:"C", I1:"C", I4:"C", I5:"C", I6:"P", E1:"A", E2:"B", E3:"C", E5:"B" };

  // Базові пороги. dir: "le" — менше краще, "ge" — більше краще, "eq" — має дорівнювати g.
  const BASE = {
    W1: { dir: "range", g: [0.9, 1.1], y: [0.8, 1.2] },
    W2: { dir: "le", g: 1.5, y: 2.0 },
    W4: { dir: "le", g: 1, y: 2 },
    W7: { dir: "le", g: 0.9, y: 1.1, policy: true },  // фізичний час пар — не вподобання, не адаптується
    S1: { dir: "ge", g: 1.0, y: 0.8, policy: true },
    S2: { dir: "eq", g: 100, policy: true },
    S3: { dir: "le", g: 0, y: 0, policy: true },
    S6: { dir: "le", g: 2, y: 3 },
    S7: { dir: "ge", g: 1, y: 1 },
    K1: { dir: "le", g: 0, y: 0, policy: true },
    K3: { dir: "le", g: 1.5, y: 2.0 },
    Q1: { dir: "ge", g: 2, y: 1 },
    Q2: { dir: "ge", g: 0.8, y: 0.5 },
    Q3: { dir: "le", g: 0.25, y: 0.4 },
    Q4: { dir: "le", g: 0.4, y: 0.5 },
    I1: { dir: "ge", g: 0.5, y: 0.3 },
    I4: { dir: "ge", g: 1.0, y: 0.8, policy: true },
    I6: { dir: "le", g: 0, y: 1 },
    S4: { dir: "ge", g: 0.9, y: 0.7 },
    K5: { dir: "ge", g: 0.7, y: 0.4 },
    K6: { dir: "ge", g: 0.3, y: 0.1 },
    I5: { dir: "ge", g: 1.0, y: 0.8 },
    E1: { dir: "ge", g: 0.4, y: 0.15 },
    E2: { dir: "ge", g: 0.3, y: 0.15 },
    E3: { dir: "le", g: 20, y: 30 },
    E5: { dir: "ge", g: 1, y: 1 },
  };

  function zone(value, t) {
    if (t.dir === "eq") return value === t.g ? "green" : "red";
    if (t.dir === "range") {
      if (value >= t.g[0] && value <= t.g[1]) return "green";
      if (value >= t.y[0] && value <= t.y[1]) return "yellow";
      return "red";
    }
    if (t.dir === "le") return value <= t.g ? "green" : value <= t.y ? "yellow" : "red";
    return value >= t.g ? "green" : value >= t.y ? "yellow" : "red";
  }

  const span = (b) => { const out = []; for (let w = b.start; w <= (b.deadline || b.end); w++) out.push(w); return out; };
  const graded = (blocks) => blocks.filter((b) => (b.weight || 0) > 0);

  // Блоки з однаковим alt_group — альтернативи (студент робить одну, напр. бонуси на вибір):
  // у навантаження йде лише найважча з групи.
  function workloadBlocks(blocks) {
    const best = {};
    for (const b of blocks) if (b.alt_group && (!best[b.alt_group] || (b.hours || 0) > (best[b.alt_group].hours || 0))) best[b.alt_group] = b;
    return blocks.filter((b) => !b.alt_group || best[b.alt_group] === b);
  }

  function weeklyHours(course, allBlocks) {
    const blocks = workloadBlocks(allBlocks);
    const h = Array(course.weeks + 1).fill(0);
    for (let w = 1; w <= course.weeks; w++) h[w] = course.profile.contact_hours_per_week;
    for (const b of blocks) {
      const ws = span(b).filter((w) => w >= 1 && w <= course.weeks);
      if (!ws.length || !b.hours) continue;
      for (const w of ws) h[w] += b.hours / ws.length;
    }
    return h;
  }

  function compute(course, blocks, thresholds, decisions) {
    const T = thresholds;
    const M = [];
    const add = (id, agent, name, value, fmt, issues, source) =>
      M.push({ id, agent, name, value, fmt, issues: issues || [], source, t: T[id], zone: zone(value, T[id]), evidence: EVIDENCE[id] });
    const P = course.profile;
    const G = graded(blocks);

    // --- Навантаження ---
    const wh = weeklyHours(course, blocks);
    const total = wh.slice(1).reduce((a, b) => a + b, 0);
    const budget = P.ects * P.hours_per_credit;
    add("W1", "workload", "Бюджет годин / ECTS", total / budget, (v) => `${Math.round(total)} год з ${budget} (${v.toFixed(2)})`,
      [], "ECTS (1 кредит = 30 год в Україні); Rice workload estimator");
    const hs = wh.slice(1), mean = total / course.weeks, peakW = hs.indexOf(Math.max(...hs)) + 1;
    add("W2", "workload", "Пік тижня / середнє", Math.max(...hs) / mean, (v) => `${v.toFixed(2)} (тиждень ${peakW})`,
      Math.max(...hs) / mean > T.W2.g ? blocks.filter((b) => span(b).includes(peakW) && b.hours).map((b) => ({ block: b.id, text: `Робить внесок у пік тижня ${peakW}` })) : [],
      "Kember 2004; Kyndt et al. 2011");
    const dl = {}; G.filter((b) => b.deadline && b.weight >= 10).forEach((b) => (dl[b.deadline] = (dl[b.deadline] || []).concat(b)));
    const maxDl = Math.max(0, ...Object.values(dl).map((x) => x.length));
    add("W4", "workload", "Оцінювані дедлайни за тиждень (max)", maxDl, (v) => `${v}`,
      Object.entries(dl).filter(([, x]) => x.length > T.W4.g).flatMap(([w, x]) => x.map((b) => ({ block: b.id, text: `${x.length} дедлайни на тижні ${w}: ${x.map((y) => y.id).join(", ")}` }))),
      "Advance HE / LJMU: deadline bunching");
    const def = {}; blocks.filter((b) => b.defense_week).forEach((b) => (def[b.defense_week] = (def[b.defense_week] || []).concat(b)));
    const avail = P.defense.sessions_per_week * P.defense.minutes_per_session;
    let worst = 0, worstW = null; const defIssues = [];
    for (const [w, bs] of Object.entries(def)) {
      const need = bs.reduce((a, b) => a + P.students * (b.defense_min || 10), 0);
      if (need / avail > worst) { worst = need / avail; worstW = w; }
      if (need / avail > T.W7.g) bs.forEach((b) => defIssues.push({ block: b.id, text: `Захисти тижня ${w}: потрібно ${need} хв, є ${avail} хв` }));
    }
    add("W7", "workload", "Час захистів / доступний час (max тижня)", worst, (v) => `${v.toFixed(1)}× (тиждень ${worstW || "—"})`, defIssues,
      "Профіль викладача: студенти × хв/студента vs пари");

    // --- Структура ---
    const covered = course.outcomes.filter((o) => blocks.some((b) => b.formative && b.outcomes.includes(o.id)) && G.some((b) => b.outcomes.includes(o.id)));
    add("S1", "structure", "Покриття результатів навчання", covered.length / course.outcomes.length,
      (v) => `${covered.length}/${course.outcomes.length}`, [], "Biggs: constructive alignment");
    const core = G.filter((b) => !b.bonus);   // bonus: бали понад 100 (за текстом завдання) — не входять у суму
    const sum = core.reduce((a, b) => a + b.weight, 0);
    add("S2", "structure", "Сума ваг оцінювання", sum, (v) => `${v} балів`,
      sum !== 100 ? core.filter((b) => b.type === "chiron" || b.type === "homework").map((b) => ({ block: b.id, text: `Сума ваг курсу ${sum} ≠ 100` })) : [], "Політика KSE");
    const slots = {}; blocks.filter((b) => b.replaces).forEach((b) => (slots[b.replaces] = (slots[b.replaces] || []).concat(b)));
    const conflicts = Object.entries(slots).filter(([, x]) => x.length > 1);
    add("S3", "structure", "Конфлікти слотів (два завдання на одне місце)", conflicts.length, (v) => `${v}`,
      conflicts.flatMap(([s, x]) => x.map((b) => ({ block: b.id, text: `${s}: претендують ${x.map((y) => y.id).join(" і ")}` }))), "Узгодженість структури");
    const firstFb = Math.min(...G.filter((b) => b.deadline).map((b) => b.deadline), ...blocks.filter((b) => b.checkpoints).map((b) => b.start + 1));
    add("S6", "structure", "Перший оцінений фідбек (тиждень)", firstFb, (v) => `тиждень ${v}`,
      firstFb > T.S6.g ? [{ block: G.find((b) => b.deadline === firstFb)?.id || blocks[0].id, text: `Студенти вперше отримують оцінений фідбек лише на тижні ${firstFb}` }] : [],
      "Hattie & Timperley 2007; TESTA");
    const lastThird = Math.ceil((course.weeks * 2) / 3);
    const integ = core.some((b) => (b.deadline || b.end) >= lastThird && b.outcomes.length >= 3 && b.weight >= 15);
    add("S7", "structure", "Інтегративний фінал", integ ? 1 : 0, (v) => (v ? "є" : "немає"), [], "Merrill: integration; Fink");

    // --- Ланцюжок знань ---
    const intro = {}; blocks.forEach((b) => (b.introduces || []).forEach((c) => (intro[c] = Math.min(intro[c] || 99, b.start))));
    const violations = [];
    for (const b of blocks) for (const c of b.requires || []) {
      if (!(c in intro)) violations.push({ block: b.id, text: `Потребує «${course.concepts[c]?.name || c}», якого немає на лінії` });
      else if (intro[c] > b.start) violations.push({ block: b.id, text: `Потребує «${course.concepts[c].name}» (тиждень ${intro[c]}), а стартує на тижні ${b.start}` });
    }
    for (const [c, def2] of Object.entries(course.concepts)) for (const r of def2.requires)
      if (intro[c] && intro[r] && intro[r] > intro[c]) {
        const b = blocks.find((x) => (x.introduces || []).includes(c));
        violations.push({ block: b.id, text: `«${def2.name}» вводиться раніше за свою передумову «${course.concepts[r].name}»` });
      }
    add("K1", "chain", "Порушення порядку передумов", violations.length, (v) => `${v}`, violations, "Knowledge Space Theory; Curricular Analytics");
    const perWeek = Array(course.weeks + 1).fill(0); Object.values(intro).forEach((w) => w <= course.weeks && perWeek[w]++);
    const nz = perWeek.slice(1).filter((x) => x > 0).sort((a, b) => a - b);
    const med = nz.length ? nz[Math.floor(nz.length / 2)] : 1;
    add("K3", "chain", "Щільність нових понять (max/медіана)", Math.max(...perWeek) / med, (v) => v.toFixed(2), [], "Cognitive Load Theory (Sweller)");

    // --- Якість оцінювання ---
    const formative = blocks.filter((b) => b.formative).length + blocks.reduce((a, b) => a + (b.checkpoints || 0), 0);
    add("Q1", "quality", "Формативне / сумативне", formative / Math.max(1, G.length), (v) => `${formative} / ${G.length} = ${v.toFixed(1)}`, [], "Gibbs & Dunbar-Goddet 2009 (TESTA)");
    const summ = G.filter((b) => b.type !== "participation");
    const ff = summ.filter((s) => s.outcomes.every((o) => blocks.some((b) => b.formative && b.start < s.start && b.outcomes.includes(o))));
    add("Q2", "quality", "Feed-forward перед сумативним", ff.length / Math.max(1, summ.length), (v) => `${ff.length}/${summ.length}`,
      summ.filter((s) => !ff.includes(s)).map((s) => ({ block: s.id, text: "Немає формативної активності на всі його результати навчання раніше" })), "Black & Wiliam 1998");
    const shares = core.map((b) => b.weight / sum);
    add("Q3", "quality", "Концентрація ставок (HHI)", shares.reduce((a, s) => a + s * s, 0), (v) => v.toFixed(2), [], "TESTA; QM у дусі");
    const maxB = core.reduce((a, b) => (b.weight > a.weight ? b : a), core[0]);
    add("Q4", "quality", "Найбільша ставка", maxB.weight / sum, (v) => `${Math.round(v * 100)}% (${maxB.id})`,
      maxB.weight / sum > T.Q4.g ? [{ block: maxB.id, text: `${Math.round((maxB.weight / sum) * 100)}% оцінки в одному блоці` }] : [], "TESTA");

    // --- Принципи Хірона / доброчесність ---
    // захищений режим: тест в аудиторії або захист; домашні й проєкти без захисту — відкритий режим
    const secure = core.filter((b) => b.type === "test" || b.defense_week).reduce((a, b) => a + b.weight, 0);
    add("I1", "integrity", "Частка оцінки в захищеному режимі", secure / sum, (v) => `${Math.round(v * 100)}%`, [], "Sydney two-lane");
    const open = G.filter((b) => b.type === "chiron");
    const ok = open.filter((b) => b.heldout_week && b.defense_week);
    add("I4", "integrity", "Завдання з held-out перевіркою і захистом", ok.length / Math.max(1, open.length), (v) => `${ok.length}/${open.length}`,
      open.filter((b) => !ok.includes(b)).map((b) => ({ block: b.id, text: "Немає перевірки на нових даних або захисту" })), "Принципи Хірона; Corbin et al. 2025");
    const pending = open.filter((b) => ["clarify", "reject_change"].includes(decisions[b.case]?.decision?.decision));
    add("I6", "integrity", "Відкриті рішення по відгуках", pending.length, (v) => `${v}`,
      pending.map((b) => ({ block: b.id, text: decisions[b.case].decision.decision === "clarify" ? "Чекає уточнення від викладача" : "Правку відхилено — чекає реакції викладача" })), "Модуль обробки відгуків");

    // --- Структура: рівень Блума оцінювання ---
    const bl = course.outcomes.filter((o) => G.some((b) => b.outcomes.includes(o.id)));
    const blOk = bl.filter((o) => Math.max(...G.filter((b) => b.outcomes.includes(o.id)).map((b) => b.bloom || 0)) >= o.bloom);
    add("S4", "structure", "Рівень Блума оцінювання ≥ рівня результату", blOk.length / Math.max(1, bl.length), (v) => `${blOk.length}/${bl.length}`,
      bl.filter((o) => !blOk.includes(o)).map((o) => ({ block: G.filter((b) => b.outcomes.includes(o.id)).sort((a, b) => (b.bloom || 0) - (a.bloom || 0))[0].id,
        text: `${o.id} вимагає рівня Блума ${o.bloom}, а найвищий контроль на нього — ${Math.max(...G.filter((b) => b.outcomes.includes(o.id)).map((b) => b.bloom || 0))}` })),
      "Anderson & Krathwohl 2001; Biggs");

    // --- Ланцюжок: розподілене пригадування (Cepeda 2008) ---
    const finalW = Math.max(...G.map((b) => b.deadline || b.end));
    const key = [...new Set(G.filter((b) => (b.deadline || b.end) === finalW).flatMap((b) => b.requires || []))];
    const spaced = [], notSpaced = [];
    for (const c of key) {
      if (!(c in intro)) continue;
      const RI = finalW - intro[c];
      const events = [...new Set(blocks.filter((b) => b.start > intro[c] && b.start < finalW && ((b.requires || []).includes(c) || (b.retrieves || []).includes(c))).map((b) => b.start))];
      const lo = Math.max(1, 0.1 * RI), hi = Math.max(1, 0.4 * RI);
      const inWin = events.some((w) => w - intro[c] >= lo && w - intro[c] <= hi);
      (events.length >= 2 && inWin ? spaced : notSpaced).push({ c, events, lo, hi });
    }
    add("K5", "chain", "Розподілене пригадування ключових понять", spaced.length / Math.max(1, spaced.length + notSpaced.length),
      (v) => `${spaced.length}/${spaced.length + notSpaced.length}`,
      notSpaced.map((x) => ({ block: blocks.find((b) => (b.introduces || []).includes(x.c)).id,
        text: `«${course.concepts[x.c].name}»: ${x.events.length} повернень до фіналу; потрібно ≥2, перше через ${Math.ceil(x.lo)}–${Math.floor(x.hi) || 1} тиж. після введення` })),
      "Cepeda et al. 2008; Rowland 2014");

    // --- Ланцюжок: чергування (лише для точних наук — Brunmair & Richter 2019) ---
    if ((P.biglan_hard ?? 1) >= 0.5) {
      const half = Math.ceil(course.weeks / 2);
      const prac = blocks.filter((b) => b.type === "lecture" && b.start > half && b.formative);
      const mixed = prac.filter((b) => (b.mixes || []).length >= 2);
      add("K6", "chain", "Чергування тем у практиці (2-а половина)", mixed.length / Math.max(1, prac.length), (v) => `${mixed.length}/${prac.length}`,
        mixed.length / Math.max(1, prac.length) < T.K6.g ? prac.filter((b) => !mixed.includes(b)).slice(0, 3).map((b) => ({ block: b.id, text: "Практика лише з поточної теми — додати 1–2 задачі з попередніх модулів" })) : [],
        "Brunmair & Richter 2019 (g=0.34 для математики)");
    }

    // --- Доброчесність: оголошений рівень ШІ ---
    const decl = G.filter((b) => b.type !== "participation");
    const hasAias = decl.filter((b) => b.aias);
    add("I5", "integrity", "Оголошений рівень використання ШІ", hasAias.length / Math.max(1, decl.length), (v) => `${hasAias.length}/${decl.length}`,
      decl.filter((b) => !b.aias).map((b) => ({ block: b.id, text: "Не оголошено, що можна доручати ШІ (AI Assessment Scale)" })), "Perkins, Furze et al. 2024 (AIAS)");

    // --- Активне навчання ---
    const sess = blocks.filter((b) => b.session);
    const contact = sess.reduce((a, b) => a + b.session.lecture_min + b.session.practice_min, 0);
    const active = sess.reduce((a, b) => a + b.session.active_min, 0);
    add("E1", "engagement", "Частка активного аудиторного часу", active / Math.max(1, contact), (v) => `${Math.round(v * 100)}%`, [],
      "Freeman et al. 2014 (PNAS, 225 досліджень)");
    const ci = sess.filter((b) => ["C", "I"].includes(b.session.icap));
    add("E2", "engagement", "Активності рівня Constructive/Interactive", ci.length / Math.max(1, sess.length), (v) => `${ci.length}/${sess.length}`, [],
      "Chi & Wylie 2014 (ICAP)");
    const longest = Math.max(0, ...sess.map((b) => b.session.longest_passive_min));
    add("E3", "engagement", "Найдовший пасивний відрізок, хв", longest, (v) => `${v} хв`,
      sess.filter((b) => b.session.longest_passive_min > T.E3.y).map((b) => ({ block: b.id, text: `${b.session.longest_passive_min} хв лекції без активності — вставити питання/задачу кожні 15–20 хв` })),
      "Практична евристика; ICAP");
    const choice = G.filter((b) => b.choice).length;
    add("E5", "engagement", "Завдання зі змістовним вибором студента", choice, (v) => `${v}`, [], "UDL 3.0 (CAST 2024); принципи Хірона");

    return { metrics: M, weekly: wh, budgetPerWeek: budget / course.weeks };
  }

  const S = { green: 1, yellow: 0.5, red: 0 };
  function scores(metrics, agentWeights) {
    const per = {};
    for (const a of Object.keys(AGENTS)) {
      const ms = metrics.filter((m) => m.agent === a);
      per[a] = ms.length ? ms.reduce((x, m) => x + S[m.zone], 0) / ms.length : 1;
    }
    const wsum = Object.values(agentWeights).reduce((a, b) => a + b, 0) || 1;
    const total = Object.keys(AGENTS).reduce((a, k) => a + per[k] * agentWeights[k], 0) / wsum;
    return { per, total };
  }

  // Адаптація порогу після того, як викладач свідомо лишив червоне (override).
  // t ← clip((1−α)·t + α·m, межі), α = n/(n+3); policy-метрики не адаптуються.
  function adapt(threshold, values) {
    if (threshold.policy || threshold.dir === "eq" || threshold.dir === "range") return threshold;
    const n = values.length, a = n / (n + 3), m = values.slice().sort((x, y) => x - y)[Math.floor(0.8 * (n - 1))];
    const lo = threshold.dir === "le" ? threshold.g : threshold.g * 0.5;
    const hi = threshold.dir === "le" ? threshold.g * 2 : threshold.g;
    const clip = (v) => Math.min(hi, Math.max(lo, v));
    const g = clip((1 - a) * threshold.g + a * m);
    const shift = g - threshold.g;
    return { ...threshold, g: +g.toFixed(3), y: +(threshold.y + shift).toFixed(3), adapted: true };
  }

  global.CourseAgents = { AGENTS, BASE, EVIDENCE, compute, scores, adapt, zone };
})(window);
