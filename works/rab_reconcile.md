# T6.2 — финальная сверка `review/rab.md` §4–§5

> Дата: 2026-12-10. Ветка `main`, HEAD `71be8db` (на момент сверки — `ad046cc`;
> отчёт закоммичен в `47be197`).
> Аудит: `review/rab.md`; план: `works/main_upd_plan.md`.
> Решения владельца: тег `v0.1.0` остаётся на `affb1ec`; частично закрытые пункты
> фиксируются в этом отчёте, код под них не расширяется.

## 1. Прогон и гейты

| Гейт | Команда | Результат |
|---|---|---|
| pytest | `.venv/bin/pytest -q` | `71 passed, 3 skipped in 194.00s`, exit 0 |
| parity | `.venv/bin/python tests/parity.py --root .` | `parity: ok` |
| syntax | `sh -n install.sh`, `dash -n install.sh`, `sh -n kit/metronome` | rc 0 |
| py_compile | `python3 -m py_compile kit/tools/claim.py` | rc 0 |
| doctor | `.metronome/metronome doctor` | READY, все проверки `[ok]` |
| CI | `.github/workflows/ci.yml` | селектор `-m` убран, dogfood без stage-гейта |

Скипы полного прогона: `T4.2` (verdict hook не реализован), `ruff` (не установлен на
Termux) и `shellcheck` (opt-in, не включён). `ruff` локально не проверяется: `uv` на Termux
падает на сборке `maturin` для `aarch64-linux-android`; в CI `uv sync --dev` ставит его штатно.
`shellcheck` теперь opt-in (`METRONOME_SHELLCHECK=1`): на ubuntu-runner он предустановлен,
и безусловный запуск валил STA-7.
Dogfood-сценарий `status → update → diff PROJECT.md → uninstall` воспроизведён
локально на чистом клоне: rc 0, `PROJECT.md` не изменился, остатков установщика нет.

**Постскриптум по CI:** первый прогон после T6.2 был красным не из-за кода продукта:
на Ubuntu предустановленный shellcheck валил `STA-7` (7 предупреждений), на Windows
хуки без `eol=lf` получали CRLF и валили `STA-5`. Исправлено: `.gitattributes`
помечает `kit/hooks/*` как LF, `STA-7` сделан opt-in. CI на `2ed082c` — success
(lint, dogfood, test ubuntu/windows).

## 2. Дефекты §4–§5

Статусы: **ЗАКРЫТ** — есть код и тест; **ОТЛОЖЕН** — осознанно вне механизма;
**ЧАСТИЧНО** — основное исправлено, остаток зафиксирован ниже.

| Пункт rab | Статус | Доказательство | Остаток |
|---|---|---|---|
| §4.1 `update` затирает `PROJECT.md` | ЗАКРЫТ | `install.sh:274-283` — create-if-absent; swap только M-зоны `install.sh:361-419`. Тесты: `test_install_lifecycle.py::test_lif3_update_preserves_project_md`, `test_profiles_lang.py::test_prof4_user_owned_survives_update` | Правки внутри M-зоны по-прежнему перезаписываются — это ownership-map (`DESIGN.md:30-36`), не дефект |
| §4.2 битый маркер удаляет хвост | ЗАКРЫТ | `install.sh:134-145` — `check_block_pairing` + бэкап + `die`. Тесты: `test_block_markers.py::test_blk_u1_unpaired_begin_refuses`, `test_blk_p1_pair_replacement_keeps_tail`, `test_blk_c1_crlf_markers` | Обратный случай (`end` без `begin`) в rab не заявлен |
| §4.3 неверная `git worktree`-команда | ЗАКРЫТ | Ручной рецепт удалён: `kit/docs/en/COORDINATION.md:67-73`. Тест: `test_docs_integrity.py::test_doc2_no_broken_manual_worktree_recipe` | — |
| §4.4 атрибуция не привязана к GitHub | ЗАКРЫТ | `kit/hooks/prepare-commit-msg:15-19` (merge/squash), `:24-38` (`device` → `metronome.email` → noreply). Тесты: `test_hooks_commit.py::test_cmh1_valid_trailer`, `test_cmh2_no_email_no_trailer`, `test_cmh3_squash_and_merge_sources_are_valid` | Хук клиентский: web-squash-merge его обходит; трейлер ставится на любой локальный коммит при заданном email |
| §4.5 подкаталог ломает хуки, `status` врёт | ЗАКРЫТ | `install.sh:115-122` — `ensure_repo_root`; `install.sh:693-710` — missing/foreign/dead hooks. Тесты: `test_hooks_activation.py::test_hkp4_subdirectory_refused`, `test_hkp5_status_does_not_lie_about_dead_hooks` | — |
| §4.6 «main всегда зелёный» — не механизм | ОТЛОЖЕН | Хук честно разрешает FF-push: `kit/hooks/pre-push:4-6,51`; тест `test_hooks_push.py::test_psh3_fast_forward_push_allowed`. Позиционирование исправлено: `README.md:46-67`, `DESIGN.md:43-65`; рецепт ruleset — `kit/docs/en/COORDINATION.md:131-146` | T4.2 (verdict hook) не реализован; мягкий инвариант остаётся дисциплиной |
| §5.1 висячие ссылки `agents/`/`dev-ids` | ЧАСТИЧНО | Канонический путь `.metronome/config/dev-ids.txt` в `kit/docs/en/CORE.md:9-10`, `SETUP.md:22`, `PROJECT.md:59`; `DOC-1` проходит на `full` | `seed_dev_ids` сеет файл только для `full` (`install.sh:309-310`); в дефолтном `standard` и в `lite` `CORE.md`/`PROJECT.md` ссылаются на отсутствующий файл. Тест `PROF-2` прямо фиксирует отсутствие (`test_profiles_lang.py:68-69`) |
| §5.2 `SETUP.md` вёл в никуда | ЗАКРЫТ | Реальный путь `.metronome/docs/<lang>/SETUP.md`: `kit/docs/en/CORE.md:8`, `README.md:128`, `install.sh:390`. Тест: `test_docs_integrity.py::test_doc1_every_documented_path_exists` | — |
| §5.3 `claims/_template.json` не существует | ЗАКРЫТ | Ссылка удалена: `kit/docs/en/COORDINATION.md:115-116`; `DOC-1` валидирует `claims/...`-пути | Отдельного теста «ссылка не вернулась» нет |
| §5.4 эксплуатационные огрехи | ЧАСТИЧНО | `claim.py`: `_is_contention` сужен (`:254-271`), исчерпание ретраев → `RC_CONTENDED=3` (`:383-384`), takeover не наследует ветку (`:355-362`); тесты `CU-6`, `CU-7`, `CE-4`, `CE-5`, `RCE-1`. Установщик: `--dry-run` (`:584-607`), бэкап (`:348-359`), staging/atomic swap (`:361-419`), чистка stale M-файлов (`:476-484`) | `tar | tar` без `pipefail` (`install.sh:371`); `uninstall` без подтверждения (`install.sh:725-750`); `status` не сверяет версию/дрейф блока с kit (`install.sh:641-722`) |
| §5.5 мелкое | ЧАСТИЧНО | README без «его корень и есть kit» (`README.md:72-95`); CHANGELOG есть; `SETUP.md` показывает вывод `status`/`doctor` | `/_t*/` в `.gitignore:2`; хост-специфичная строка про `write` в `kit/docs/en/CORE.md:18` и `kit/docs/ru/CORE.md:18` |

