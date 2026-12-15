# HANDOFF — состояние и порядок работ

> Дата: 2026-12-15. Для агента, впервые открывшего репозиторий.
> Репозиторий: этот клон (путь зависит от устройства/хоста; источник правды — файлы).
> Ветка `main`; актуальный HEAD — `git log -1 --oneline`.
> **Не коммитить, не пушить и не двигать теги без явной просьбы владельца.**

## 0. Прочитай первым

Это **source-репозиторий kit'а**, а не потребительский проект. Порядок чтения:

1. Преамбула `AGENTS.md` — ценности и источник правды.
2. Этот файл — состояние и порядок следующих работ.
3. `.metronome/PROJECT.md` — команды, врата, горячие файлы.
4. `kit/docs/en/CORE.md` (канон) — правила ядра; `kit/docs/ru/CORE.md` — перевод.

`works/main_upd_plan.md` — **историческая карта** волн 0–6, не текущий бэклог.
`works/spec_*.md` — архив спек; открывай только по конкретной задаче.
`.metronome/` — dogfood-установка: вручную не редактируй. После правок `kit/`
выполни `sh install.sh update .`.

Локальный указатель возобновления (deepwork, в `.gitignore`, не коммитится):
`.slim/deepwork/metronome-main-upd/progress.md` — состояние проходов и следующий шаг.

**Следующая задача:** queued-прохода нет — простой `uninstall` закрыт, мелкие
follow-up из §4 закрыты (сессия 2026-12-15, «полировка перед релизом»). Дальше —
релиз по явному решению владельца (VERSION/CHANGELOG/тег) или A2A (отложена
владельцем). `simple-install` закрыт (проходы 1–2); тег `v0.2.4` поставлен на
`89cb00b` и запушен (CI release-check — от тега). Termux-инструкция добавлена в
`SETUP` §10 и README. Хед `.slim/deepwork/simple-install.md` (completed).

## 1. Ценности (кратко)

- **Методология долговечнее реестра.** Реестр — заменяемый backend; ценность — дисциплина.
- **Честность важнее обещаний.** Механизм, поручень и дисциплина называются своими именами.
- **Один владелец, N устройств, M агентов.** Multi-account — вне scope.
- **Английское ядро — канон**, `ru` — поддерживаемый перевод.
- **Простота.** Одна правда живёт в одном месте; новые спеки не больше, чем нужно.

Подробно: `README.md` («Для кого», «Механизм и дисциплина») и `DESIGN.md`.

## 2. Где что лежит

- `kit/` — распространяемое ядро (canonical en); `install.sh` — установщик (POSIX sh).
- `.metronome/` — dogfood-установка этого репозитория (`profile=full lang=ru`).
- `review/rab.md` — исходный аудит; `works/rab_reconcile.md` — сверка §4/§5 на момент T6.2.
- `tests/` + `.github/workflows/ci.yml` — гейты; `VERSION`, `CHANGELOG.md` — релиз.

## 3. Текущее состояние

**Сессия 2026-12-15 — схемы устройства (`DIAGRAMS.md`):**

- `kit/docs/{en,ru}/DIAGRAMS.md` — 11 человекочитаемых схем/таблиц, разделённых
  по сути: общая карта системы, три уровня kit/инструмент/проект, карта
  владения M/U/S, установка от curl до READY, один такт задачи, реестр `claims`
  и аренда, проверки merge против вердикта, поручни и стены, глобальный
  диспетчер/кэш/selfupdate, пайплайн дашборда, таблица ситуаций. Подписи схем
  на английском (en-канон), проза переведена; parity зелёный.
- `install.sh` копирует `DIAGRAMS.md` в `.metronome/docs/$lang/` во всех
  профилях; dogfood `.metronome/docs/ru/DIAGRAMS.md` синхронизирован.
- README RU/EN получили раздел «Схемы» / «Diagrams» со ссылкой на документ.
- Доказательство: parity ok; targeted docs/profiles/static/dogfood/release —
  34 passed, 1 skipped; полный `pytest` — 143 passed, 3 skipped (399.36 с).

**Сессия 2026-12-15 — переходящий тег `latest`:**

- Все пользовательские URL установки (`README.md`, `README.en.md`,
  `kit/docs/{en,ru}/{GUIDE,SETUP}.md` — 16 мест) переведены на
  `https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh`.
- Создан и запушен подвижный lightweight-тег `latest` на коммит последнего
  релиза `v0.2.4` (`89cb00b`); `latest` — алиас, релизные теги `v*` не
  двигаются. `bootstrap.sh` не меняет `DEFAULT_REF` (`v0.2.4` = `VERSION`):
  на релизном коммите он и так совпадает с `latest`; при выпуске нового
  релиза `DEFAULT_REF`/`VERSION` бампятся и `latest` переносится на новый
  релизный коммит (`git tag -f latest <release-commit> && git push --force
  origin latest`).
- DOC-4 в `tests/test_docs_integrity.py` не даёт вернуть пин `vX.Y.Z`/`main`
  в пользовательские инструкции; строка добавлена в `works/spec_tests.md`.

**Сессия 2026-12-15 — руководство для новичка + README:**

- `kit/docs/{ru,en}/GUIDE.md` — пошаговые инструкции: установка глобально и в
  проект, удаление глобально и из проекта, правильная работа, обновление и
  диагностика для Linux, Windows 11 (Git Bash) и Termux (Android).
  `install.sh` копирует GUIDE в `.metronome/docs/<lang>/`; `CORE.md` ссылается
  на него.
- `README.md` / `README.en.md` переписаны: художественное вступление
  «Представьте, что…» (оркестр/дирижёр/метроном), боли и границы, ссылки на
  GUIDE по разделам и системам, лаконичные UX-примеры (старт, один такт,
  удаление), в конце — «Осторожно: ловушки».
- Доказательство: parity ok, `test_docs_integrity` + `test_profiles_lang` +
  `test_static` — 29 passed, 1 skipped; dogfood синхронизирован.

**Сессия 2026-12-15 — мелкая полировка перед релизом:**

- `kit/tools/dashboard.py`: `--serve` отвечает `HEAD /` теми же заголовками без
  тела, `POST`/прочие методы — 405 (`Allow: GET, HEAD`), `--port` без `--serve`
  — usage error rc 2, ошибка bind — чистый `error:` + rc 1 без traceback.
  `tests/test_dashboard.py`: DASH-4/5/6/6b усилены (точные next/HTML, открытый
  stdin, таймаут чтения строк, 405/HEAD, занятый порт, sandbox env).
- `install.sh` / диспетчер: `HOME`-гард сравнивает POSIX- и Windows-форму
  пути; битый симлинк `$BIN/metronome` считается следом и удаляется. UNI-6/7
  расширены (dangling symlink, cross-format HOME).
- `works/spec_tests.md`: STA-2/8 обновлены, добавлены STA-9/STA-10, §8.1 CI
  приведён к фактическому `.github/workflows/ci.yml`; CI компилирует все
  `kit/**/*.py` и проверяет `sh -n` включая `bootstrap.sh`.
- `agents/dashboard/tasks/s1.md`: `urllib` → `http.client`; `CHANGELOG.md`
  (`## Unreleased`) и dogfood обновлены.
- Доказательство: targeted `tests/test_dashboard.py tests/test_uninstall.py
  tests/test_static.py` — 27 passed, 2 skipped; parity ok, ruff ok, syntax ok.

