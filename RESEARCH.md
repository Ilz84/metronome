# RESEARCH.md — готовые решения в мире

Разведка @explorer (первичные доки и репозитории, 2026-12; веб-поиск был недоступен,
использован прямой fetch). Итог: единого off-the-shelf решения под «мульти-ПК, **один
аккаунт**, команда агентов» нет — но есть проверенные кирпичи.

## Ключевые факты

- **`AGENTS.md` — реальный стандарт** (Linux Foundation / Agentic AI Foundation, 60k+
  репозиториев; авторы: OpenAI Codex, Amp, Google Jules, Cursor, Factory). Читается **по
  имени** `AGENTS.md`; вложенные файлы — «ближайший побеждает». Claude Code читает
  `AGENTS.md` вместо `CLAUDE.md`. → наше ядро уже соответствует стандарту. https://agents.md/
- **Стандарта кросс-агентного claim/lock НЕТ.** Claude «agent teams» — экспериментально,
  в памяти, без меж-устройственного состояния; у Codex брокера нет. Наш реестр `claims` —
  та самая часть, которую действительно нужно писать самим.
- **GitHub merge queue** нативно сериализует merge и держит trunk зелёным, но требует
  организации-владельца: личным публичным репо недоступна; на приватном — платный план.
  **Bors-NG** объявлен deprecated в пользу merge queue.
- **Ревью при одном аккаунте:** правило «required approval» автор сам удовлетворить не
  может → дедлок. Роль-ревью — верный обход.
- **Атрибуция:** `Co-authored-by` (email должен быть привязан к аккаунту) + `.mailmap`
  сворачивает «машинные» личности в одну каноническую.

## ADOPT (проверено и дёшево)

- Ядро — в `AGENTS.md` (стандарт); `CLAUDE.md` / `.cursorrules` / `GEMINI.md` — тонкие
  шимы/симлинки на него. https://agents.md/ · https://code.claude.com/docs/en/memory
- Обход «required approval» — ревью ролью (у нас уже так). https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets
- Атрибуция: `Co-authored-by` (+ опц. per-device committer и `.mailmap`). https://git-scm.com/docs/gitmailmap
- Форму карточки задачи — как у Spec Kit `tasks.md` (зависимости + acceptance на задачу). https://github.com/github/spec-kit
- Хуки ставить одной командой `install` (pre-commit/lefthook) — идемпотентно на устройствах. https://pre-commit.com/

## CONSIDER (тяжелее / по условию)

- **lefthook** вместо голого `.githooks` — один Go-бинарь, параллельно, лучший Windows/монорепо. https://lefthook.dev/
- **GitHub merge queue** — включить, если репо принадлежит организации (для приватного — платный план). https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue
- **Gerrit** — настоящие submit-правила и сериализация без оплаты GitHub; но self-host — ops-цена. https://gerrit-review.googlesource.com/Documentation/user-changeid.html
- **jj (Jujutsu)** — локальные стеки/undo; но без git-хуков не несёт наш pre-push гейт. https://docs.jj-vcs.dev/latest/git-compatibility/
- **Stacked PR** (свободный — git-branchless) при росте объёма PR. https://github.com/arxanas/git-branchless
- **Бот-ревьюер (GitHub App / Copilot review)** — если нужен именно required-approval. https://docs.github.com/en/copilot/how-tos/copilot-agents/request-a-code-review/use-code-review
- **Идеи tl** (lease + stale-handover) — для дизайна реестра, без зависимости. https://github.com/aholbreich/tl

## SKIP (и почему)

- **Bors-NG** — deprecated. · **overcommit** (Ruby, слабый Windows). · **husky** (Node-locked). ·
  **Ждать кросс-агентный стандарт claim** — его нет. · **required-approval при одном
  аккаунте** — дедлок. · **Зависимость от tl/Kaizero** — микро-проекты без трек-рекорда. ·
  **Строить merge-queue с нуля** — merge-часть решена нативно.

## Что делаем у нас

1. **Оставляем свой реестр `claims`** (lease/handoff) — аналога нет, это легитимно новое.
2. Ядро — в `AGENTS.md` (стандарт); при желании — шимы для прочих инструментов.
3. Ревью — ролью (уже так).
4. Merge-сериализация — ветка `claims` + merge-ритуал; merge queue недоступна личному репо (нужна организация-владелец).
5. Атрибуция — трейлером (уже так); опц. `.mailmap` + per-device committer.
