# spec_tests — спецификация тестов и CI

**Задача плана:** T0.5 (Волна 0, lane L7). **Потребитель:** T6.1 (Волна 6, сквозная — стартует
сразу после этой спеки, параллельно Волне 1). Зона записи T6.1: `tests/**`, `.github/workflows/**`
плюс инфраструктурные файлы окружения (см. §10.2).

**Источники:** `review/rab.md` (далее rab) — §2 (POSITIVE), §3, §4 (P0), §5.4, §6.3–6.6,
§7.5–7.7, §13/Фаза 4; `works/main_upd_plan.md`.

**Зафиксировано (rab §12, не пересматривается):** фреймворк; дисциплина; scope «один человек,
N устройств, M агентов». Из этого следует: реестр — заменяемый backend за контрактом CLI,
multi-account не тестируем (вырезан), серверные GitHub-гарантии не эмулируем ничем, кроме
локального bare-remote.

**Смежные спеки Волны 0:** `spec_layout.md` (готова), `spec_i18n.md` (готова),
`spec_positioning.md` (готова), `spec_cli.md` (в работе на момент написания). Они —
источник правды для деталей: состав профилей и инварианты `update` (spec_layout §4/§5/§7),
языковые кейсы и паритет (spec_i18n §4.1, §7.2, §8), rc-коды и строки вывода CLI
(spec_cli). Из них **импортированы сюда**: инварианты U1–U7 (spec_layout §5.2) → LIF-5;
кейсы валидации §8.1–8.11 (spec_i18n) → LANG-1…9, STA-8, CLI-4; паритет-скрипт
(spec_i18n §7.2) → `tests/parity.py`. Правило: если здесь приведено конкретное значение
«по умолчанию» (например rc=3 для CONTENDED), а смежная спека зафиксирует иное —
смежная главнее в её домене; тесты T6.1 реализуются по финальному тексту смежной спеки.

---

## 1. Цели и границы

**Цель:** матрица тестов + CI, при которых (а) каждый P0-дефект rab §4 ловится тестом,
(б) каждый подтверждённый POSITIVE из rab §2/§3 зафиксирован тестом (регрессия ломает CI),
(в) CI зелёный на каждый PR в двух окружениях: linux и Windows Git Bash.

**Что тестируем:** `install.sh` (install/update/status/uninstall, блок `AGENTS.md`,
hooksPath), `kit/hooks/*` (pre-push, prepare-commit-msg), `kit/tools/claim.py`
(unit + e2e на локальном bare-remote), будущие `kit/metronome` (CLI), профили/lang,
документацию (целостность путей), релизную целостность (VERSION/CHANGELOG/diff блока),
dogfood-артефакты репозитория.

**Чего нет в автоматизации** (см. §11): поведение живых LLM-агентов на инструкциях,
позиционные тексты README, серверные rulesets GitHub, cosign, производительность.

**Принципы:**

1. Все e2e — только во временных каталогах (pytest `tmp_path`). Рабочее дерево репозитория
   тесты не трогают (единственное исключение — job `dogfood` в CI, работающий на эфемерном
   чекауте; см. §8.3).
2. Никаких внешних сервисов и сети: «remote» — это локальный bare-репозиторий (файловый
   путь). Branch protection эмулируется `pre-receive`-хуком на bare (CE-4).
3. Продукт остаётся на стеке `git + POSIX sh + stdlib Python`. pytest, pytest-xdist и
   ruff — только dev-зависимости тестовой инфраструктуры, в kit не попадают.
4. Каждый тест несёт ID из матрицы (§6) в docstring/комментарии — трассировка
   «тест → rab» обязательна.
5. Тесты не создают каталогов `/_t*/` (легаси-самотесты, `.gitignore`) — только `tmp_path`.

## 2. Окружение (критично)

- Глобального Python нет. Любой запуск: `uv run <cmd>`. Интерпретатор для тестов —
  `.venv`, созданный `uv sync` (Python 3.12 из `.python-version`).
- Внутри pytest запрещено вызывать `python`/`python3` напрямую; Python-инструменты
  (claim.py) запускаются через `sys.executable` (интерпретатор того же uv-окружения).
- Запуск pytest на Windows — из Git Bash (`sh` и `git` в PATH).
- Зависимости добавляются только `uv add --dev ...` (см. §10.2 про pyproject).
- Запрещено: `requirements.txt`, `pip`, `python -m venv`.

## 3. Тестовый стенд (`tests/conftest.py`)

Единственное место с git/sh-обвязкой. Тестовые файлы содержат только сценарии и ассерты.

| Фикстура/хелпер | Назначение |
|---|---|
| `repo_src` (session) | Sandbox-копия чекаута во временный каталог: `install.sh`, `AGENTS-BLOCK.md`, `VERSION`, `README.md`, `kit/`. Игнор: `.git`, `.slim`, `.venv`, `tests`, `.github`, `works`, `review`. Тесты работают только с копией — рабочее дерево не трогается. |
| `install_sh` | Путь к `install.sh` в sandbox. |
| `target_repo(name)` | Фабрика «репозиториев-жертв»: `git init -b main`, локальные `user.name/email`, `core.autocrlf=false`. |
| `bare_remote(name)` | `git init --bare`; хелпер `clone_pair()` — два независимых клона одного remote (для гонок). |
| `sandbox_env` | Изоляция: `HOME` → временный каталог (глобальный gitconfig пользователя невидим), `GIT_CONFIG_NOSYSTEM=1`, `GIT_TERMINAL_PROMPT=0`, fallback-identity `GIT_AUTHOR_*`/`GIT_COMMITTER_*`. |
| `run_sh(args, cwd)` | `[sh, <install_sh>, *args]`, cwd=target, env=sandbox_env, `timeout=60`, `text=True`. |
| `run_metronome(args, cwd)` | `[sh, <target>/.metronome/metronome, *args]` (после T2.1). |
| `run_claim(args, cwd)` | `[sys.executable, <claim.py в установленном дереве>, *args]` — тестируется установленный экземпляр; путь по раскладке: layout 1 — `.metronome/tools/claim.py`, layout 2 — `.metronome/core/tools/claim.py` (реестр есть только в профиле full). |
| `write_file(repo, rel, text)` | Запись с `newline="\n"` (явная LF; CRLF — только в BLK-C1). |
| `install(repo, *extra)` | Обёртка `run_sh(["install", rel, *extra])`. |

