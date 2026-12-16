# Дослідження: як університети й edtech обробляють відгук викладача на AI-завдання

Зібрав агент-дослідник (Claude, web search), 2026-12-16. **[не перевірено]** = першоджерело не відкривалось.

## 1. AI-асистенти в університетах
Публічно описаної системи, яка класифікує вільний відгук викладача на «переробити / відмовити / уточнити / закрити», **не знайдено**. Скрізь instructor-in-the-loop без формальних правил відмови.

- **Harvard CS50 Duck** — педагогічні обмеження в промпті ([Liu, Malan](https://cs.harvard.edu/malan/publications/V1fp0567-liu.pdf)); попри заборону видає код до ~25% часу ([Gazette 2026](https://news.harvard.edu/gazette/story/2026/09/taming-the-duck-for-starters/)). → Інваріанти треба перевіряти окремо.
- **Georgia Tech Jill Watson** — 75–97% точності проти ~30% у базового асистента (дані розробників) ([arXiv 2405.11070](https://arxiv.org/pdf/2405.11070)).
- **Stanford (Demszky et al.)** — LLM з оригінальними матеріалами + експертний промпт перевершив експертів за узгодженістю з цілями ([EdWorkingPapers](https://edworkingpapers.com/ai24-1028)); розмічений відгук вчителя різко покращує відповіді ([HAI](https://hai.stanford.edu/news/designing-natural-language-processing-tools-teachers)). → Структурований відгук > вільний текст.
- **ASU + OpenAI**, **Oxford ChatGPT Edu**, **Coursera Course Builder**, **Codio** — інструменти є, викладач перевіряє, метрик прийняття не публікують ([ASU](https://news.asu.edu/b/20241008-collaborating-ai-course-design), [Codio](https://docs.codio.com/instructors/authoring/assessments/ai-assessment-generation.html)).
- Студенти краще справляються з питаннями від людей (0,83 проти 0,74) ([arXiv 2503.18995](https://arxiv.org/pdf/2503.18995)).

## 2. Рамки якості завдань
- **Constructive alignment (Biggs)**: дієслово результату навчання має «активуватись» в оцінюванні ([PDF](https://www.biologie.uzh.ch/dam/jcr:94dbcc23-1c4d-4892-bab8-ba16abc4ef66/ConstructiveAlignment_Biggs.pdf)). → Відмова, якщо правка розриває цей зв'язок.
- **Bloom (Anderson & Krathwohl)**: 6 процесів × 4 типи знань ([Iowa State](https://www.celt.iastate.edu/teaching/effective-practice/revised-blooms-taxonomy/)); zero-shot LLM класифікує рівень лише з ~0,72 accuracy ([arXiv 2511.10903](https://arxiv.org/pdf/2511.10903)).
- **Quality Matters**: зважені бали + Essential-стандарти, які не компенсуються загальним балом ([QM](https://qualitymatters.org/qa-resources/rubric-standards/higher-ed-rubric)). → Патерн «бал + вето».
- **Sydney two-lane**: secure (захист, усно) vs open (AI дозволено) ([Sydney](https://educational-innovation.sydney.edu.au/teaching@sydney/?p=21264)).
- **AI Assessment Scale** (Perkins, Furze et al.) — 5 рівнів ([arXiv 2412.09029](https://arxiv.org/abs/2412.09029v1)).
- **Corbin, Dawson, Liu 2025 «Talk is cheap»**: дискурсивні зміни (інструкції) vs структурні (механіка) — перші створюють ілюзію контролю ([Macquarie](https://researchers.mq.edu.au/en/publications/talk-is-cheap-why-structural-assessment-changes-are-needed-for-a-/)).
- **UCL**: три категорії використання GenAI ([UCL](https://www.ucl.ac.uk/teaching-learning/generative-ai-hub/three-categories-genai-use-assessment)).

## 3. Кількісні метрики
- **Навантаження**: Rice Workload Estimator — швидкість читання/письма залежно від мети й новизни ([Rice](https://cte.rice.edu/workload)); ECTS: 1 кредит = 25–30 год ([ECTS Guide](https://education.ec.europa.eu/sites/default/files/document-library-docs/ects-users-guide_en.pdf)). Норм для коду й датасетів немає — калібрувати на KSE.
- **Cohen's κ** = (p_o − p_e)/(1 − p_e); 0,61–0,80 substantial ([Wikipedia](https://en.wikipedia.org/wiki/Cohen%27s_kappa)).
- **LLM-as-judge**: >80% збігу з людьми, упередження позиції й багатослівності ([Zheng 2023](https://arxiv.org/abs/2306.05685)); selective prediction — відповідати лише вище порогу впевненості ([arXiv 2603.21172](https://arxiv.org/html/2603.21172v1)).
- **Інтенції в рецензіях**: AMPERE (EVALUATION / REQUEST / FACT / …) ([arXiv 1903.10104](https://arxiv.org/pdf/1903.10104)); Suggestion / Question / Shortcoming / Agreement… ([arXiv 2210.00443](https://arxiv.org/pdf/2210.00443.pdf)) **[частково не перевірено]**.
- **Уточнення**: ClariQ — перепитувати лише при невпевненості, не перепитувати однозначне ([arXiv 2009.11352](https://arxiv.org/pdf/2009.11352)).
- **Прийняття/редагування**: Copilot acceptance rate ~27% ([CACM](https://cacm.acm.org/research/measuring-github-copilots-impact-on-productivity)); HTER — кількість правок людини ([Snover 2006](https://aclanthology.org/2006.amta-papers.25)).

## 4. Профіль дисципліни/викладача
- **Biglan**: hard/soft, pure/applied, life/nonlife; бінарний поділ критикують — краще неперервні осі ([IU](https://scholarworks.iu.edu/iuswrrest/api/core/bitstreams/c27c72f3-926e-4230-b31b-5e745fe04336/content)).
- **Розмір групи, рівень, обов'язковість** — змінні, що впливають на оцінювання викладання; при N<10 оцінки ненадійні ([Benton & Cashin 2012](https://wikicap.ulb.be/images/e/eb/Benton_Cashin_2012.pdf)).

## Що не знайдено
Публічних даних про частку прийнятих AI-завдань; метрик CS50 human feedback; норм часу на код/дані; інструментів Minerva/MIT.

## Висновки для системи → див. [metrics-draft.md](metrics-draft.md) і [solutions.md](solutions.md)
