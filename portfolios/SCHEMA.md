# Портфоліо викладача

Один файл на пару «викладач × курс» (у тестовому — вигадані T-01…T-05). У продукті поля `teacher` і `course`
підтягуються з бази KSE / Moodle MCP при реєстрації, `preferences` і `history` наповнюються з роботи викладача.

| Поле | Звідки | Хто використовує |
|---|---|---|
| `teacher.discipline.biglan_hard/applied/life` (0–1) | класифікація Біглана за кафедрою, підтверджує викладач | K6 чергування вмикається при hard ≥ 0.5 (Brunmair & Richter 2019) |
| `teacher.years_teaching` | база KSE | інтерфейс: більше пояснень для початківців |
| `course.ects`, `hours_per_credit` (30 в Україні) | навчальний план | W1 бюджет годин |
| `course.weeks`, `contact_hours_per_week` | розклад | W1, W2, лінія курсу |
| `course.students`, `tas` | Moodle (зараховані) | W7 час захистів, decide.py (здійсненність) |
| `course.defense.sessions_per_week`, `minutes_per_session` | розклад | W7, decide.py |
| `course.compute`, `ai_policy` | викладач | компонувальник, I5 |
| `preferences.chiron_principle_weights` | старт: KSE-середнє; далі з відгуків | decide.py: зважений ризик правки |
| `preferences.agent_weights` | повзунки на лінії курсу | загальна оцінка курсу |
| `history.overrides` | кнопка «Залишити» на червоній метриці | адаптація порогів t ← (1−α)t + α·m |
| `history.feedback` | рішення модуля відгуків | статистика, персоналізація порогу уточнень |