Правила переносимости (Windows / Git Bash):

- Пути в аргументы git — только через `Path.as_posix()`.
- Все генерируемые файлы — LF (`newline="\n"`), кроме специального CRLF-теста.
- Прямые вызовы хуков — `sh <hookfile> <args>`, не через exec-бит.
- Удаление временных репозиториев — `rmtree` с `onerror=chmod` (объекты git read-only на
  Windows); pytest-очистка `tmp_path` не должна падать.
- Если `sh` не найден (`shutil.which("sh") is None`) — e2e-тесты пропускаются с понятным
  сообщением («запусти из Git Bash»); в CI обе ОС имеют `sh`, пропусков быть не должно.
- Субпроцесс-таймауты: обычные команды 60 с, гонки — 120 с. Без pytest-timeout (лишняя
  зависимость).
- Проверки сообщений установщика — двуязычно-толерантны (хелпер `any_of(out, [ru, en])`),
  т.к. T3.4 может перевести вывод. Предпочитать структурные ассерты (rc, содержимое
  файлов, маркеры) над текстовыми.
- Тесты идут последовательно (без xdist — сознательно: гонки и временные каталоги).

## 4. Стадии (маркеры pytest) и продвижение CI

T6.1 непрерывна и пишет тесты раньше фиксов. Маркер стадии = момент, с которого тест
**обязан** быть зелёным. До включения стадии тест может быть красным (это норма: тест
кодирует целевое поведение задачи из плана).

| Маркер | Включается когда | Тестируемые задачи плана | rab |
|---|---|---|---|
| `stage0` | немедленно (T6.1) | статика + фиксация POSITIVE | §2, §3, §13/Ф4 |
| `stage1` | закрыта Волна 1 | T1.1–T1.6 | §4.1–4.5, §5.1–5.4 |
| `stage2` | закрыта Волна 2 | T2.1, T2.2 | §15 |
| `stage3` | закрыта Волна 3 | T3.1, T3.3, T3.4 | §6.4, §7.7, §14 |
| `stage4` | закрыта Волна 4 (только если реализован T4.2) | T4.2 | §6.1 |
| `stage5` | закрыта Волна 5 | T5.1, T5.2, T5.4, T5.5 | §6.5, §6.6, §7.5, §7.6 |

**Правило продвижения:** PR, закрывающий волну, добавляет стадию в `env.STAGES` workflow
(§8.1) — однострочная правка, видимая в ревью. Финал (T6.2): `STAGES` покрывает все стадии,
затем селектор `-m` убирается вовсе. Красный тест вне `STAGES` CI не ломает; попадание
стадии в `STAGES` = обязательство зелёного.

Локально: `uv run pytest` — всё (включая ожидаемо-красные будущих стадий), по умолчанию
параллельно через `pytest-xdist` (`-n auto`, но не более 4 воркеров); `uv run pytest -n0` —
последовательно для отладки; `uv run pytest -m "<включённые стадии>"` — минимум для PR.

## 5. Структура `tests/`

```
tests/
  conftest.py                — стенд: фикстуры и хелперы (§3)
  parity.py                  — скрипт паритета en↔ru (spec_i18n §7.2; дом tests/, владение L6/T0.5);
                               вызывается тестом LANG-9 и CI
  test_static.py             — STA-*   статические проверки
  test_install_lifecycle.py  — LIF-*   install/update/uninstall
  test_block_markers.py      — BLK-*   управляемый блок AGENTS.md
  test_hooks_activation.py   — HKP-*   hooksPath, подкаталог, честность status
  test_hooks_commit.py      — CMH-*   prepare-commit-msg (атрибуция)
  test_hooks_push.py        — PSH-*   pre-push
  test_claim_unit.py        — CU-*    чистые функции claim.py
  test_claim_e2e.py         — CE-*    реестр на локальном bare-remote
  test_claim_race.py        — RCE-*   гонки CAS
  test_cli_cycle.py         — CLI-*   полный цикл через .metronome/metronome
  test_doctor.py            — DR-*    doctor / холодный клон
  test_profiles_lang.py    — PROF-*, LANG-*   профили и язык
  test_docs_integrity.py    — DOC-*   пути в документации
  test_release_integrity.py — REL-*   VERSION/CHANGELOG/diff блока
  test_dogfood.py           — DOG-*   dogfood-артефакты репозитория
```

## 6. Матрица тестов

Столбцы: **ID** | **стадия** | **rab-якорь** | ловит регрессию / фиксирует.

### 6.1 Статика (`test_static.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| STA-1 | 0 | §13/Ф4 | `sh -n` install.sh, bootstrap.sh, kit/hooks/*, kit/metronome — синтаксис sh |
| STA-2 | 0 | §13/Ф4 | `python -m py_compile` всех `kit/**/*.py` (тест — `rglob`; CI — `find kit -name '*.py' -not -path '*/__pycache__/*'`) |
| STA-3 | 0 | §13/Ф4 | `uv run ruff check .` — зеркало CI-шага |
| STA-4 | 0 | §2, §3 | stdlib-only: AST-скан импортов `kit/**/*.py` ⊆ `sys.stdlib_module_names` — фиксирует «только git + sh + stdlib» |
| STA-5 | 0 | §13/Ф4 | Ни одного `\r` в закоммиченных sh-файлах (git ls-files) — защита Windows-CI |
| STA-6 | 0 | §2 | Контракт окружения: `.python-version` == 3.12; pyproject имеет dev-группу pytest+pytest-xdist+ruff; нет `requirements.txt` |
| STA-7 | 0 | §13/Ф4 | shellcheck (пропуск с причиной, если бинарника нет; opt-in `METRONOME_SHELLCHECK=1`) — чистый прогон или явный `.shellcheckrc`-список exclude |
| STA-8 | 3 | §14, spec_i18n §4.1 | Кириллица-скан en-набора пуст: `[А-Яа-яЁё]` отсутствует в install.sh, bootstrap.sh, AGENTS-BLOCK.md, kit/metronome, kit/hooks, kit/tools, kit/docs/en, kit/templates/en (портативный grep-вариант из spec_i18n) |
| STA-9 | 0 | §7.5, §13/Ф3.6 | `release-check` достижим: в `.github/workflows/ci.yml` есть job `release-check` и `on.push.tags: ['v*']` — иначе тег-гейт мёртв |
| STA-10 | 0 | §7.6, spec_simple_install, rab_reconcile | Бюджет router-блока: `AGENTS-BLOCK.md` и `AGENTS-BLOCK.ru.md` ≤ 15 строк (рост блока красит тест) |