**Сессия 2026-12-15 — простой uninstall (`works/spec_uninstall.md` реализована):**

- `metronome uninstall [target] [--yes]` снимает артефакт проекта (M-зону и
  блок в `AGENTS.md`, возвращает `core.hooksPath`), по умолчанию — корень
  git-репо; U/S (`PROJECT.md`, `config/`, `state/`) и `agents/` сохраняются;
  идемпотентно (`already uninstalled`, rc 0); non-TTY без вопросов, на TTY один
  `y/N` (`--yes`/`-y` пропускает).
- `metronome selfuninstall [--yes]` и `sh install.sh --global --uninstall`
  удаляют только инструмент (диспетчер + кэш), проектные установки не трогают;
  один код — `do_uninstall` и `do_global_uninstall` в `install.sh`, диспетчер
  делегирует к кэшу, `kit/metronome` (через `exec`) — к `METRONOME_KIT_DIR` или
  кэшу; опасные `METRONOME_SHARE`/`METRONOME_BIN` (пусто, относительные, `..`,
  `/`, корень диска, `$HOME`) отвергаются до `rm` (rc 1).
- Доказательство: `tests/test_uninstall.py` UNI-1..12; полный `pytest` —
  142 passed, 3 skipped (482 с); targeted (lifecycle/block/hooks/profiles/
  global/docs) — 53 passed; parity ok, ruff ok, syntax ok, doctor READY.
  Oracle gate attempt 2 — APPROVE.
  Спека `works/spec_uninstall.md` помечена implemented; контракт CLI —
  `works/spec_cli.md` §6.13; docs SETUP en/ru, README RU/EN, CHANGELOG
  `## Unreleased`; dogfood синхронизирован (`sh install.sh update .`).

**Сессия 2026-12-14 — Termux-инструкция + постановка uninstall (docs-only):**

- `kit/docs/en|ru/SETUP.md` §10 — установка на Termux: проект в `~`, не на
  `/sdcard`; `pkg install -y git curl` (и `python` для `full`); клон kit или
  однострочник по тегу; `init` на втором устройстве; глобальный `--global` и
  `PATH`. README RU/EN ссылается на §10; parity ok.
- `works/spec_uninstall.md` — queued-спека простого/автоматического снятия
  (проект + инструмент, идемпотентность, non-TTY, guard-пути, тесты UNI-*).
  Запись в HANDOFF §4.
- Причина: у проекта uninstall есть (`install.sh uninstall`), но диспетчер
  его не отдаёт, а у глобального инструмента команды снятия не было — только
  ручные `rm`; теперь это явная работа, а не догадка.

**Сессия 2026-12-14 — упрощение установки, проход 2 (глобальный инструмент):**

- `install.sh --global` собирает user-level инструмент: кэш
  `${METRONOME_SHARE:-~/.local/share/metronome}/kit/<version>/` (temp→swap→
  `current`, атомарно) и диспетчер `${METRONOME_BIN:-~/.local/bin}/metronome`
  (temp+mv). Без sudo, без системных каталогов; PATH-подсказка — одна строка.
  `--global` отвергает `--dry-run/--commit/--push`; без соседнего `kit/` —
  честный отказ с подсказкой на `bootstrap.sh`.
- `bootstrap.sh` — единый сетевой вход (проект и `--global`): `DEFAULT_REF`
  запечён и равен `VERSION` (сейчас `v0.2.4`), клон сверяет тег↔`VERSION`,
  `--ref main` — явный opt-in, `--from` — офлайн/тесты, флаги установки
  пробрасываются.
- Диспетчер: вне проекта — `install`/`update`/`selfupdate`/`version`/`help`;
  внутри `.metronome`-проекта — forward-by-default в `.metronome/metronome`
  (включая `init`, `board`, `task`); `upgrade` берёт путь кэша; `version`
  показывает версии инструмента и проекта (и дрейф); `selfupdate` сортирует
  теги численно (`v0.10.0 > v0.9.0`), `--check` печатает выбор, `--from`
  офлайн. `install/update` с флагом/`key=value` первым токеном берут корень
  репо (работа из подкаталога).
- Исправлен баг, найденный GLB-3: диспетчер дублировал команду (`board board`).
- Доказательство: `tests/test_global.py` GLB-1..11 (temp-HOME, без сети,
  реальный `~/.local` не трогается); полный прогон 130 passed, 2 skipped;
  parity/STA/REL/DOG зелёные. Реальная установка на win-main:
  `sh install.sh --global` → `~/.local/bin/metronome version` = 0.2.4.
- Oracle: pass-2 gate attempt 1 NOT READY (P1: `DEFAULT_REF=v0.2.3` указывал на
  тег без `bootstrap.sh`/`--global`) → бамп `VERSION`/URL до 0.2.4, атомарная
  запись диспетчера, GLB-10/11 → attempt 2 **APPROVE**.
- Релиз `v0.2.4`: аннотированный тег на `89cb00b`, запушен; локально REL-1/REL-2/
  DOG зелёные, CI от тега — release-check. CHANGELOG `## 0.2.4 — 2026-12-14`,
  dogfood manifest/marker 0.2.4.

**Сессия 2026-12-14 — упрощение установки, проход 1 (device init + one-step install):**

- `install.sh install` теперь сам настраивает устройство: генерирует id
  (`brisk-otter-42`), берёт email из git (local→global→TTY), заполняет
  `PROJECT.md` (детект стека), ставит `core.hooksPath` при свободном слоте и
  прогоняет `doctor`; затем предлагает коммит/пуш (`--commit`, `--push`,
  `--no-init`, `--no-fill`, `--id=`, `--email=`). Коммит — pathspec
  `.metronome AGENTS.md` и только в основную ветку; пуш не роняет установку.
- Новая CLI-команда `metronome init [--id --email --project --no-fill --force]`:
  идемпотентно создаёт `config/device`, регистрирует dev-id (`full`), заполняет
  `PROJECT.md` (кастомный не трогает; `--project` делает `.bak`), ставит
  `core.hooksPath` на холодном клоне и доводит до `READY`.
- `init` только для `install`, не для `update`/`migrate` (U/S ownership).
  Иностранный `core.hooksPath` — по-прежнему warn+NOT_READY, но `install`
  завершается rc0 и всё равно печатает подсказку коммита (rc4 остаётся вратами
  `doctor`/`start`).
- **Exec-бит переживает Windows-коммит:** `--commit` пинит `--chmod=+x` для
  `.metronome/metronome` и `core/hooks/` в индексе; `init` восстанавливает
  `+x` на клоне. Без этого POSIX-клон Windows-коммита получал 0644 и тихо
  неисполняемые хуки при `doctor [ok]`. Пин — INIT-11 (`ls-files -s` 100755).
- `--project` пересобирает авто-блок, а не копит дубликаты; `.bak` сохраняется.
- Доказательство: `tests/test_init.py` INIT-1..11; полный прогон 120 passed,
  2 skipped. Parity/STA/DOC-1 зелёные; dogfood `sh install.sh update .` + device
  `win-main`, doctor READY.
- Детали — `CHANGELOG.md` (`## Unreleased`). Спека: `works/spec_simple_install.md`.

**Сессия 2026-12-14 — пользовательская документация + постановка следующей задачи:**

- `README.md` переписан под пользователя и переведён в `README.en.md`; вверху
  переключатель RU/EN (русский по умолчанию); топики сворачиваемые. Уточнены
  Git Bash («входит в состав Git for Windows») и профили `lite/standard/full`
  (таблица: что включает и какие команды доступны). Детали — `CHANGELOG.md`
  (`## Unreleased`).
