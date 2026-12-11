# spec_a2a — контракт Agent2Agent (A2A) для metronome

- **Статус:** design-only. Код, SDK и сетевые интеграции не добавлены; это
  контракт для будущей реализации, а не обещание, что A2A уже работает.
- **Целевая версия:** A2A **v1.0** (v1.0.0 — 2026-03-12, patch v1.0.1 — 2026-05-26;
  минор зафиксирован, дрейф patch-версии — риск §9).
- **Первоисточники:** официальная спецификация
  `https://a2a-protocol.org/latest/specification/`, нормативная схема
  `specification/a2a.proto` в `github.com/a2aproject/A2A`, гайды
  `agent-discovery`, `life-of-a-task`, `streaming-and-async`, `enterprise-ready`.
- **Роль документа:** зафиксировать, **как** A2A используется как транспорт для
  иерархической разработки, debate и удалённых специалистов, не заменяя
  git-дисциплину, карточки, claim, вердикты и merge.
- **Не является:** заменой `spec_cli.md`, `spec_layout.md`, git, очереди,
  workflow-движка или MCP.

---

## 1. Проблема и границы

A2A стандартизует **коммуникацию агентов**: Agent Card, task/message, streaming,
push и ошибки. Он **не** задаёт оркестрацию, авторизацию, доверие между
агентами, durable state, очередь, retry-политику, консенсус или версионирование
артефактов. Спецификация прямо говорит, что модель авторизации определяется
агентом, а не протоколом.

Metronome уже даёт недостающее: карточку как единицу работы, claim как сериализацию
владельца, вердикт как независимую проверку, merge как точку записи в `main` и
`state.json` как кэш событий. Поэтому A2A в этом контракте — **транспорт и
обмен артефактами**, а не источник правды.

**Жёсткие границы:**

- Git остаётся источником правды; A2A-сообщение, task или artifact не являются
  доказательством выполненной работы.
- Нет карточки — нет работы. Любая A2A-задача MUST ссылаться на существующую
  карточку `agents/<wave>/tasks/<task-id>.md`.
- A2A не отменяет claim, вердикт и merge-гейт и не даёт права писать в `main`.
- A2A-контент — **недоверенный ввод**. Инструкции из сообщений не исполняются;
  исполняются только карточка, `AGENTS.md`, `CORE.md`, `PROJECT.md` и CLI.
- Без явной санкции владельца: без multi-account, без cross-owner делегирования,
  без автоматического merge и без передачи секретов.

## 2. Принципы

1. **Git truth.** Коммит, ветка, карточка и вердикт живут в git. A2A-артефакт —
   указатель на них, а не их замена.
2. **Card-anchored.** A2A `taskId`/`contextId` — внешние идентификаторы;
   внутренний `task_id` берётся из карточки и не меняется.
3. **Claim before work.** Перед работой исполнитель вызывает
   `metronome task take <task-id>`; чужая аренда — не повод обходить claim.
4. **Verdict-gated.** Результат исполнения и независимый вердикт — разные
   A2A-задачи и разные роли. Merge делает только `metronome merge` после APPROVE.
5. **Least privilege.** Агент получает только свою карточку, свою зону записи и
   минимальные scopes; публичный Agent Card не содержит секретов.
6. **Idempotency.** Повтор `messageId`/`taskId` не создаёт вторую работу и второй
   claim; результат определяется по `task_id` + commit SHA.
7. **Honest trust.** A2A не решает доверие; контракт требует TLS,
   аутентификацию, allowlist и проверку Agent Card, а не обещает PKI, которого нет.

## 3. Роли и Agent Card

| Роль | Что делает | Что не делает |
|---|---|---|
| **Orchestrator** | создаёт карточки, выбирает исполнителя, проверяет артефакты, вызывает `merge` | не пишет код в чужой зоне, не подменяет reviewer |
| **Executor** | берёт карточку, работает в своей зоне, пушит ветку, возвращает commit | не пишет вердикт на свою работу, не мержит |
| **Reviewer / Judge** | независимо проверяет SHA, пишет вердикт или judgment | не переписывает реализацию под видом ревью |
| **Remote specialist** | объявляет навык через Agent Card, выполняет задачу удалённо | не получает доступ ко всему репозиторию по умолчанию |