### 6.2 Жизненный цикл установщика (`test_install_lifecycle.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| LIF-1 | 0 | §2, §3, §13/Ф4 | install → status → uninstall без остатков: маркеров, каталога `.metronome/`, hooksPath, временных файлов `*.metronome.*`; created-mode удаляет AGENTS.md, injected-mode сохраняет пользовательский контент до/после блока |
| LIF-2 | 0 | §3 | Повторный install/update идемпотентен: блок один, хвост цел; решения манифеста (`agents_md`, `hookspath_*`) переживают update (spec_layout U4/U5) |
| LIF-3 | 1 | §4.1, §13/Ф0.2 | `update` затирает user-owned: правка `.metronome/PROJECT.md` переживает `update`, печатается «сохранён» (any_of ru/en) |
| LIF-4 | 1 | §5.4, T1.3 | Временная семантика Волны 1 (до T3.1, защита пользовательских правок): файл, убранный из kit, **сохраняется** при update (в sandbox из kit файл удалён → в установленной копии остался). С layout 2 заменяется инвариантом U3 (LIF-5) |
| LIF-5 | 3 | §6.4, §13/Ф1.1, spec_layout §5.2 | Инварианты U1–U7: (U1) ни один существующий U-файл не изменён побайтово; (U2) `state/` не тронут; (U3) M-зона == профильно-языковому набору kit — убранный из kit M-файл исчезает, `docs/` содержит ровно один подкаталог `== manifest.lang`; (U4/U5) решения манифеста переживают update, повторный update ничего не меняет; (U6) `state/tmp/` чист после успеха; (U7) отчёт update (заменено/сохранено/создано/hooksPath). Миграция layout 1→2 без потерь: layout=2, profile=full, lang=ru (legacy), правки PROJECT.md и config/ целы, hooksPath → `core/hooks`, `config/device` не сеется |
| LIF-6 | 5 | §6.6, §13/Ф3.4 | Честность uninstall: residual-вывод упоминает каждый реально существующий след (`metronome.*`-конфиги, ветка claims, `agents/`) либо след удалён; ложное «чисто» при живых следах ловится |

### 6.3 Блок `AGENTS.md` (`test_block_markers.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| BLK-U1 | 1 | §4.2, §13/Ф0.1 | `begin` без `end`: install/update отказывает (rc≠0), хвост цел, бэкап `.metronome.bak` создан, сообщение понятно |
| BLK-P1 | 1 | §4.2 | Парная замена блока: контент до/после блока не меняется, версия в маркере обновляется, блок не дублируется |
| BLK-C1 | 1 | §4.2 (семейство), §13/Ф4 | CRLF в пользовательском AGENTS.md: update и uninstall корректно находят `end` (с учётом `\r`), хвост не теряется. Регрессия актуальна именно для Windows-матрицы |

### 6.4 Активация хуков, подкаталог, status (`test_hooks_activation.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| HKP-1 | 0 | §2, §3 | set-if-unset: свободный hooksPath → наш; уже наш → не трогаем (значение: `.metronome/hooks` в layout 1, `.metronome/core/hooks` в layout 2 — тест семантический: указывает на существующий каталог с хуками) |
| HKP-2 | 0 | §3 | Чужой hooksPath → не трогаем + warn (+ детект фреймворк-коллизий .husky/lefthook/…) |
| HKP-3 | 0 | §3 | unset-only-if-ours: uninstall снимает только свой, возвращает прежнее значение |
| HKP-4 | 1 | §4.5, §13/Ф0.9 | Install в подкаталог репо → понятный отказ (rc≠0), ничего не сломано |
| HKP-5 | 1 | §4.5, §13/Ф0.9 | Status не рапортует «наш», когда `.metronome/hooks` не существует (мёртвые хуки детектируются) |

### 6.5 Атрибуция — prepare-commit-msg (`test_hooks_commit.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| CMH-1 | 1 | §4.4, §13/Ф0.6 | Обычный коммит с `metronome.email` → валидный трейлер `Co-Authored-By: Agent <email>` в `git log -1 %B` |
| CMH-2 | 1 | §4.4 | Email не задан → трейлер НЕ ставится (инвалидный `<dev-id>@users.noreply.github.com` невозможен) |
| CMH-3 | 1 | §4.4, §13/Ф0.6 | Источники squash/merge: трейлер либо валиден, либо отсутствует (прямой вызов хука + реальный squash-сценарий) |
| CMH-4 | 0 | §3 | Идемпотентность хука: повторный запуск не дублирует трейлер |
| CMH-5 | 0 | §3 | Без `metronome.devId` хук не вмешивается (коммит чистый) |

### 6.6 pre-push (`test_hooks_push.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| PSH-1 | 0 | §4.6 | Удаление защищённой ветки → блок (rc push ≠ 0) |
| PSH-2 | 0 | §4.6 | Force (non-FF) в защищённую → блок |
| PSH-3 | 0 | §4.6, §6.3 | FF-пуш в защищённую проходит — фиксирует честную «софт»-природу инварианта main-green |
| PSH-4 | 0 | §4.6 | Создание ещё не существующей защищённой ветки (remote zero) проходит — как задокументировано |
| PSH-5 | 4 | §6.1, §13/Ф2.3 | (только если T4.2 реализован) push/merge в protected без APPROVE-вердикта → блок; с вердиктом → проходит |

### 6.7 claim.py — unit (`test_claim_unit.py`; импорт из sandbox `kit/tools/claim.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| CU-1 | 0 | §5.4 | `decide`: free / held_by_self / held_by_other / expired |
| CU-2 | 0 | §5.4 | `carry_over`: prev_owners, head/progress |
| CU-3 | 0 | §5.4 | `is_expired`: ttl<=0, битый timestamp, нет stamp |
| CU-4 | 0 | §5.4 | `parse_claims`: `_`-шаблоны и битый JSON пропускаются |
| CU-5 | 0 | §5.4 | `_valid_task_id`: пути/`..`/`_`-префикс → ValueError |
| CU-6 | 1 | §5.4, §13/Ф0.8 | `_is_contention` классифицирует по семплам stderr (см. §7.7): гонка → True; branch protection / pre-receive declined / сеть → False |
| CU-7 | 1 | §5.4, §13/Ф0.8 | Исчерпание ретраев → rc CONTENDED (ожидаемо 3; финальное значение — `spec_cli.md`), не RC_HELD и не RC_ERROR |