- Поставлена следующая задача (queued): упрощение установки и первого запуска —
  спека `works/spec_simple_install.md`. Целевой путь — **глобальная команда
  `metronome`** (`metronome install` в проекте, `metronome init` на устройстве);
  решения по дефолтам и дизайн — в §7/§10 спеки.

**v0.2.3 (2026-12-13) — релиз по явному решению владельца:** router ≤15 строк
(волна r1), внешний рендер дашборда (d1), follow-up + STA-10 (f1), `--serve`
(s1) упакованы в релизную секцию CHANGELOG с реальным diff управляемого блока;
тег `v0.2.3` — на merge-коммите волны r23.

Волны 0–6 структурно закрыты, но не все их критерии выполнены; остатки перечислены
в §5. Приёмка T6.2 была самоприёмкой, поэтому следующие шаги начинаются с
восстановления доверия к релизу и с реального прогона методологии.

Проход наведения порядка (2026-12-11) приводит документы к реальности:

- `AGENTS.md` получил user-owned преамбулу: source-репозиторий, ценности, источник
  правды, запрет ручной правки `.metronome/`.
- `works/main_upd_plan.md` помечен как историческая карта; этот файл — оперативный.
- Профильные документы больше не обещают `standard`/`lite` того, чего в них нет:
  `dev-ids.txt`, `COORDINATION.md`, `claim.py`, `task take` — только `full`.
- Убрана host-specific строка про `write` из `CORE.md`; `COORDINATION.md` знает rc 3
  (`contended`); `DESIGN.md` больше не называет ручную git-процедуру каноном.
- `metronome start` при отсутствии карточек предлагает создать карточку, а не искать
  несуществующий каталог.
- Merge-гейт больше не принимает вердикт с `REJECT`; неудачный squash-commit не даёт
  ложный `MERGED`.
- Вердикт привязан к содержимому: `merge` отклоняет коммиты после проверенного SHA,
  если они трогают не-`agents/` пути, и сверяет patch-id проверенного дифа с
  squash-дифом. Инвариант «что проверили, то и влили» проверяется после squash.
- `REL-2` проверяет все теги `v*`, а не только тег на HEAD; legacy-тег без `CHANGELOG`
  обязан быть описан в текущем `CHANGELOG`. `DOC-3` проверяет first-run `standard/en`.
- В CI убран декоративный шаг shellcheck (он ничего не запускал); shellcheck остаётся
  opt-in через `METRONOME_SHELLCHECK=1`.

Проход 3 (2026-12-11) закрыл релиз и доказательство методологии:

- `v0.1.1` создан на `b7c0eab` и запушен; `v0.1.0` остался на `affb1ec`.
- Demo-волна проведена целиком: карточка `agents/demo/tasks/t1.md`, claim,
  ветка `agent/termux-01/t1`, коммит `337423a`, независимый oracle-вердикт
  APPROVE, merge `c99f9ac`, release, ветка удалена; в `state.json` есть событие
  `MERGED`, реестр пуст. Dogfood больше не формальный.
- Правка demo: `check_block_pairing` отклоняет `end` без `begin`, дубликаты и
  `end` раньше `begin`; тесты BLK-U2/U3/U4.

Проход v0.1.2 (2026-12-11) закрыл долг честности установщика и зарелизен:

- `v0.1.2` выпущен на `3a1edd5` и запушен. Проверка, запись и удаление
  управляемого блока `AGENTS.md` сведены к одной канонической семантике
  (`block_report`): отступ у `BEGIN`, хвост прозы у `END`, `BEGIN`+`END` в одной
  строке и дрейф отклоняются с бэкапом; хвостовые пробелы после `END`
  нормализуются при записи. При снятии полу-блок оставляется с предупреждением,
  а `uninstall` доводится до конца с отчётом остатков. Тесты BLK-U5..U9.
- `verdict new` пишет реальную ветку (порядок подстановок исправлен, добавлен
  флаг `--branch`, ветка выводится из `git branch --contains <sha>`) — без
  фантомного плейсхолдера; доказано ассертами в `test_cli1_full_cycle`.
- CLI реестра уважает `METRONOME_PYTHON` (venv/standalone): `full`-команды
  работают на хостах без `python3` в PATH (Windows/Git Bash).
- `install.sh`: `tar` без маскировки сбоя (временный файл вместо конвейера без
  `pipefail`); `uninstall` подтверждает на TTY (`--yes`/`-y`); `status` показывает
  дрейф версии блока. `.gitattributes` закрепляет `*.py eol=lf` — устранён
  dogfood-дрейф `kit/tools/claim.py`.

Проход v0.2.0 (2026-12-11) дал координацию и скорость и зарелизен:

- `v0.2.0` выпущен и запушен (тег на коммите релиза). CLI получил read-only
  команду `board`: обзор волны — по каждой задаче `[open]`/`[reviewed]`/`[claimed]`,
  итог «волн/задач/вердиктов/открытых», для `full` — строка кэша claim'ов, и `next:`;
  `start` печатает компактную строку `board:`. Тесты — `tests/test_board.py`.
- Тест-контур ускорен: session-scoped кэш свежей установки в `tests/conftest.py`
  (update/legacy/отказ по маркерам/чужой `core.hooksPath` — по-прежнему через
  настоящий `install.sh`). Полный прогон ~7.5 → ~6.9 мин без ослабления проверок.
- В бэклог идей добавлен единый дашборд проекта (`§4` ниже и `DESIGN.md` §8).

Проход v0.2.1 (2026-12-11) — честность ввода/вывода (патч после gate v0.2.0):

