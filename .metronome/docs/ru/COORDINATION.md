# COORDINATION.md — параллельная работа агентов

> Ставится только с `profile=full`. В `standard` и `lite` координация — карточки и
> зоны записи; этого файла и реестра там нет.

Механизм координации нескольких агентов над одним репозиторием **с разных
устройств**: одна задача берётся **ровно одним** агентом; прогресс не теряется при
передаче; упавший агент не блокирует очередь. Основа — отдельная git-ветка `claims`
и атомарный claim через push (**compare-and-swap**, без брокеров и без `gh`).

Конкретика (имена веток, команды среды) — в `PROJECT.md`.

## 1. Модель

- **Ветка `claims`** — единственный источник правды о том, кто что взял.
- Задача = файл `claims/<task-id>.json` в этой ветке.
- Схема записи:

  ```json
  {
    "task_id": "wave2-docs-bakeoff",
    "owner": "pc-01",
    "pc_id": "pc-01",
    "branch": "agent/pc-01/wave2-docs-bakeoff",
    "started_at": "2026-12-09T10:00:00Z",
    "heartbeat_at": "2026-12-09T10:05:00Z",
    "ttl_seconds": 1800,
    "head": "9f1c...40hex...",
    "head_branch": "agent/pc-01/wave2-docs-bakeoff",
    "progress": "short note on what was done",
    "prev_owners": ["pc-00"],
    "note": ""
  }
  ```

- `ttl_seconds` — срок аренды. Пока `heartbeat_at` свежее `ttl`, задача занята.
- `head` / `head_branch` — **чекпоинт**: последний зафиксированный коммит ветки.
  Именно отсюда продолжит принимающий.
- `prev_owners` — история передачи задачи между агентами.

**Правило heartbeat:** пока работаешь, обновляй heartbeat **не реже `ttl/2`**
(≈15 мин при ttl 1800) и **пушь свою ветку**. Иначе аренда истечёт, задачу
перехватят, и на одну зону будет два писателя — то, что механизм и предотвращает.

## 2. Почему это атомарно

Взятие задачи — это `git push origin claims`. Если между чтением и push ветку сдвинул
другой агент, git отклонит push (**non-fast-forward**) — победитель ровно один.

## 3. Как взять задачу

### 3a. CLI (канон)

Реестр — заменяемый backend за контрактом CLI (`spec_cli`). Взятие задачи —
одна команда; идентичность владельца берётся из `.metronome/config/device`:

```sh
metronome task take <task-id>
```

CLI печатает результат (`CLAIMED | TAKEN_OVER | HELD_BY_OTHER | CONTENDED`) и
строку `next:` — готовую следующую команду. Прочие операции —
`metronome task heartbeat|release|list`. Машиночитаемый обзор волн, задач и
кэша claim'ов — `metronome board --json` (чистый JSON; следующее действие — в
поле `next`).

### 3b. Низкоуровневый путь (справка)

Если CLI недоступен, ту же операцию выполняет stdlib-хелпер
`.metronome/core/tools/claim.py` (claim/heartbeat/takeover/release; см. §6) —
CLI лишь оборачивает его. Ручная git-процедура взятия (голым `git`, без хелпера)
не документируется: единственный поддерживаемый путь — CLI/хелпер
(прежняя ручная команда содержала неверный аргумент `worktree`, rab §4.3).

### 3c. Проход по двум устройствам

Два устройства делят один remote; взятие выигрывает ровно один. Устройство A
создаёт и берёт карточку; устройство B на том же remote получает особый код
возврата (`2`) и должно взять другую задачу — `task list`/`board` покажет
`owner=<A>`. Когда аренда A истечёт, следующий `take` у B — это takeover, который
продолжает с записанного чекпоинта:

```sh
# device A
metronome task new t1 --wave w1 --zone src/
git add agents/ && git commit -m "card t1" && git push origin main
metronome task take t1            # CLAIMED -> git checkout -B agent/<A>/t1 origin/main

# device B (same remote)
metronome task take t1            # HELD_BY_OTHER (rc 2) -> pick another task
metronome task list               # shows owner=<A>

# after the lease expires
metronome task take t1            # TAKEN_OVER -> continue from the checkpoint
```

## 4. Handover без потери прогресса

- Пока агент работает, он **регулярно пушит свою ветку** и обновляет heartbeat — так
  `head`/`progress` отражают реальный чекпоинт на remote.
- Просроченную задачу можно **перехватить**: новый claim **сохраняет** `prev_owners`,
  `head`, `progress` предшественника.
- Явная передача — `takeover`: переносит историю и печатает инструкцию RESUME.

## 5. Гигиена

- **Один писатель на зону** обязателен независимо от реестра (иначе merge-конфликты).
- Горячие файлы (список в `PROJECT.md`) правит только Оркестратор.
- Чужие ветки `agent/*` не трогаешь (кроме `takeover`); после `release` ветку задачи
  удаляешь — иначе `head` в реестре укажет на удалённую ветку и сломается RESUME.
- **Часы синхронизируй (NTP):** просроченность = сравнение времени; дрейф в меньшую
  сторону даёт ложный перехват живой аренды.
- Реестр не заменяет зоны записи. Сценарий нескольких учётных записей kit не
  обслуживает (см. README «Границы»).

## 6. Хелпер `claim.py` (опциональный)

Backend реестра — stdlib-хелпер `.metronome/core/tools/claim.py` (профиль full);
CLI `metronome task …` оборачивает его. Прямые вызовы (сервисный путь):

```sh
# once: create the claims branch
python .metronome/core/tools/claim.py init
# claim a task
python .metronome/core/tools/claim.py claim <task-id> --owner <dev-id> \
    --branch-name agent/<dev-id>/<task-id>-<topic> --ttl 1800
# keep the lease and checkpoint
python .metronome/core/tools/claim.py heartbeat <task-id> --owner <dev-id> --progress "…"
# take over an expired one (preserving progress)
python .metronome/core/tools/claim.py takeover <task-id> --owner <dev-id>
# list / status / release
python .metronome/core/tools/claim.py list
python .metronome/core/tools/claim.py status <task-id>
python .metronome/core/tools/claim.py release <task-id> --owner <dev-id>
```

Коды возврата: `0` — успех; `2` — `held_by_other` (занято, **не брать**);
`3` — `contended` (параллельный push выиграл гонку; повтори позже, это **не**
«занято»); `1` — ошибка (нет git, невалидный id, сеть/адрес — чинить, а не «занято»).

Переменные: `METRONOME_CLAIMS_REMOTE/BRANCH/DIR`,
`METRONOME_AGENT_NAME/METRONOME_AGENT_EMAIL` (идентичность коммитов реестра).
Схема записи реестра — §1; отдельный файл-заготовка не нужен (запись создаёт
хелпер/CLI).

## 7. Несколько задач на одном устройстве

Две параллельные задачи на одном ПК нельзя вести в одном рабочем дереве —
используй `git worktree` (по отдельному дереву на задачу).

## 8. Сериализация merge

Merge queue личному репозиторию недоступна (GitHub требует организацию-владельца),
поэтому сериализация собирается без неё:

1. **По построению:** карточки дают задачам непересекающиеся зоны записи, взятие
   задачи атомарно (§1–2) — «кто первым взял, тот и вливает»; параллельные merge
   не конфликтуют по построению.
2. **Ритуал:** merge — по одному, только после зелёных врат задачи и вердикта.
3. **Серверное усиление (по желанию владельца, вне kit'а):** правила веток
   хостинга — required status checks + linear history + запрет force-push;
   обход для владельца — через ruleset bypass.

Это дисциплина: клиент kit'а не принуждает (расклад — в README «Механизм и
дисциплина»).