### 6.8 claim.py — e2e (`test_claim_e2e.py`; bare-remote, два клона)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| CE-1 | 0 | §2, §3 | Happy path: init → claim → status → heartbeat → release → status(свободна) → list → reap(ttl=1+sleep). Фиксирует CAS-механику и «рабочее дерево не трогается» (`git status --porcelain` пуст после всех операций) |
| CE-2 | 0 | §2 | Claim занятой задачи → `HELD_BY_OTHER`, rc=2 |
| CE-3 | 0 | §5.4 | Heartbeat при незапушенной ветке → предупреждение, `head` не пишется |
| CE-4 | 1 | §5.4, §13/Ф0.8 | Push-отказ не-гонки (pre-receive declined на bare) → RC_ERROR с сообщением об ошибке push, НЕ «занято» |
| CE-5 | 1 | §5.4, §13/Ф0.8 | Takeover просроченной: владелец B, ветка по политике нового владельца (не наследуется), prev_owners=[A], checkpoint/progress перенесены; takeover `--force` активной лизы → TAKEN_OVER |

### 6.9 Гонки (`test_claim_race.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| RCE-1 | 0 | §2, §13/Ф4 | Два клона одновременно claim одну задачу (3 итерации): ровно один `CLAIMED` rc=0, второй `HELD_BY_OTHER` rc=2; в реестре один владелец |
| RCE-2 | 0 | §2, §3 | Одновременный init двух клонов: оба rc=0 («уже существует»), ветка ровно одна |

### 6.10 CLI (`test_cli_cycle.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| CLI-1 | 2 | §15, T2.1 | Полный цикл без чтения доков: start → task new → take → heartbeat → verdict new → merge → release; вывод каждой команды завершается строкой `next: …` |
| CLI-2 | 2 | §15, T2.1 | Идемпотентность: повторный take/start/status не ломают состояние и не дублируют артефакты |
| CLI-3 | 2 | §15, T2.2 | `.metronome/state/state.json` (путь — spec_layout §6) машиночитаем и актуален после каждой операции (валидный JSON, поля по `spec_cli.md`) |
| CLI-4 | 3 | §14, spec_i18n §8.11 | Полный цикл (как CLI-1) при `lang=ru`: rc и машинные токены (`CLAIMED`, `HELD_BY_OTHER`, `next:` …) идентичны `lang=en` — контракт CLI не зависит от языка |

### 6.11 doctor (`test_doctor.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| DR-1 | 5 | §6.5, §13/Ф3.1–3.2 | Холодный клон (машина B): doctor до любой работы детектирует «хуки не активны» + отсутствующий dev-id, not green (rc≠0), печатает готовые команды |
| DR-2 | 5 | §13/Ф3.3, T5.1 | После выполнения напечатанных doctor-ом команд (devId/email/hooksPath/PROJECT.md) doctor становится green |

### 6.12 Профили и язык (`test_profiles_lang.py`; состав — spec_layout §7.2, кейсы — spec_i18n §8)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| PROF-1 | 3 | §7.7, §13/Ф1.3 | `lite`: блок без секций протокола задач/вердиктов/реестра; CLI, hooks, CORE, SETUP; шаблоны PROJECT/device.sample/protected; НЕТ task-card/verdict, claim.py, METHODOLOGY/ROLES/COORDINATION, `state/claims/`; lifecycle install→status→update→uninstall проходит |
| PROF-2 | 3 | §7.7, §13/Ф1.3 | `standard` (дефолт fresh, spec_layout §7.3): монотонное надмножество lite + METHODOLOGY/ROLES + шаблоны task-card/verdict + секции задач/вердиктов; БЕЗ реестра (нет claim.py, COORDINATION, dev-ids); lifecycle проходит |
| PROF-3 | 3 | §7.7, §13/Ф1.3 | `full`: надмножество standard + реестр (claim.py, COORDINATION, посев dev-ids, `state/claims/`, строка `claims` в protected); lifecycle проходит |
| PROF-4 | 3 | §4.1, §13/Ф1.1 | В каждом профиле правка user-owned (PROJECT.md, `config/*`) переживает update (U1) |
| PROF-5 | 3 | spec_layout §7.3 | Смена профиля (full → standard): M-зона заменена (claim.py исчез), U-зона не тронута (`config/dev-ids.txt` остаётся); манифест отражает новый профиль; update без флага сохраняет профиль |
| PROF-6 | 3 | spec_layout §7.3 | Дефолты: свежая установка → standard; миграция → full (совместно с LIF-5) |
| LANG-1 | 3 | §14, spec_i18n §8.1 | `install . lang=en`: `docs/en/` есть, `docs/ru/` нет; `manifest lang=en`; блок и CORE — en; кириллица-скан установленного en-набора пуст |
| LANG-2 | 3 | §14, spec_i18n §8.2 | `install . lang=ru`: `docs/ru/`; блок ru (кириллица ожидаема); `manifest lang=ru` |
| LANG-3 | 3 | §14, spec_i18n §8.3 | Fresh `install` без `lang=` → `en` (канон) |
| LANG-4 | 3 | §14, spec_i18n §8.4 | `update` без `lang=` сохраняет язык, не переключает; `metronome upgrade` также сохраняет |
| LANG-5 | 3 | spec_i18n §8.5 | `update lang=<другой>`: набор заменён, ровно один `docs/<lang>/`, напечатано «lang switched» |
| LANG-6 | 3 | spec_i18n §8.6 | Legacy-установка (манифест без `lang`) + `update` → `lang=ru`, доки в `docs/ru/`, явное сообщение о предположении |
| LANG-7 | 3 | spec_i18n §8.7 | Неподдерживаемый `lang=xx` → отказ (rc≠0) со списком поддерживаемых |
| LANG-8 | 3 | spec_i18n §8.8 | `metronome lang` печатает язык из манифеста; рассогласование `manifest.lang` ↔ дерево → предупреждение |
| LANG-9 | 3 | §14, spec_i18n §7.2/§8.9 | Паритет en↔ru (`tests/parity.py`): полнота пар, код-блоки байт-в-байт (после CRLF→LF), инлайн-код, заголовки, пути/ссылки — зелёный на дереве kit; умышленный дрейф (фикстура: изменён код-блок в ru) — красный |

