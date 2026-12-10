# COORDINATION.md — параллельная работа агентов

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
    "progress": "короткая заметка «что сделано»",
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

### 3a. Хелпер (опционально)

Если в проекте доступен Python, есть готовый хелпер `.metronome/tools/claim.py`
(stdlib, без зависимостей; см. §6). Он реализует claim/heartbeat/takeover/release.

### 3b. Вручную (гарантированный путь, без зависимостей)

Работает в любом проекте — только `git`:

```sh
git fetch origin claims

# прочитать запись задачи (если есть) — занята ли
git cat-file -e origin/claims:claims/<task-id>.json 2>/dev/null && echo "задача существует — проверь ttl/владельца"

# взять временное рабочее дерево ветки-реестра
git worktree add -B _claims_tmp origin/claims
# ... создать/обновить _claims_tmp/claims/<task-id>.json (owner, branch, head, ttl) ...
git -C _claims_tmp add -A
git -C _claims_tmp commit -m "claim <task-id>"
git -C _claims_tmp push origin HEAD:claims       # отказ non-fast-forward => ЗАДАЧА ЗАНЯТА
git worktree remove _claims_tmp --force
```

Отказ push по non-fast-forward = **гонка, задача занята** (не «сеть сломалась»).
При отказе по сети/аутентификации — это ошибка, повтори, а не считай занятой.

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
- Реестр не заменяет зоны записи; при нескольких **аккаунтах** добавь обычные PR-review
  и защиту веток.

## 6. Хелпер `claim.py` (опциональный)

```sh
# один раз: создать ветку claims
python .metronome/tools/claim.py init
# взять задачу
python .metronome/tools/claim.py claim <task-id> --owner <dev-id> \
    --branch-name agent/<dev-id>/<task-id>-<topic> --ttl 1800
# держать аренду и чекпоинт
python .metronome/tools/claim.py heartbeat <task-id> --owner <dev-id> --progress "…"
# перехват просроченной (с сохранением прогресса)
python .metronome/tools/claim.py takeover <task-id> --owner <dev-id>
# список / статус / освобождение
python .metronome/tools/claim.py list
python .metronome/tools/claim.py status <task-id>
python .metronome/tools/claim.py release <task-id> --owner <dev-id>
```

Коды возврата: `0` — успех; `2` — `held_by_other` (занято, **не брать**);
`1` — ошибка (нет git, невалидный id, сеть/адрес — чинить, а не «занято»).

Переменные: `METRONOME_CLAIMS_REMOTE/BRANCH/DIR`,
`METRONOME_AGENT_NAME/METRONOME_AGENT_EMAIL` (идентичность коммитов реестра).
Заготовка записи — `claims/_template.json`.

## 7. Несколько задач на одном устройстве

Две параллельные задачи на одном ПК нельзя вести в одном рабочем дереве —
используй `git worktree` (по отдельному дереву на задачу).

## 8. Merge-сериализация

На **публичном** репозитории GitHub можно включить нативный **merge queue** — он сам
сериализует merge и держит основную ветку зелёной (Bors-NG устарел, не нужен). На
**приватном** без платного плана он недоступен — тогда дисциплина: merge только после
зелёного CI, по одному.
