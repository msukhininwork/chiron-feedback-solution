#!/usr/bin/env node
// Оцінка лінії курсу тими самими агентами, що й в інтерфейсі: node engine/score_course.js ChironTest2
// Друкує метрики з зонами й зауваження до блоків — цим користується агент-компонувальник між ітераціями.
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const root = path.resolve(__dirname, "..");
const code = process.argv[2] || "ChironTest2";
global.window = global;
require(path.join(root, "viewer/agents.js"));
const course = JSON.parse(fs.readFileSync(path.join(root, `courses/${code}.json`), "utf8"));
const port = JSON.parse(fs.readFileSync(path.join(root, `portfolios/${code}.json`), "utf8"));
const c = port.course;
course.profile = { ects: c.ects, hours_per_credit: c.hours_per_credit, contact_hours_per_week: c.contact_hours_per_week,
  students: c.students, tas: c.tas, defense: c.defense, biglan_hard: port.teacher.discipline.biglan_hard };
course.weeks = course.weeks || c.weeks;
const decisions = {};
for (const b of course.blocks.concat(course.parked || [])) {
  const f = path.join(root, `results/${b.case}.json`);
  if (b.case && fs.existsSync(f)) decisions[b.case] = JSON.parse(fs.readFileSync(f, "utf8"));
}
const R = CourseAgents.compute(course, course.blocks, CourseAgents.BASE, decisions);
const sc = CourseAgents.scores(R.metrics, port.preferences.agent_weights);
const out = {
  course: code, total: +sc.total.toFixed(2), agents: Object.fromEntries(Object.entries(sc.per).map(([k, v]) => [k, +v.toFixed(2)])),
  metrics: R.metrics.map((m) => ({ id: m.id, agent: m.agent, name: m.name, value: +(+m.value).toFixed(3), shown: m.fmt(m.value), zone: m.zone,
    policy: !!m.t.policy, evidence: m.evidence, issues: m.issues })),
};
if (process.argv.includes("--brief")) {
  console.log(`${code}: total ${out.total}`, out.agents);
  out.metrics.filter((m) => m.zone !== "green").forEach((m) => console.log(` ${m.zone.padEnd(6)} ${m.id} ${m.name}: ${m.shown}`));
} else console.log(JSON.stringify(out, null, 2));