### 6.13 Документация (`test_docs_integrity.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| DOC-1 | 1 | §5.1–5.3, §7.6, §13/Ф0.3–0.5, Ф0.7 | Все пути `.metronome/…`, `agents/…`, `claims/…`, упомянутые в README, AGENTS-BLOCK, kit/docs/en, kit/PROJECT, kit/templates/en, существуют в дереве после свежего install (висячая ссылка = красный тест). Скан — по en-канону; ru-пути контролирует паритет-проверка №5 (LANG-9). Канон путей и таблица дрейфов — spec_layout §6. Whitelist runtime-файлов: `.metronome/state/state.json` |
| DOC-2 | 1 | §4.3, §13/Ф0.4 | Если в COORDINATION сохранён ручной путь взятия задачи — команды из него воспроизводятся в temp-репо (rc=0) и чистятся без мусора (`git worktree list` пуст); если путь удалён (T1.5 выбрал claim.py) — тест подтверждает отсутствие ссылок (через DOC-1) |
| DOC-4 | 1 | §7.6, spec_simple_install | Пользовательские доки (`README.md`, `README.en.md`, `kit/docs/{en,ru}/{GUIDE,SETUP}.md`) используют ровно один подвижный URL `.../latest/bootstrap.sh`; пин на `vX.Y.Z`/`main` в инструкциях ловится |

### 6.14 Релизная целостность (`test_release_integrity.py`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| REL-1 | 5 | §7.5, §13/Ф3.6 | `VERSION` соответствует `^\d+\.\d+\.\d+$`; CHANGELOG.md содержит секцию текущей версии с diff управляемого блока (строка `metronome:begin` внутри секции); если HEAD тегирован — тег == `v<VERSION>` |

### 6.15 Dogfood (`test_dogfood.py` + CI job `dogfood`)

| ID | Ст. | rab | Что ловит / фиксирует |
|---|---|---|---|
| DOG-1 | 5 | §7.6, §13/Ф3.6 | Read-only: репозиторий dogfoods — AGENTS.md существует с парными маркерами; `.metronome/manifest.txt` закоммичен; version манифеста == VERSION |
| DOG-2 | 5 | §7.6, §13/Ф3.6 | CI job: update поверх dogfooded чекаута идемпотентен по user-owned (`.metronome/PROJECT.md` не меняется), uninstall остатков не оставляет (§8.3) |

## 7. Сценарии (детали для реализации)

Общее: все «репо» — из `target_repo()`, «remote» — `bare_remote()`, `sh install.sh …`
запускается с cwd в самом репо (target — `.`), если не указано иное.

### 7.1 LIF-1: жизненный цикл без остатков

1. `target_repo` без AGENTS.md; `install .`.
   Ассерты: rc=0; AGENTS.md создан, ровно один `metronome:begin` и один `end`;
   `.metronome/manifest.txt` существует; hooksPath == `.metronome/hooks`.
2. `status .`: «установлен: да», версия == VERSION, блок есть.
3. Добавить пользовательский текст до и после блока в AGENTS.md; `update .`.
4. `uninstall .`.
   Ассерты: rc=0; маркеров нет; `.metronome/` нет; hooksPath не задан; файлов
   `AGENTS.md.metronome.*` нет; AGENTS.md удалён (created-mode опустел) — а в варианте
   «injected» (файл существовал до install) — пользовательский текст до/после блока цел.

### 7.2 LIF-3: update сохраняет user-owned (регрессия §4.1)

1. `install .`; заменить содержимое `.metronome/PROJECT.md` на маркер `MY REAL SPEC`.
2. `sh install.sh update .` → rc=0.
3. Ассерты: `.metronome/PROJECT.md` содержит маркер (не шаблон); в stdout есть
   «сохранён» (any_of ru/en); с layout 2 — отчёт update содержит секцию «сохранено»
   (U7). До T1.3 — красный: файл снова шаблон.

### 7.3 BLK-U1: непарный маркер (регрессия §4.2)

1. `target_repo`; AGENTS.md: строка `<!-- metronome:begin v0.1.0 -->`, пара строк,
   **без** `end`, затем пользовательский хвост `# USER IMPORTANT SECTION`.
2. `install .` → ассерты: rc≠0; хвост присутствует в AGENTS.md (содержимое файла не
   изменено); `.metronome.bak` существует и содержит оригинал; stderr содержит
   сообщение о непарном маркере. До T1.1 — красный: rc=0 и хвост исчез.

### 7.4 BLK-C1: CRLF (семейство §4.2, Windows-актуально)

1. AGENTS.md с парными маркерами, строки с `\r\n`, пользовательский хвост после `end`.
2. `update .` → блок заменён, `end` найден, хвост цел (rc=0).
3. `uninstall .` → блок удалён, хвост цел.
4. Валидация парности из T1.1 не должна ложно срабатывать на CRLF-маркерах: сценарий 7.3
   с CRLF-строками → тот же отказ без правки файла.
   Примечание для T1.1: сопоставление маркеров обязано допускать суффикс `\r`.

### 7.5 HKP-4/HKP-5: подкаталог и честность status (регрессия §4.5)

1. `target_repo`; `mkdir packages/app`; `install packages/app` → rc≠0, понятная ошибка
   про корень репозитория, `packages/app/.metronome` не создан (или полностью откачен),
   hooksPath не тронут.
2. HKP-5: `install .` в корне; удалить каталог, на который указывает
   `git config core.hooksPath` (layout 1: `.metronome/hooks`; layout 2:
   `.metronome/core/hooks`); `status .` → вывод НЕ содержит «(наш)» и сообщает, что
   хуки не активны (any_of ru/en). До T1.2 — красный: status врёт.

### 7.6 CMH: атрибуция (регрессия §4.4)

Прямые вызовы (`sh .metronome/hooks/prepare-commit-msg <msgfile> <source>`) плюс один
реальный `git commit -m`:

- CMH-1: `metronome.devId=pc-01`, `metronome.email=123456+user@users.noreply.github.com`
  → трейлер `Co-Authored-By: Agent <123456+user@users.noreply.github.com>` в коммите.