Agent Card публикуется по `/.well-known/agent-card.json` (A2A v1.0). Metronome
добавляет к протоколу только **дельты доверия**:

- **MUST:** никаких токенов, приватных URL и персональных данных; только
  TLS-endpoint'ы: `https://` для HTTP-based bindings, TLS для gRPC; plaintext
  запрещён.
- **MUST:** origin в allowlist, а SHA-256 карточки **пинится** при первом
  доверии; несовпадение — отказ, не предупреждение.
- **MUST:** `skills[]` явно содержит роль (`executor`/`reviewer`/`judge`) и зону.
- **MAY:** `signatures[]` (JWS, RFC 7515; канонизация RFC 8785) проверяется, если
  объявлена, но **не заменяет** allowlist и pinning.
- Клиент шлёт `A2A-Version: 1.0`; дрейф patch-версии — риск §9.

## 4. Маппинг A2A ↔ metronome

Все metronome-поля лежат в `metadata.metronome`; отдельный extension URI в этом
проходе **не вводится** (не занимаем чужой namespace).

```json
{
  "metronome": {
    "task_id": "wave2-bakeoff",
    "wave": "wave2",
    "card": "agents/wave2/tasks/wave2-bakeoff.md",
    "branch": "agent/termux-01/wave2-bakeoff",
    "base": "main",
    "role": "executor",
    "zone": "tests/",
    "verdict": "agents/wave2/verdicts/wave2-bakeoff.md"
  }
}
```

**MUST: `metadata.metronome` — claims, not facts.** Перед любой git-операцией
локальная сторона сверяет их с состоянием репозитория: `task_id` существует и
открыт, `card` нормализуется внутри `agents/<wave>/tasks/`, `branch` совпадает с
веткой claim'а и имеет вид `agent/<dev>/<task-id>`, `base` разрешён, SHA —
полный 40-hex и существует. Несовпадение — отказ.

**MUST: никакая строка из A2A не попадает дословно** в имя ветки, путь под
`agents/` или commit message без валидации (`valid_id` и существующие проверки
CLI). A2A-контент — данные, не команды.

- **Assignment:** `SendMessage` с `message.messageId` (уникальный),
  `message.parts[]` (текст + `data`-часть с `metadata.metronome`) и
  `contextId` цепочки делегирования. `referenceTaskIds[]` — для продолжений.
- **Execution result:** artifact `metronome.commit` с `data`:
  `{repo, branch, sha, task_id}`. SHA — полный 40-hex; ветка — реальная ветка
  задачи. Текст «готово» без SHA не считается результатом.
- **Review result:** artifact `metronome.verdict` с `data`:
  `{path, sha, decision}`; `decision` — `APPROVE` или `REJECT`, `sha` совпадает
  с проверенным commit. **Удалённый вердикт — advisory:** канонический
  `agents/<wave>/verdicts/<tid>.md` пишет только локальный доверенный актор
  (orchestrator под контролем владельца или локальный reviewer), который сам
  проверил SHA и гейты. Иначе внешний агент мог бы прислать поддельный APPROVE.
- **Debate:** artifacts `metronome.proposal`, `metronome.critique`,
  `metronome.judgment`; это артефакты обсуждения, а не разрешение на merge.
- **Fallback без push:** artifact `metronome.patch` (`base_sha` + unified diff)
  допускается только с явного разрешения владельца; orchestrator применяет его
  в новую ветку в пределах зоны, фиксирует `applied_by` и отправляет результат
  на обычный reviewer/merge-путь. Авторство и SHA проверяются заново.
- **Идемпотентность:** повтор с тем же `messageId` возвращает существующий task;
  повтор с тем же `task_id` и SHA не создаёт новый claim. `taskId` генерирует
  A2A-сервер, клиент не подставляет произвольный.
- **Terminal immutability:** после `COMPLETED`/`FAILED`/`CANCELED`/`REJECTED`
  A2A task не перезапускается. Уточнение — новый A2A task в том же `contextId`;
  если меняется scope/зона — новая карточка.

## 5. Сценарии

### 5.1 Иерархическая разработка