- Подстановки в карточках/вердиктах экранируются (`sed_esc`): `--zone`/`--role`,
  имя ветки и dev-id с `&`, `|`, `\` рендерятся буквально; `|` в зоне больше не даёт
  `sed: unknown option to s` и не рвёт строку `next:`.
- `metronome status` берёт версию/профиль/язык/раскладку из манифеста (истина), а не
  из устаревшего `state.json`; при расхождении печатает пометку про кэш и `doctor`.
- `start`/`board` в `standard`/`lite` ведут к карточке и её зоне записи, а не к
  недоступному `task take`; шапки хуков указывают реальный `.metronome/core/hooks/`.
- Тесты CLI-7/8/9 в `tests/test_cli_cycle.py`. По gate v0.2.0 следующая крупная
  стадия — реальная многогентная волна (≥2 устройств) + CLI-уровневые multi-device
  тесты (ядро «M агентов» проверено пока только на слое `claim.py`).

Проход v0.2.2 (2026-12-11) — координация устройств доказана на уровне CLI:

- `tests/test_cli_cycle.py`: `md1` (гонка `task take` — один `CLAIMED`, второй
  `HELD_BY_OTHER` rc2), `md2` (takeover просроченного lease с подсказкой resume),
  `md3` (сериализация двух merge на одном remote: второе устройство интегрирует
  результат первого; повторный merge → `ALREADY_MERGED`). Плюс видимость чужих
  claim'ов в `task list`/`board`.
- `COORDINATION.md` (en/ru): пошаговый проход по двум устройствам.
- Продуктовый код не менялся: стадия доказывает и документирует обещание «M агентов».

Проход v0.2.2+CI (2026-12-11) — CI приведён к зелёному:

- `.github/workflows/ci.yml`: джоб `test` теперь `actions/checkout` с `fetch-depth: 0`
  (тянет теги). Без них `REL-2` падал на обоих раннерах («expected at least one release
  tag»): `actions/checkout` по умолчанию теги не тянет. Доказательство — прогон №20 на
  `09f17f9`: `test (ubuntu-latest)` и `test (windows-latest)` — success.
- `CHANGELOG.md` — запись в `Unreleased` (инфраструктурная правка, нового тега нет).

Проход «честные врата и точная доска» (2026-12-11, коммит `8ddda97`):

- `release-check` больше не мёртв: `on.push` включает `tags: ['v*']`, push тега
  запускает workflow. `test_sta9_release_check_trigger` фиксирует триггер.
- `merge`: `ALREADY_MERGED` проверяется до требования ветки, поэтому повторная
  команда после merge (HEAD на базе вне `agent/*`) не требует `--branch`; шаблонный
  плейсхолдер решения даёт «decision is not filled», а не ложный REJECT. Доказано в
  `md3` (без `--branch`) и `CLI-10`.
- `board`: заполненный вердикт — `[approved]`/`[rejected]`; `next:` выбирается по
  решению (merge approved → разбор rejected → заполнить pending → закончить claimed).
  Доказательство — `BRD-5`.
- Dogfood синхронизирован (`sh install.sh update .`); реальный `board` теперь видит
  demo-вердикт как `[approved]`.

Проход «машинный дашборд» (2026-12-11, коммит `b0cfa68`, запушен):

- `metronome board --json` — read-only снимок: `version`/`profile`/`lang`, волны и
  задачи (`approved`/`rejected`/`pending`/`claimed`/`open`, owner+branch claim'а),
  сводные счётчики, кэш claim'ов (`full`) и `next`. `next` вычисляется общей
  функцией `board_next`, поэтому человеческий и машинный вывод не расходятся.
- `--json` — документированное исключение из «последняя строка — `next:`»: stdout
  чистый JSON, действие лежит в поле `next`. Неизвестный флаг — rc 64. Исключение
  зафиксировано в каноническом `works/spec_cli.md` (§3.3/§3.4/§5.2), а не только
  в README/HANDOFF.
- Доказательство — `tests/test_board.py::test_board_json_empty` (BRD-6),
  `test_board_json_reports_all_states` (BRD-7: все пять состояний, счётчики,
  claim `mine`+branch) и `test_board_rejects_unknown_flag` (BRD-8). Human-вывод
  не менялся.

Проход «человеческий агрегат решений» (2026-12-11, коммит `43e76d6`, запушен):

- `board` и `start` при наличии вердиктов печатают
  `verdicts: A approved, R rejected, P pending`; пустая доска лишней строки не
  получает. `board --json` не менялся.
- Контракт ошибки уточнён в `works/spec_cli.md`: чистый JSON гарантирован только
  при rc 0, при отказе потребитель сначала проверяет rc.
- Доказательство — `BRD-2/3/4/5` в `tests/test_board.py`.

Проход «внешний рендер дашборда» (2026-12-13, merge `326dfa8`):

- `kit/tools/dashboard.py` — статичный HTML-рендер снимка `metronome board --json`
  (stdlib-only, стиль `claim.py`): приоритет входа `--json-file` > piped stdin >
  автовызов CLI (пустой stdin в неинтерактивной среде — тоже автовызов); rc
  проверяется до парсинга (spec_cli §3.4/§5.2); валидация структуры (волны,
  задачи, состояния, `tasks` как список); всё содержимое через `html.escape`.
  Без `--out` при rc 0 stdout — чистый HTML (`dashboard.py > dashboard.html`
  даёт валидный файл — то же документированное исключение, что у `--json`);
  с `--out` — файл + `WROTE <path>` + финальная строка `next:`.
- Устанавливается при `profile=full` в `.metronome/core/tools/dashboard.py`
  (строка `cp` в `install.sh` build_stage рядом с `claim.py`); lite/standard
  его не получают (PROF-1/2/3/5 расширены). Язык вывода — en.
- Доказательство — `tests/test_dashboard.py` DASH-1..5 (рендер fixture с
  claims `mine` и dev-id, rc-ветка через sh-шим с chmod 0o755 — CI ubuntu,
  XSS-escaping, интеграция с установленным CLI, stdout-контракт) и
  PROF-расширения в `tests/test_profiles_lang.py`.
- Независимый oracle: REJECT → REJECT → APPROVE (3 попытки; вердикт
  `agents/dashboard/verdicts/d1.md`): закрыты claim-колонка (dev-id владельца,
  не только `mine`), фолбэк пустого stdin, exec-бит тест-шима под Linux,
  fixture по точному контракту `board --json` (branch только у `mine`).

Проход «дашборд --serve» (2026-12-13, merge `78f822a`):

- `metronome dashboard --serve [--port N]` — локальный просмотр: stdlib
  http.server, привязка **только** к 127.0.0.1; `--port` по умолчанию 8765,
  `0` — эфемерный (тесты); GET `/` рендерит свежий снимок на каждый запрос
  (`--json-file` перечитывается, CLI перезапускается), остальные пути — 404;
  ошибка источника — 500 с точной причиной (текст `error: …`) без трейсбека;
  stdin в этом режиме не читается; stdout при старте — `SERVING <url>` и
  строка `next:`; Ctrl-C — штатный rc 0; `--serve` + `--out` — usage error.
- Один источник правды рендера: `_snapshot`/`_validate` общие для one-shot и
  serve; `fail()` несёт точную причину (`SourceError`), которую 500-тело и
  one-shot rc 1 отдают одинаково. Диапазон порта 0–65535 проверен до bind.
- Доказательство — DASH-6/6b (`tests/test_dashboard.py`: эфемерный порт,
  freshness-проба, 404/500, stdout-контракт, usage-ошибки) и живые пробы
  оракула (LAN-refused, счётчик перезапусков CLI, восстановление после
  починки источника). Oracle APPROVE (`agents/dashboard/verdicts/s1.md`,
  финальный SHA `7108b6f`); merge `78f822a` (squash `abfbd0c`), ветка удалена.

Проход «A2A contract» (2026-12-11, docs-only):

- `works/spec_a2a.md` — контракт A2A v1.0: роли, `metadata.metronome`, сценарии
  (иерархия, debate, удалённые специалисты), 7 врат доверия, lifecycle и границы.
  Git/карточки/claim/вердикт/merge остаются источником правды; A2A — транспорт.
- Удалённый verdict — advisory; канонический вердикт пишет локальный доверенный
  актор после проверки SHA. Agent Card: allowlist + pinned SHA-256, JWS опционален.
- Кода, SDK и сетевых тестов нет; реализация — отдельный backlog-проход.

Точные результаты проверок — в §6.

## 4. Порядок следующих работ

**План владельца (2026-12-13):** этап 1 — router ≤15 строк; этап 2 — внешний рендер
поверх `board --json`. A2A отложена; T4.2 отклонена. Git-политика: коммит + push
каждого этапа (§6; на win-main push работает через HTTPS origin с GCM — см. §7).

Правило: **одна волна = карточка + вердикт другой роли + зелёные гейты + обновление
этого файла.** Не начинай шаг N+1, пока шаг N не принят. Не переставляй шаги без
причины, записанной здесь.

**Закрыто в pass 2 (2026-12-11), не переделывать:**

- ✅ **Вердикт ↔ squash (rab §13/Ф0.6).** `merge` отклоняет не-`agents/` коммиты
  после проверенного SHA и сверяет patch-id проверенного дифа с squash-дифом.
  Доказательство: `tests/test_cli_cycle.py::test_cli6_merge_rejects_code_after_verdict`,
  happy path — `test_cli1_full_cycle`.
- ✅ **First-run `standard/en`.** Документы профилей честны, `start` ведёт к `task new`,
  `task take` даёт явный rc 4. Доказательство: `tests/test_docs_integrity.py::test_doc3_standard_en_first_run_is_honest`.
- ✅ **REL-2.** Все теги `v*` проверяются на согласованность `VERSION`/`CHANGELOG`;
  legacy-пробел `v0.1.0` описан в `CHANGELOG`. Доказательство:
  `tests/test_release_integrity.py::test_rel2_tags_are_honest`.

**Закрыто в pass 3 (2026-12-11), не переделывать:**

- ✅ **Доверие к релизу.** `v0.1.1` поставлен на `b7c0eab` и запушен; `v0.1.0`
  остался на `affb1ec`; `REL-2` проходит (legacy-пробел описан в `CHANGELOG`).
- ✅ **Demo-волна.** Полный цикл `task new → take → verdict → merge → release`
  на реальной правке; независимый oracle APPROVE; merge `c99f9ac`; ветка удалена.
  Доказательство: `agents/demo/**` в истории, событие `MERGED` в `state.json`,
  `tests/test_block_markers.py` (BLK-U2/U3/U4), полный набор 78 passed.

**Закрыто в v0.1.2 (2026-12-11), не переделывать:**

- ✅ **Единая семантика маркеров.** `block_report` — одна каноничность для
  check/write/remove; дрейф/дубликаты/same-line отклоняются с бэкапом, хвостовые
  пробелы `END` нормализуются; полу-блок при снятии оставляется с отчётом. Тесты:
  `tests/test_block_markers.py` (BLK-U5..U9).
- ✅ **`verdict new` — реальная ветка.** Плейсхолдер больше не остаётся.
  Доказательство: ассерты ветки в `tests/test_cli_cycle.py::test_cli1_full_cycle`.
- ✅ **Детект `python`.** `METRONOME_PYTHON` override; conftest задаёт его — 6
  CLI-тестов зелёные на хосте без глобального `python3`.

**Закрыто в v0.2.0 (2026-12-11), не переделывать:**

- ✅ **Обзор доски волны.** `board` (read-only) плюс строка `board:` в `start`.
  Доказательство — `tests/test_board.py`.
- ✅ **Ускорение валидации.** Session-scoped кэш свежей установки в
  `tests/conftest.py`; полный прогон ~7.5 → ~6.9 мин, 88 passed / 2 skipped.

**Закрыто в v0.2.2 (2026-12-11), не переделывать:**

- ✅ **Многогентная координация на уровне CLI.** `md1`/`md2`/`md3` в
  `tests/test_cli_cycle.py` — гонка за задачу, takeover просроченного lease,
  сериализация двух merge с двух устройств; `COORDINATION.md` (en/ru) описывает
  проход. Это доказательство обещания «M агентов» (раньше — только слой `claim.py`).

**Закрыто в проходе «честные врата и точная доска» (2026-12-11):**

- ✅ **`release-check` достижим.** `on.push` включает `tags: ['v*']`;
  `test_sta9_release_check_trigger` не даст триггеру снова отвалиться.
- ✅ **`ALREADY_MERGED` вне `agent/*`.** Проверка идёт до требования ветки; повторный
  `merge` без `--branch` отвечает `ALREADY_MERGED`. Доказательство — `md3`.
- ✅ **Решение вердикта в `board`.** `[approved]`/`[rejected]`/`[reviewed]` (pending);
  `next:` соответствует решению; недозаполненный вердикт в `merge` — «not filled»,
  не ложный REJECT. Доказательство — `BRD-5`, `CLI-10`.

**Закрыто в проходе «машинный дашборд» (2026-12-11):**

- ✅ **Машинный срез единого дашборда.** `board --json`: все волны/задачи/состояния,
  счётчики и claims одним JSON-снимком; `BRD-6`, `BRD-7`. Внешний рендер остаётся
  возможным продолжением, не обязательством.

**Закрыто в проходе «человеческий агрегат решений» (2026-12-11):**

- ✅ **Разбивка вердиктов в человеческом обзоре.** `board`/`start` печатают
  `verdicts: A approved, R rejected, P pending` при наличии вердиктов; пустая
  доска остаётся без лишней строки. `BRD-2/3/4/5`.
- ✅ **Честный контракт `--json` при отказе.** JSON гарантирован только при rc 0;
  `spec_cli` §3.4/§5.2 требует сначала проверять rc.

**Закрыто в проходе «ускорение e2e» (2026-12-11):**

- ✅ **Параллельный pytest по умолчанию.** `pytest-xdist` в dev-группе,
  `addopts = "-ra -n auto"`, но не больше 4 воркеров через
  `pytest_xdist_auto_num_workers`; последовательный режим — `pytest -n0`. Полный
  прогон на 8 ядрах: 335 с → ~86–88 с, те же 100 passed / 2 skipped. `STA-6`
  фиксирует наличие xdist в dev-группе.

**Закрыто в проходе «точный merge» (2026-12-11):**

- ✅ **Ложный `ALREADY_MERGED`.** Проверка требует точного префикса
  `merge(<tid>):` (или конца subject), поэтому `re-merge(t1): ...` не считается
  влитой задачей. Доказательство — `CLI-11`.
- ✅ **Единый разбор решения.** `verdict_decision_lines`/`verdict_decision_line`
  используют и `board`, и `merge`; дублирование регекса убрано. Разбор якорный:
  `**REJECT**` остаётся rejected, даже если в пояснении есть `APPROVE`;
  незаполненный шаблон — pending. `CLI-5`, `CLI-10`, `BRD-5` проходят.

**Закрыто в проходе «A2A contract» (2026-12-11, docs-only):**

- ✅ **Контракт и trust-модель** — `works/spec_a2a.md` (A2A v1.0, design-only):
  роли/Agent Card, маппинг `metadata.metronome`, иерархия, debate, удалённые
  специалисты, lifecycle, 7 врат доверия.
- ✅ **Ключевые инварианты:** git — истина; без карточки работы нет; claim до
  работы; merge только после канонического вердикта; удалённый verdict —
  advisory; metadata — claims, а не факты; allowlist + pinned SHA-256 карточки.
- ⏳ **Реализация A2A** (адаптер, auth, push, тесты) — отдельный backlog-проход;
  кода, SDK и зависимостей в этом проходе нет.

**Закрыто в проходе «простой uninstall» (2026-12-15):**

- ✅ **Простое и автоматическое снятие** — `works/spec_uninstall.md`:
  `metronome uninstall [target] [--yes]` (артефакт проекта),
  `metronome selfuninstall [--yes]` (диспетчер + кэш),
  `sh install.sh --global --uninstall` (офлайн-эквивалент); идемпотентность,
  non-TTY без зависаний, guard-пути, U/S и `agents/` целы. Доказательство:
  `tests/test_uninstall.py` UNI-1..12.

**Осталось:**

1. **A2A-реализация** — отложена владельцем; отдельный проход по готовому
   `works/spec_a2a.md` (не дизайн).
2. **T4.2 verdict hook** — осознанно отклонён владельцем (advisory).

**Закрыто в проходе «мелкая полировка перед релизом» (2026-12-15):**

- ✅ **Follow-up из §4:** матрица STA в `works/spec_tests.md` синхронизирована
  (STA-2/8, добавлены STA-9/STA-10, §8.1 = фактический CI); CI компилирует все
  `kit/**/*.py` и проверяет `bootstrap.sh`; P3-хвосты s1 закрыты (сильные
  DASH-ассерты, `http.client` в карточке, HEAD/POST, bind, `--port` без
  `--serve`, stdin, таймаут). Попутно: HOME-гард cross-format, dangling symlink
  в uninstall, комментарий board в `kit/metronome`.
  Доказательство: `tests/test_dashboard.py`, `tests/test_uninstall.py`,
  `tests/test_static.py`.

**Закрыто в волне «release v0.2.3» (2026-12-13, волна r23):**

- ✅ **Релиз по явному решению владельца.** `VERSION` → 0.2.3; `CHANGELOG.md` —
  секция `0.2.3` (два пункта про дашборд консолидированы в один «Статичный
  HTML-дашборд и его сервер», DASH-1..6b) с diff управляемого блока 20→15 строк
  (REL-1). Dogfood: manifest version=0.2.3, маркер блока `metronome:begin v0.2.3`.
  Тег `v0.2.3` ставится на merge-коммит волны после merge и пушится владельцем
  (`release-check` запустится от тега); врата REL-1/REL-2/STA-9/DOG-1 зелёные.

**Закрыто в проходе «follow-up d1 + страж ≤15» (2026-12-13, волна f1):**

- ✅ **Хвосты вердикта d1 и страж r1.** CI-джоб `lint` компилирует
  `kit/tools/*.py`; DASH-1 явно ассертит `<td class="state-open">`; README
  документирует `--metronome PATH`; STA-10 — страж «AGENTS-BLOCK*.md ≤ 15
  строк» (drift-проба оракула: 16-я строка красит тест). Продуктовый код
  (kit/) не менялся. Независимый oracle APPROVE
  (`agents/followup/verdicts/f1.md`, SHA `d759768`, замечания только P3);
  merge `180418a` (squash `989eb73`), ветка удалена.

**Закрыто в проходе «router ≤15 строк» (2026-12-13):**

- ✅ **Router-блок.** `AGENTS-BLOCK.md` / `AGENTS-BLOCK.ru.md` сокращены с 20 до
  15 строк: первый хоп сжат до «start → `next:`, при `NOT_READY` — doctor»;
  Hard rules/специфика и Never — компактные пункты; профильная секция
  `metronome:profile-process` сохранена (PROF-1/2), parity en/ru и DOC-1 зелёные.
  install.sh/kit/ не менялись. Доказательство: `wc -l` = 15/15, полный прогон
  тестов, `sh install.sh update .` — dogfood-блок синхронизирован. Независимый
  oracle-вердикт APPROVE (`agents/router/verdicts/r1.md`, SHA `1f44e09`);
  merge `68cea6b` (squash `24ea78d`), ветка удалена, claim снят.

**Доказано на уровне CLI (v0.2.2):** обещание «M агентов» — раньше только слой
`claim.py`; теперь `tests/test_cli_cycle.py` (`md1`/`md2`/`md3`).

**Идеи для разработки (бэклог, не приоритет):**

- **Единый дашборд проекта.** Завершено: машинный срез (`board --json`) плюс
  внешний рендер (`kit/tools/dashboard.py`, проход 2026-12-13). Возможное
  продолжение — `dashboard --serve` (локальный HTTP-просмотр), follow-up.
- **A2A-сценарии (бэклог, не приоритет).** Контракт и trust-модель готовы —
  `works/spec_a2a.md`; реализация (адаптер, auth, push, тесты) — отдельный проход.
  A2A не заменяет git-дисциплину, claim, вердикты и merge.

## 5. Известные ограничения (не прятать)

- Установка/`init`: идентичность и `PROJECT.md` создаются автоматически, но
  `install` при иностранном `core.hooksPath` завершается rc0 с `result:
  NOT_READY` (хуки не трогаются); rc4 — врата `doctor`/`start`. Авто-блок в
  `PROJECT.md` пишется по-английски (ядро и так en-канон); значения помечены
  `(not detected)`, если стек не распознан.
- Теги: `v0.1.0` → `affb1ec` (legacy, без `CHANGELOG` в теге; пробел описан в
  текущем `CHANGELOG`), `v0.1.1` → `b7c0eab`, `v0.1.2` → `3a1edd5`, `v0.2.0` →
  `c5db574`, `v0.2.1` → `6671ce3`, `v0.2.2` → `a4305ed`, `v0.2.3` → `f59ddfb`,
  `v0.2.4` → `89cb00b`. `REL-2` проверяет согласованность каждого `v*`-тега.
- Подвижный тег `latest` — алиас на коммит последнего релиза (сейчас `latest`
  → `v0.2.4` → `89cb00b`). Он не является релизным тегом и переносится вручную
  при выпуске нового релиза; `bootstrap.sh` в релизном коммите пиннит
  `DEFAULT_REF=v<VERSION>`, поэтому установка через `latest/bootstrap.sh`
  воспроизводима и сверяет `VERSION` тега. `v*`-теги по-прежнему неизменяемы.
- `standard` по умолчанию **не содержит реестра**: `task take/heartbeat/release/list`
  требуют `full`. Это осознанный дизайн, теперь честно описанный в доках.
- Demo-волна есть (`agents/demo/**`, merge `c99f9ac`), но это одна волна; полный
  цикл проверен, популяция агентов — нет. Dogfood остаётся стендом, не витриной.
- Маркеры блока сведены к одной канонической семантике в `v0.1.2`
  (`tests/test_block_markers.py` BLK-U5..U9); плейсхолдер ветки в `verdict new`
  исправлен; дрейф версии блока виден в `status`; `--yes` у `uninstall`.
- `task release` уже чистит кэш claim'ов сразу (`claims_mine_remove` +
  `claims_others_remove` + `state_write`); прежняя оговорка HANDOFF была устаревшей.
- Инвариант «вердикт ↔ squash» обеспечен patch-id-сверкой; при конфликтах/base-дрейфе
  `merge` останавливается и требует ручного разбора (это безопасный отказ).
- Глобальный инструмент (`v0.2.4`) не прунит старые `kit/<version>/` (~MB/версию);
  прерванный `--global` может оставить `kit/.tmp.<pid>`/`<v>.old.<pid>` — работает
  дальше (`selfupdate`), но мусор не подметается. Диспетчер трактует первый
  токен-путь с `=`/`-` как флаг, а не target (трейд ради `install --dry-run` из
  подкаталога); `upgrade` вне проекта — подсказка, не команда. Checksum не
  обещается: целостность держится на пине по тегу и сверке `VERSION`.
- Снятие: проект — `metronome uninstall` / `sh install.sh uninstall`;
  инструмент — `metronome selfuninstall` / `sh install.sh --global --uninstall`.
  Оба идемпотентны (повтор → `already uninstalled`, rc 0), non-TTY не
  спрашивают, опасные `METRONOME_SHARE`/`METRONOME_BIN` (пусто, относительные,
  `..`, `/`, корень диска, `$HOME` в POSIX- и Windows-форме) отвергаются до
  удаления; висячий симлинк диспетчера считается следом; `PATH`-строка профиля
  не переписывается (только печатается).
- `dashboard --serve`: `GET /` рендерит свежую страницу, `HEAD /` — заголовки
  без тела, неподдерживаемые методы — 405, прочие пути — 404; `--port` без
  `--serve` — usage error rc 2; bind-ошибка — `error:` + rc 1 без traceback.
- Shellcheck — opt-in; в CI нет притворного шага.
- `release-check` теперь запускается на push тега (`tags: ['v*']`); джоб `test`
  тянет теги (`fetch-depth: 0`) — от этого зависит `REL-2`.
- На Termux полный pytest может превышать 60-секундные таймауты отдельных тестов;
  это флейк окружения, а не продуктовый дефект (повтор одиночного теста проходит).
- `pytest` по умолчанию параллелен (`pytest-xdist`, `-n auto` с кэпом 4 воркера);
  `-n0` возвращает последовательный режим для отладки. Каждый воркер держит свой
  session-кэш установки, e2e изолированы `tmp_path`; на 8 ядрах полный прогон —
  ~86–88 с против 335 с последовательно. Кэп 4 появился после реальных таймаутов
  git/sh при 8 воркерах на Termux; на shared CI при флейке откатиться на `-n 2`/`-n0`.
- `/_t*/` убран из `.gitignore`; `CORE.md` не содержит host-specific строк.
- `board` — read-only обзор волны (без сети); запись состояния и реестр остаются
  за `task`/`verdict`/`merge`. Вердикт показывается как `[approved]` / `[rejected]`;
  пустой шаблон — `[reviewed]` (решение не заполнено), и `next:` это учитывает.
  `board --json` — машинный срез того же состояния (claims только из кэша, без
  сетевого `task list`). Это единственное исключение из «последняя строка — `next:`»:
  JSON кладёт действие в поле `next`; при rc != 0 JSON не гарантирован — сначала
  проверяйте rc. Человеческая разбивка: `verdicts: A approved, R rejected, P pending`.
- Повторный `merge` теперь отвечает `ALREADY_MERGED` и вне `agent/*` (без
  `--branch`); проверка идёт до требования ветки и сопоставляет точный префикс
  `merge(<tid>):`, поэтому `re-merge(t1)` не срабатывает. Это закрывает прежнюю
  оговорку.
  Следствие: если вердикт уже влитой задачи позже переписать в REJECT, повторный
  `merge` всё равно ответит `ALREADY_MERGED` (записи нет, но и пересмотра нет).
- Разбор решения якорный: строка `**APPROVE** |` (REJECT удалён, разделитель
  остался) считается approved; APPROVE-вердикт, цитирующий bold `**REJECT**` в
  прозе, уходит в pending и безопасно останавливает merge с текстом «not filled».
  Осознанные края, не дефект.
- `release-check` запускается на push тега, но вместе с ним GitHub гоняет полный
  matrix `test` (ubuntu+windows) — рост CI-минут; осознанная цена честных врат.
- A2A — **контракт, не реализация** (`works/spec_a2a.md`): кода, SDK и сетевых
  тестов нет. Минор v1.0 зафиксирован, patch-дрейф — риск; глобального trust
  registry/revocation у A2A нет, поэтому доверие держится на allowlist, pinning
  SHA-256 карточки и ручном подтверждении владельца. Удалённый verdict — только
  advisory; канонический файл пишет локальный доверенный актор. Push/очередь/
  durable execution — вне контракта.

## 6. Гейты и команды

```sh
# окружение (один раз; на Windows/Git Bash venv создаётся сам через uv)
uv sync --dev                 # либо просто `uv run …` создаст .venv

# тесты — путь к venv зависит от ОС (этот хост — Windows/Git Bash):
.venv/Scripts/pytest.exe -q   # Windows / Git Bash; по умолчанию -n auto
# .venv/bin/pytest -q         # POSIX
.venv/Scripts/pytest.exe -q -n0   # последовательно, для отладки
# паритет en/ru
.venv/Scripts/python.exe tests/parity.py --root .   # (на POSIX: .venv/bin/python)
# синтаксис
sh -n install.sh && dash -n install.sh && sh -n bootstrap.sh && dash -n bootstrap.sh && sh -n kit/metronome
find kit -name '*.py' -not -path '*/__pycache__/*' | sort | xargs .venv/Scripts/python.exe -m py_compile   # (на POSIX: python3)
# dogfood
.metronome/metronome doctor
.metronome/metronome status
# синхронизация dogfood после правок kit/
sh install.sh update .
# shellcheck (opt-in)
METRONOME_SHELLCHECK=1 .venv/Scripts/pytest.exe -q -n0 tests/test_static.py::test_sta7_shellcheck
# выпуск релиза: сначала бамп VERSION/CHANGELOG/DEFAULT_REF в релизном коммите,
# затем тег vX.Y.Z; подвижный latest переносится на этот же релизный коммит
git tag -a "v${VERSION}" -m "metronome v${VERSION}" && git push origin "v${VERSION}"
git tag -f latest "v${VERSION}" && git push --force origin latest
# push (remote origin = https://github.com/Ilz84/metronome; на win-main у HTTPS
# есть credentials через Git Credential Manager — push работает через origin.
# SSH-URL ниже — запасной вариант для хостов без GCM; не меняет origin)
git push origin main && git fetch origin
# git push git@github.com:Ilz84/metronome.git main   # fallback: SSH-URL
```

DoD волны: `pytest` 0 failed; parity ok; синтаксис rc 0; `doctor` READY; CI зелёный;
нет висячих путей; правило живёт в одном месте.

**Последняя проверка (2026-12-14, тег `v0.2.4`):** аннотированный тег на
`89cb00b`, запушен (`refs/tags/v0.2.4` → commit `89cb00b`); локально REL-1/
REL-2/DOG (`-n0`) — 4 passed. GitHub Actions: push `main` на `89cb00b` — success;
прогон от тега — queued (release-check).

**Последняя проверка (2026-12-14, Termux-доки + спека uninstall, docs-only):**
`parity` — ok; `test_docs_integrity` + `test_static` + `test_release_integrity` +
`test_dogfood` — 16 passed, 1 skipped (shellcheck); dogfood `sh install.sh
update .` → `.metronome/docs/ru/SETUP.md` §10 на месте. Продуктовый код не
менялся; `works/spec_uninstall.md` — queued, не реализован.

**Последняя проверка (2026-12-15, GUIDE для новичка + README):** полный
`pytest` (default `-n auto`, кэп 4) — 142 passed, 3 skipped (412.75 с; скипы:
opt-in T4.2, shellcheck и POSIX-only pty TTY-тест). Targeted
`tests/test_docs_integrity.py tests/test_profiles_lang.py tests/test_static.py`
— 29 passed, 1 skipped; `tests/parity.py --root .` — ok (включая новые
`kit/docs/{en,ru}/GUIDE.md`); `sh -n`/`dash -n` для `install.sh`,
`bootstrap.sh`, `kit/metronome` — rc 0; `ruff check .` — ok; dogfood
`sh install.sh update .` → `.metronome/docs/ru/GUIDE.md` и `CORE.md`
синхронизированы; `doctor` — READY.

**Последняя проверка (2026-12-15, схемы устройства `DIAGRAMS.md`):** полный
`pytest` (default `-n auto`, кэп 4) — 143 passed, 3 skipped (399.36 с; скипы:
opt-in T4.2, shellcheck и POSIX-only pty TTY-тест); targeted
`tests/test_docs_integrity.py tests/test_profiles_lang.py tests/test_static.py
tests/test_dogfood.py tests/test_release_integrity.py` — 34 passed, 1 skipped.
`tests/parity.py --root .` — ok; `sh -n`/`dash -n` для `install.sh` — rc 0;
`ruff check .` — ok; dogfood `sh install.sh update .` → `docs/ru (6 files)`;
`doctor` — READY (warn registry: no python interpreter); `git diff --check` —
rc 0.

**Последняя проверка (2026-12-15, переходящий тег `latest`):** полный `pytest`
(default `-n auto`, кэп 4) — 143 passed, 3 skipped (433.82 с; скипы: opt-in
T4.2, shellcheck и POSIX-only pty TTY-тест); targeted
`tests/test_docs_integrity.py tests/test_static.py tests/test_global.py
tests/test_release_integrity.py` — 26 passed, 1 skipped. `tests/parity.py
--root .` — ok; `sh -n`/`dash -n` для `bootstrap.sh`, `install.sh` — rc 0;
`ruff check .` — ok; dogfood `sh install.sh update .` синхронизирован;
`doctor` — READY (warn registry: no python interpreter); `git diff --check` —
rc 0. Тег `latest` (lightweight) → коммит релиза `v0.2.4` (`89cb00b`),
запушен в origin; `v*`-теги не двигались.

**Последняя проверка (2026-12-15, мелкая полировка перед релизом):** полный
`pytest` (default `-n auto`, кэп 4) — 142 passed, 3 skipped (424.68 с; скипы:
opt-in T4.2, shellcheck и POSIX-only pty TTY-тест). Targeted
`tests/test_dashboard.py tests/test_uninstall.py tests/test_static.py` —
27 passed, 2 skipped; `tests/test_release_integrity.py
tests/test_docs_integrity.py tests/test_dogfood.py` — 7 passed.
`tests/parity.py --root .` — ok; `sh -n`/`dash -n` для `install.sh`,
`bootstrap.sh`, `kit/metronome` — rc 0; `ruff check .` — ok; dogfood
`sh install.sh update .` синхронизирован; `doctor` — READY (warn registry: no
python interpreter — известный фактор окружения); `git diff --check` — rc 0.

**Последняя проверка (2026-12-15, простой uninstall):** полный `pytest`
(default `-n auto`, кэп 4) — 142 passed, 3 skipped (481.86 с; скипы: opt-in
T4.2, shellcheck и POSIX-only pty TTY-тест). `tests/test_uninstall.py`
UNI-1..12 — 11 passed, 1 skipped (Windows); targeted lifecycle/block/hooks/
profiles/global/docs — 53 passed.
`tests/parity.py --root .` — ok; `sh -n`/`dash -n` для `install.sh`,
`bootstrap.sh`, `kit/metronome` — rc 0; `ruff check .` — ok; dogfood
`sh install.sh update .` → manifest/marker 0.2.4; `doctor` — READY (warn
registry offline — известный офлайн-фактор); `git diff --check` — rc 0.
Реальный `~/.local` не трогался (UNI-8).

**Последняя проверка (2026-12-14, проход 2 simple-install):** полный `pytest`
(default `-n auto`, кэп 4) — 130 passed, 2 skipped (389.57 с; скипы: opt-in
T4.2 и shellcheck). `test_global.py` GLB-1..11 (42 с), целевой набор
init/static/REL/DOG — 34 passed, 1 skipped. `tests/parity.py --root .` — ok;
`sh -n`/`dash -n` для `install.sh` и `bootstrap.sh` — rc 0; `ruff check .` — ok;
dogfood `sh install.sh update .` → manifest/marker 0.2.4; реальная глобальная
установка `sh install.sh --global` → `metronome version` = `tool: 0.2.4`,
`project: 0.2.4`; oracle gate attempt 2 — APPROVE.

**Последняя проверка (2026-12-14, проход 1 simple-install):** полный `pytest`
(default `-n auto`, кэп 4) — 120 passed, 2 skipped (373 с; скипы: opt-in T4.2 и
shellcheck). `tests/test_init.py` INIT-1..11 зелёные; `test_hooks_activation`
и регрессия LIF/doctor/board — зелёные. `tests/parity.py --root .` — ok;
`sh -n install.sh && dash -n install.sh && sh -n kit/metronome` — rc 0;
`ruff check .` — ok; dogfood `sh install.sh update .`, device `win-main`,
`doctor` — READY; `git diff --check` — rc 0.

**Последняя проверка (2026-12-13, релиз `v0.2.3`, тег на merge `f59ddfb`, запушен):**
Релизная волна r23 (коммит `638abe1`, фикс `4862a01`, merge `f59ddfb`): `pytest`
(default `-n auto`, кэп 4) на `638abe1` — 109 passed, 2 skipped (257.45 с; скипы:
opt-in T4.2 и shellcheck). Релизные врата `-n0`: REL-1, REL-2, DOG-1/2, STA-9,
STA-10 — 16 passed, 1 skip (на `4862a01`). `tests/parity.py --root .` — ok;
`sh -n install.sh && dash -n install.sh && sh -n kit/metronome` — rc 0;
`ruff check .` — ok; `doctor` — READY (`v0.2.3 profile=full lang=ru`, warn
registry offline — известный офлайн-фактор); `git diff --check` — rc 0. Dogfood:
manifest `version=0.2.3`, маркер блока `metronome:begin v0.2.3`; блок AGENTS.md
совпадает с `AGENTS-BLOCK.ru.md` минус 2 строки-маркера. Oracle: REJECT (P1:
fence «Diff управляемого блока» не был реальным дифом) → APPROVE attempt 2
(`agents/release/verdicts/r23.md`, проверенный SHA `4862a01`; P3-хвосты — fence
не байт-точный diff -u из-за `git diff --check`, §3-формулировка тега, «Never
объединены» унаследовано, предложение REL-3 «fence == текущий блок» — в
фоллоу-ап). Тег `v0.2.3` поставлен на merge-коммит `f59ddfb` и запушен;
release-check запущен от тега.
Предыдущая проверка (2026-12-13, «дашборд --serve», merge `78f822a`):
109 passed, 2 skipped (~229 с); oracle APPROVE с живыми пробами (`s1.md`).

## 7. Ограничения работы

- Горячие файлы правит только Оркестратор: `install.sh`, `kit/metronome`,
  `kit/hooks/pre-push`, `kit/hooks/prepare-commit-msg`, `AGENTS-BLOCK*.md`,
  `VERSION`, `CHANGELOG.md`.
- Не удалять `.metronome/state/` и `config/device` при отладке; не коммитить `.venv`,
  `__pycache__`, `state/`, `config/device`.
- Не менять URL/credential helper git без просьбы владельца. Реальный remote
  `origin` — HTTPS (`https://github.com/Ilz84/metronome`); на win-main push работает
  через `origin` с Git Credential Manager (проверено 2026-12-13: merge-гейт и
  `git push origin main` прошли без ручного ввода). SSH-ключ на win-main не настроен
  (`git push git@github.com:…` → Permission denied); SSH-URL — запасной вариант для
  других хостов. Сам `origin` не меняем.
- Секретов в изменениях нет.

## 8. Обновление этого файла

При закрытии волны: обнови §3 (что стало правдой), §5 (что осталось), §4 (следующий
шаг) и §6 (последние проверки). Не превращай файл в журнал: история — в git.