- CMH-2: devId задан, email не задан → трейлера нет вообще.
  (Инвариант: трейлер, если стоит, содержит либо `metronome.email`, либо канонический
  noreply `ID+login@…`; голый `<devId>@users.noreply.github.com` невозможен.)
- CMH-3: тот же инвариант для source=squash/merge (прямой вызов) + при наличии —
  реальный squash-сценарий.
- CMH-4/CMH-5 — текущее поведение (POSITIVE-семейство).

### 7.7 CU-6: семплы stderr для `_is_contention`

True (гонка):
`"! [rejected] claims -> claims (non-fast-forward)\nerror: failed to push some refs"`;
`" ! [rejected] claims -> claims (fetch first)"`.
False (реальный сбой — до T1.6 эти примеры дают True, тест красный):
`"! [remote rejected] claims -> claims (protected branch hook declined)\nerror: failed to push some refs"`;
`"! [remote rejected] claims -> claims (pre-receive hook declined)"`;
`"fatal: unable to access 'https://example.com/r.git/': Could not resolve host: example.com"`.

### 7.8 CE-4: сбой push ≠ «занято» (регрессия §5.4)

1. bare + clone; `claim init`; в bare положить `hooks/pre-receive` (shebang `#!/bin/sh`,
   `exit 1`, текст «protected branch hook declined»), chmod +x.
2. `claim task1 --owner A` в клоне → ассерты: rc == RC_ERROR(1); stderr содержит
   «Ошибка push»; в выводе нет `HELD_BY_OTHER`. До T1.6 — красный: rc=2 «занято».

### 7.9 RCE-1: гонка claim (POSITIVE §2)

1. bare + два клона A, B; `claim init` (один раз, в A).
2. Для task1…task3: `Popen` `claim <task> --owner agentA` (cwd=A) и
   `claim <task> --owner agentB` (cwd=B) одновременно; wait (timeout 120).
3. Ассерты на каждую итерацию: {rc} == {0, 2}; ровно один stdout `CLAIMED`, один
   `HELD_BY_OTHER`; в реестре (через `status`/чтение JSON) ровно один владелец.
Флаки-политика: CAS-инвариант детерминирован; при падении — разбираться, не ретраить.

### 7.10 CE-5: takeover (регрессия §5.4)

1. A: `claim task1 --owner A --branch-name agent/A/task1 --ttl 1`;
   `heartbeat task1 --owner A --progress "half done"` (main запушен).
2. `sleep 2`; B: `takeover task1 --owner B`.
   Ассерты: rc=0, `TAKEN_OVER`; owner=B; branch == `agent/B/task1` (политика нового
   владельца — целевое поведение T1.6; если `spec_cli.md` зафиксирует иное, тест следует
   ей); prev_owners содержит A; progress перенесён.
3. Отдельно: активная лиза (ttl 1800) + `takeover --force` от B → `TAKEN_OVER`.

### 7.11 DR-1/DR-2: холодный клон

1. bare + repoA: `install .`, `git config metronome.devId pc-a` (+ email), заполнить
   PROJECT.md, commit (AGENTS.md + .metronome/), push main.
2. `git clone <bare> repoB`; в B: `sh .metronome/metronome doctor`.
   Ассерты (строки — по контракту `spec_cli.md`, язык en): rc≠0; упомянуты неактивные
   хуки и отсутствующий dev-id; напечатаны готовые команды.
3. DR-2: выполнить напечатанные команды (тест знает их состав: devId, email, hooksPath,
   PROJECT.md) → `doctor` rc=0, green.

### 7.12 DOC-1: сканер путей