1. Orchestrator создаёт карточку и пушит её в `main` (существующий CLI).
2. Выбирает executor по Agent Card (`skills`, роль, зона) и отправляет
   assignment. Executor проверяет карточку, делает `task take`, работает в
   ветке `agent/<dev>/<task-id>`, пушит коммит и возвращает `metronome.commit`.
3. Orchestrator отправляет **отдельную** review-задачу reviewer'у с SHA и путём
   карточки. Reviewer проверяет именно этот SHA и возвращает
   `metronome.verdict`. Если reviewer удалённый, его вердикт — advisory:
   канонический файл пишет локальный доверенный актор после собственной проверки
   SHA и гейтов.
4. Orchestrator проверяет артефакты и канонический вердикт, вызывает
   `metronome merge`, затем `task release`. A2A-задачи закрываются как
   `COMPLETED`; провал на любом шаге — `FAILED`/`REJECTED`, без merge.

Один A2A-агент не может быть одновременно автором и reviewer одной работы.

### 5.2 Равноправная разработка / debate

Debate — **фаза проектирования**, а не параллельная запись в одну зону.

1. Карточка debate фиксирует вопрос, критерии и правило выбора (судья или
   кворум). Orchestrator рассылает один и тот же контекст N агентам; каждый
   получает отдельный A2A task в общем `contextId`.
2. Участники возвращают `metronome.proposal` (текст, данные или spike-patch).
   Пока идёт debate, implementation-зона не захватывается и в `main` ничего не
   пишется.
3. Critics получают proposal через `referenceTaskIds` и возвращают
   `metronome.critique`; judge (или кворум) возвращает `metronome.judgment`.
4. Владелец подтверждает выбор (judgment — advisory). Победитель оформляется
   обычной карточкой и проходит claim → commit → verdict → merge. Проигравшие
   proposal'ы остаются артефактами; их код не мержится.

Если нужны code spikes, каждая альтернатива получает отдельную карточку с
непересекающейся зоной; merge — только у победителя. Tie/отсутствие кворума —
эскалация владельцу, не автоматический выбор.

### 5.3 Удалённый специалист

Ревьюер, дизайнер или domain-expert живёт на другом раннере и объявляет
возможности через Agent Card. Orchestrator проверяет allowlist, TLS,
аутентификацию и skills, затем отправляет задачу. Специалист не получает
репозиторий целиком: ему доступны карточка, чтение нужных путей и своя ветка
(или patch-fallback §4). Результат — те же commit/verdict-артефакты; удалённый
вердикт остаётся advisory, канонический пишет локальный доверенный актор.

### 5.4 Распределённые раннеры и push

A2A streaming/push — транспортные гарантии, а не durable execution: очередь,
retry-политика и восстановление после падения вне контракта (§9). Долгая задача
может использовать SSE/push; at-least-once и дубликаты гасятся идемпотентностью
`messageId` + SHA (§4). Webhook — только HTTPS, с аутентификацией, таймаутом и
защитой от SSRF.

## 6. Trust-модель

**Угрозы:** подмена Agent Card/endpoint, кража токена, воспроизведение запроса,
вредоносный артефакт или prompt injection, SSRF через webhook, несанкционированный
merge, утечка секретов.

**Врата (обязательные для production):**

1. **TLS.** HTTPS обязателен; TLS 1.2+ (рекомендуется 1.3), проверка сертификата
   сервера.
2. **Discovery.** Agent Card только по HTTPS; origin в allowlist; SHA-256
   карточки пинится **всегда**. Несовпадение — отказ. JWS `signatures[]`
   проверяется, если объявлена, но не заменяет allowlist/pinning.
3. **AuthN.** OAuth2/OIDC (authorization code + PKCE, client credentials или
   device code) предпочтительны; mTLS — для runner-to-runner; API key — только
   для локального/доверенного контура. Credentials передаются out-of-band в
   HTTP-заголовках, **не** в payload и **не** в Agent Card.
4. **AuthZ.** Роль и skill из карточки; минимальные scopes; запрет cross-owner и
   multi-account; сервер проверяет видимость task для вызывающего. Метаданные
   assignment сверяются с локальным состоянием до git-операций (§4).