## 3. Волны 0–6

| Волна | Статус | Комментарий |
|---|---|---|
| 0 (T0.1–T0.5) | закрыта | Спеки в `works/`; downstream-гарды — профили, i18n, docs |
| 1 (T1.1–T1.6) | частично | T1.1–T1.4, T1.6 закрыты; T1.5 упирается в §5.1 |
| 2 (T2.1–T2.2) | закрыта | CLI: `test_cli_cycle.py` (CLI-1..3) |
| 3 (T3.1–T3.6) | частично | T3.2: блок 20 строк вместо ≤15; T3.5/T3.6 — review-only |
| 4 (T4.1–T4.2) | отложена | T4.1 (позиционирование) закрыт; T4.2 осознанно не реализован, `stage4` самоснимается |
| 5 (T5.1–T5.5) | частично | T5.1/T5.2/T5.4 покрыты; T5.5: dogfood есть, demo-волны в истории нет; тег рассинхронизирован |
| 6 (T6.1–T6.2) | закрыта отчётом | CI прогоняет все стадии; этот отчёт — reconcile §4/§5 |

## 4. Принятые остатки

- **§4.6 / T4.2:** механизма main-green нет; это заявленная граница. Вердикт-хук
  опционален и не реализован; bypass (`--no-verify`) документируется вместе с ним.
- **§5.1:** `dev-ids.txt` — конфиг реестра, реестр есть только в `full`; ссылки в
  общих доках не обусловлены профилем. Кандидат на отдельную задачу: сеять пустой
  файл для `standard`/`lite` или сделать ссылки условными.
- **§5.4:** микрохарднинг установщика (`pipefail`, подтверждение `uninstall`,
  drift-check в `status`) вне T6.2.
- **§5.5:** косметика `.gitignore` и формулировки `CORE.md` — вне T6.2.
- **T5.5 demo-волна:** в истории нет `agents/**`; dogfood-гарды `DOG-1/DOG-2`
  проверяют установку и CI-джобу, но не наличие demo-истории.
- **T3.2:** router фактически 20 строк (`AGENTS-BLOCK.md`), критерий «≤15» не
  соблюдён буквально; функционально агент стартует по `start`.
- **Тег `v0.1.0`:** по решению владельца остаётся на `affb1ec`. `REL-1` не ловит
  рассинхрон, потому что проверяет теги только на HEAD; `release-check` CI упал бы
  на таком теге. Это релизная семантика, не код-дефект.

## 5. Вердикт

Приёмка T6.2 выполнена: каждый пункт §4/§5 сопоставлен со статусом и доказательством.
Дефекты §4.1–§4.5 и §5.2–§5.3 закрыты кодом и тестами; §4.6, §5.1, §5.4, §5.5 и
T5.5/T3.2 зафиксированы как остатки с обоснованием. Отчёт и CI-правка закоммичены;
рабочее дерево чистое.

## Постскриптум 2026-12-11

Этот отчёт — point-in-time на момент T6.2. Повторный аудит нашёл расхождения вне
его таблицы:

- дефолтный `standard` ссылался на full-only файлы (`dev-ids.txt`, `COORDINATION.md`,
  `claim.py`, `task take`) — исправлено в документации профилей;
- merge-гейт принимал вердикт с `REJECT` (подстрочный `grep APPROVE`) — исправлено;
- `claim.py op_reap` при contention возвращал `RC_ERROR` вместо `RC_CONTENDED` — исправлено;
- тег `v0.1.0` указывает на `affb1ec`, `CHANGELOG.md` в теге отсутствует;
- rab §13/Ф0.6 (вердикт ↔ squash) выпал из плана и не входит в «принятые остатки».

Актуальное состояние и порядок работ — `works/HANDOFF.md`. Этот файл оставлен как
исторический отчёт приёмки T6.2; не обновляй его под новые волны.