1. Свежий `install .` в `target_repo` — эталонное дерево.
2. Источники (en-канон): README.md, AGENTS-BLOCK.md, kit/docs/en/*.md (до T3.4 —
   kit/docs/*.md), kit/PROJECT.md, kit/templates/en/* (ru-набор контролирует паритет
   LANG-9, проверки №5 — множества путей совпадают).
3. Regex: `((?:\.metronome|agents|claims)/[A-Za-z0-9_.\-/]+)`; отбросить сегменты-плейсхолдеры
   (токен содержит `<`/`>`), обрезать хвостовую пунктуацию. Голые упоминания каталогов
   (`agents/`, `claims/`) не проверяются — только пути с сегментом после слэша.
4. Каждый токен: `.metronome/<p>` и `agents/<p>` → существует в эталонном дереве;
   прочие (`kit/...`, относительные ссылки) → существуют в sandbox-копии репо.
   Whitelist (runtime-генерируемые): `.metronome/state/state.json`.
5. Известные регрессии, которые обязан ловить (трассировка — spec_layout §6, таблица
   «Было → Стало»): `.metronome/SETUP.md` (§5.2 rab), `agents/dev-ids.txt` (§5.1 rab),
   `claims/_template.json` (§5.3 rab).

### 7.13 REL-1 / DOG-1: read-only проверки репозитория

- REL-1: VERSION-формат; `grep -F "## <VERSION>" CHANGELOG.md`; внутри секции (до
  следующего `## `) есть строка, содержащая `metronome:begin`; `git tag --points-at HEAD`
  (если есть) == `v<VERSION>`.
- DOG-1: в корне репо есть AGENTS.md с парными маркерами;
  `git ls-files --error-unmatch .metronome/manifest.txt` ок; version манифеста == VERSION.

### 7.14 LANG: язык и паритет (кейсы spec_i18n §8)

Синтаксис флага — третий аргумент: `sh install.sh install . lang=en` (не `--lang`;
spec_i18n §6.1). LANG-1…LANG-8 — прямое воспроизведение кейсов §8.1–8.8 spec_i18n
(ассерты — дословно из её формулировок, включая «ровно один `docs/<lang>/`»,
«lang switched», legacy-сообщение, список поддерживаемых при отказе).
LANG-9: запуск `tests/parity.py` на дереве kit — блокер-проверки 1–5 (полнота пар,
код-блоки байт-в-байт после CRLF→LF, инлайн-код, заголовки, пути/ссылки); негативная
фикстура: изменён код-блок в ru-файле → ненулевой rc скрипта.

### 7.15 LIF-5: инварианты U1–U7 и миграция layout 1 → 2

1. Позитив (layout 2): install полным kit; правка всех U-файлов (`PROJECT.md`,
   `config/*`); фикстурой создать `state/state.json` и `state/claims/x.json` →
   `update` → ассерты U1–U7 (см. матрицу §6.2, LIF-5). Для U3: в sandbox-копии kit
   удалить M-файл → после update он исчез из `.metronome/`.
2. Миграция: install старым kit (layout 1, текущее дерево) + правка `PROJECT.md` +
   `git config metronome.devId` (legacy-путь) → заменить sandbox kit на layout-2 kit →
   `update` → ассерты: layout=2, profile=full, lang=ru; правки PROJECT.md целы;
   hooksPath → `.metronome/core/hooks`; git-config devId не удалён (legacy — судьба за
   T5.2); напечатано сообщение о миграции.

## 8. CI

### 8.1 Workflow `.github/workflows/ci.yml` (полный текст)

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]
    tags: ['v*']            # release-check fires on tag pushes too

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

# All test stages run in CI (T6.2 final): the `-m` selector is gone, so every
# `stage*` marker is exercised. Stage 4 (verdict hook) stays green because its test
# self-skips when the optional T4.2 hook is not installed.

jobs:
  lint:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --dev
      - name: ruff
        run: uv run ruff check .
      - name: py_compile
        run: |
          files=$(find kit -name '*.py' -not -path '*/__pycache__/*' | sort)
          test -n "$files"
          uv run python -m py_compile $files
      - name: sh -n
        run: |
          for f in install.sh bootstrap.sh kit/hooks/* kit/metronome; do
            [ -f "$f" ] || continue
            sh -n "$f"
          done
      # shellcheck is opt-in locally (METRONOME_SHELLCHECK=1); CI does not pretend to run it.

  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    timeout-minutes: 15
    defaults:
      run:
        shell: bash          # on windows = Git Bash: sh and git on PATH
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0      # tags are required by the REL-2 release-integrity test
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --dev
      - name: pytest
        run: uv run pytest -v

  # Dogfood on an ephemeral checkout (T5.5).
  dogfood:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - name: status green on the dogfooded repo
        run: sh install.sh status
      - name: update is idempotent for user-owned files
        run: |
          sh install.sh update
          git diff --exit-code -- .metronome/PROJECT.md
      - name: uninstall leaves no installer traces
        run: |
          printf 'y\n' | sh install.sh uninstall
          ! sh install.sh status | grep -q 'installed: yes'

  # Release gate: tag <-> VERSION <-> CHANGELOG (REL-1).
  release-check:
    if: startsWith(github.ref, 'refs/tags/v')
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - name: tag matches VERSION
        run: test "v$(cat VERSION)" = "${GITHUB_REF_NAME}"
      - name: CHANGELOG has the version section
        run: grep -F "## ${GITHUB_REF_NAME#v}" CHANGELOG.md
```

Замечания к workflow:

- Все тестовые стадии идут в CI без селектора `-m` (T6.2 final); stage4
  (verdict hook) остаётся зелёным, потому что его тест сам скипается без
  опционального T4.2-хука.
- `test` тянет теги (`fetch-depth: 0`): без них `REL-2` падает на обоих
  раннерах. `release-check` запускается на push тега (`tags: ['v*']`), это
  же стережёт STA-9.
- `lint` компилирует все `kit/**/*.py` (как STA-2) и проверяет `sh -n`
  (включая `bootstrap.sh`, как STA-1).
- shellcheck — opt-in локально (`METRONOME_SHELLCHECK=1`); в CI притворного
  шага нет.
- Экшены пиннятся мажорной версией (`@v4`/`@v5`); при желании усилить — SHA.
- Никаких сервисов: все remote — локальные пути; сеть нужна только самим
  раннерам (checkout, uv sync).

### 8.2 Локальный прогон

```
uv sync                              # один раз; .python-version -> 3.12
uv run pytest                        # всё (включая будущие стадии)
uv run pytest -m "stage0 or stage1"  # включённые стадии (минимум PR)
uv run pytest -m stage0 -v           # быстрая проверка POSITIVE-фиксаций
uv run ruff check .
```

Правило PR: локально зелёные включённые стадии (`-m "${STAGES}"` из ci.yml) + ruff.
На Windows — запускать из Git Bash.

### 8.3 Job `dogfood`

DOG-2 реализован шагами CI (не pytest): работает на эфемерном чекауте, поэтому может
изменять рабочее дерево (update/uninstall). Порядок шагов важен: status → update+diff →
uninstall+status. `git diff --exit-code -- .metronome/PROJECT.md` — это ловля §4.1 на
реальном репо.

## 9. Сверка с критериями приёмки

### 9.1 Каждый P0 из rab §4 привязан к тестам

| Пункт rab | Тесты | Комментарий |
|---|---|---|
| §4.1 update затирает PROJECT.md | LIF-3, LIF-4, LIF-5, PROF-4, DOG-2 | от временного фикса T1.3 до ownership-map T3.1 |
| §4.2 непарный маркер ест хвост | BLK-U1, BLK-P1, BLK-C1 | включая CRLF-семейство |
| §4.3 битая worktree-команда | DOC-2 (+DOC-1) | либо команда воспроизводима, либо путь удалён |
| §4.4 атрибуция | CMH-1, CMH-2, CMH-3 | валидный трейлер либо отсутствие |
| §4.5 подкаталог / status врёт | HKP-4, HKP-5 | |
| §4.6 main не защищён | PSH-1…PSH-4 (PSH-5 при T4.2) | механика хука + честная фиксация «софт»-природы; позиционные обещания README — ручная приёмка T4.1 (вне CI, §11) |

### 9.2 POSITIVE из rab §2/§3 зафиксированы

| POSITIVE | Тесты |
|---|---|
| Гонка claim: ровно один CLAIMED, второй HELD rc=2 | RCE-1, RCE-2, CE-2 |
| CAS через plumbing, рабочее дерево не трогается | CE-1 |
| set-if-unset / unset-only-if-ours для hooksPath | HKP-1, HKP-2, HKP-3 |
| Проверка остатков uninstall | LIF-1 |
| Оперируемость: git + POSIX sh + stdlib | STA-1…STA-5 |

### 9.3 Чек-лист rab §13/Фаза 4

| Требование Ф4 | Где |
|---|---|
| shellcheck для install.sh/хуков | STA-7 (+ opt-in `METRONOME_SHELLCHECK=1`) |
| ruff / py_compile для `kit/**/*.py` | STA-2, STA-3 + шаг lint |
| sh -n для скриптов | STA-1 + шаг lint |
| e2e: install→status→uninstall без остатков | LIF-1, LIF-2 |
| e2e: update сохраняет user-owned | LIF-3 |
| e2e: непарный маркер → отказ | BLK-U1 |
| e2e: гонка → ровно один CLAIMED | RCE-1 |
| e2e: doctor на «холодном» клоне | DR-1, DR-2 |
| e2e: guard подкаталога | HKP-4 |
| e2e: профили lite/standard/full | PROF-1…PROF-6 |
| Зелёный CI на каждый PR | §8 (linux + Windows Git Bash) |
| Тесты ловят регрессии §4 | §9.1 |

### 9.4 Прочие якоря

- §5.4 (эксплуатационные огрехи claim.py): CU-6, CU-7, CE-4, CE-5, LIF-4.
- §5.1–5.3 (висячие ссылки): DOC-1, DOC-2.
- §6.4 (ownership): LIF-5. §6.5 (холодный старт): DR-1/DR-2. §6.6 (uninstall): LIF-6.
- §7.5 (integrity инструкций): REL-1 + release-check.
- §7.6 (доки потребляет LLM; dogfood): DOC-1, DOG-1, DOG-2.
- §7.7 (воронка/профили): PROF-1…6. §14 (язык): LANG-1…9, STA-8, CLI-4.
  §15 (CLI/контекст): CLI-1…4.
- spec_layout §5.2 (инварианты U1–U7): LIF-5; §6 (канонические пути, таблица дрейфов):
  DOC-1; §7 (профили, дефолты, смена): PROF-1…6; §8 (миграция): LIF-5.
- spec_i18n §8 (кейсы 1–11): LANG-1…9, STA-8, CLI-4; §7.2 (паритет): LANG-9,
  `tests/parity.py`; §4.1 (кириллица-скан): STA-8.

## 10. Сопровождение и инфраструктурные оговорки

### 10.1 Правила изменений

- Матрица §6 — единственная карта «тест → rab». Новый тест = новая строка в матрице
  (PR в `works/spec_tests.md`, lane L7), затем реализация в T6.1-зоне.
- Контракты из смежных спек (состав профилей, rc-коды, флаги, строки CLI) при изменении
  синхронно отражаются в тестах той же волны.
- Строки вывода установщика проверяются через `any_of(ru|en)` (устойчивость к T3.4).

### 10.2 Инфраструктура вне lane L6 (требуется от T6.1, помечено явно)

1. **`pyproject.toml` + `uv.lock` + `.python-version`** — создаются T6.1
   (`echo 3.12 > .python-version`; `uv add --dev pytest ruff`). Минимальное содержание:

   ```toml
   [project]
   name = "metronome"
   version = "0.0.0"          # инфраструктурная версия, с VERSION не связана
   requires-python = ">=3.12"

   [dependency-groups]
   dev = ["pytest", "ruff"]

   [tool.pytest.ini_options]
   testpaths = ["tests"]
   addopts = "-ra"
   markers = [
     "stage0: зелёное сегодня (статика + POSITIVE rab §2/§3)",
     "stage1: Волна 1 (T1.1–T1.6)",
     "stage2: Волна 2 (CLI)",
     "stage3: Волна 3 (раскладка/профили/lang)",
     "stage4: Волна 4 (вердикт-хук, если T4.2 реализован)",
     "stage5: Волна 5 (doctor/uninstall/релиз/dogfood)",
   ]

   [tool.ruff]
   line-length = 100
   target-version = "py312"

   [tool.ruff.lint]
   select = ["E4", "E7", "E9", "F"]
   ```

   Правило: продукт не рефакторится под линтер; при конфликте — ослабляется конфиг
   (расширение line-length и т.п.). Пиннинг версий pytest/ruff — через `uv.lock`.
2. **`.gitattributes`**: текущие правила покрывают только `*.sh` и `kit/hooks/**`.
   Для Windows-CI обязательно добавить при появлении файла: `kit/metronome text eol=lf`
   (POSIX-sh-скрипт без расширения .sh, иначе чекаут CRLF ломает Git Bash). Рекомендовано
   также: `AGENTS-BLOCK.md text eol=lf`, `VERSION text eol=lf`.

### 10.3 Известные допущения

- rc=3 (CONTENDED) для claim.py — предположение до фиксации в `spec_cli.md` (CU-7;
  spec_cli на момент написания этой спеки ещё не готов).
- Синтаксис языкового флага зафиксирован: `lang=<en|ru>` третьим аргументом
  (spec_i18n §6.1). Синтаксис флага профиля — за T3.3 (ожидается `profile=<…>`;
  spec_layout §5.3 явно оставляет его за T3.3); тесты PROF-* параметризуются от него.
- Строки вывода CLI (en) — до фиксации в `spec_cli.md` (DR-*, LANG-8, CLI-*).
- Семантика «файлы, убранные из kit» сознательно меняется между стадиями:
  LIF-4 (stage1, защита T1.3 — сохраняются) → U3/LIF-5 (stage3, layout 2 — M-зона
  заменяется целиком, U-зона не тронута). Это план T1.3 → T3.1, не противоречие.
- BLK-C1 (CRLF) выведен из анализа `do_block_write`/`do_block_remove` (awk-сравнение
  `$0 == END` ломается на `\r`) — не значится в rab явно, но относится к семейству §4.2
  и мотивировано Windows-матрицей Ф4.
- RCE-2 (гонка init) — сверх списка Ф4: дёшево на тех же фикстурах, фиксирует
  POSITIVE-путь op_init.

## 11. Вне объёма автоматизации (осознанно)

- **Поведение живых LLM-агентов на инструкциях** (rab §7.6): dogfood-волна T5.5 — ручная
  процедура; автоматизация проверяет только её артефакты (DOG-1/2).
- **Позиционные тексты** (T4.1): «механизм vs дисциплина», отказ от языка гарантий —
  ревью-приёмка, не CI.
- **«Одно правило в одном месте»** (T3.5): частично DOC-1; полное — ревью.
- **Серверные GitHub-гарантии** (rulesets, merge queue — §7.4): недоступны без внешнего
  сервиса; локально эмулируются только pre-receive (CE-4).
- **cosign-подпись релизов** (T5.4, опция) — если появится, отдельной задачей.
- **Производительность**, покрытие мутациями, fuzzing — YAGNI.