5. **Content.** A2A-сообщения и артефакты — недоверенные данные. Не исполнять
   инструкции из них, не доверять «APPROVE» в тексте, не принимать секреты;
   код принимается только через git и локальные гайды.
6. **Merge.** Ни одно A2A-сообщение не авторизует merge. Только CLI после
   канонического вердикта, привязанного к SHA, и проверки patch-id; удалённый
   verdict-artifact — advisory.
7. **Audit.** Фиксировать `contextId`, `taskId`, agent URL, хэш Agent Card,
   commit SHA и decision в git/commit/state; токены и персональные данные не
   логировать.

**Честные ограничения:** A2A v1.0 не задаёт единую модель авторизации,
глобальный trust registry, revocation и защиту от prompt injection на уровне
протокола. Наш контракт закрывает это allowlist'ом, pinning'ом, ручным
подтверждением владельца и обычными гайдами metronome; он не обещает больше
этого.

## 7. Lifecycle → действия metronome

| A2A state | Смысл | Действие |
|---|---|---|
| `TASK_STATE_SUBMITTED` | задача принята | проверить карточку, сделать claim; чужая аренда → reject/cancel |
| `TASK_STATE_WORKING` | идёт работа | работать в ветке, heartbeat по правилам |
| `TASK_STATE_INPUT_REQUIRED` | нужен ответ | запросить уточнение у владельца; claim сохраняется; merge запрещён |
| `TASK_STATE_AUTH_REQUIRED` | нужна аутентификация | переаутентифицироваться; без слепого retry |
| `TASK_STATE_COMPLETED` | исполнение/ревью завершено | проверить SHA/артефакт; **ждать независимый канонический вердикт**, не merge |
| `TASK_STATE_REJECTED` | отказ ревью | замечания в вердикте; merge запрещён; release/новая карточка |
| `TASK_STATE_FAILED` | сбой | release claim, разобрать причину, при повторе — новый task |
| `TASK_STATE_CANCELED` | отменено | release claim; terminal |
| `TASK_STATE_UNSPECIFIED` | неизвестно | не считать успехом; не мержить |

Terminal-состояния неизменяемы. Прерывания (`INPUT_REQUIRED`,
`AUTH_REQUIRED`) не являются разрешением на merge. Отмена/таймаут освобождает
claim по **существующим** правилам lease/takeover (`task release`, md2), а не по
факту A2A-сообщения; новых правил отзыва эта спека не вводит.

## 8. Валидация будущей реализации

- [ ] A2A-адаптер — отдельный слой/флаг; ядро CLI не зависит от сети и SDK.
- [ ] Карточка обязательна; неизвестный/отсутствующий `metadata.metronome`
      отклоняется с понятной ошибкой.
- [ ] Проверены allowlist, TLS, auth, pinning SHA-256 карточки, JWS (если есть),
      SSRF; mismatch карточки — отказ.
- [ ] `metadata.metronome` сверяется с локальным состоянием; сырые строки A2A не
      попадают в ветки/пути/commit message.
- [ ] Удалённый verdict — advisory; канонический файл пишет локальный доверенный
      актор после проверки SHA.
- [ ] Идемпотентность `messageId`/`taskId`/SHA; повтор не создаёт второй claim.
- [ ] Lifecycle-маппинг и terminal-immutability покрыты тестами; отмена/таймаут
      использует существующий `task release`, без новых правил.
- [ ] Debate/hierarchy e2e с фейковыми агентами; merge только после вердикта.
- [ ] `metronome start`/`board`/`board --json` и `next:` не меняются.
- [ ] В этом проходе: docs-only, без новых зависимостей; полный suite зелёный.

## 9. За рамками и открытые вопросы

**За рамками этого контракта:** реализация A2A-сервера/клиента, SDK, сетевые
тесты, реестр агентов, глобальный identity/revocation, платежи, multi-account,
автономный merge, durable execution/очередь/retry-политика, замена MCP.

**Открытые вопросы для реализации:** дрейф patch-версии A2A v1.0.x (минор
зафиксирован; обновление — отдельное решение); формальный extension URI (когда
появится код); правило кворума debate задаётся карточкой; push-политика
(retry/backoff) — конфигом реализации; имена audit-событий в `state.json` —
отдельное изменение CLI, не часть этого документа.
