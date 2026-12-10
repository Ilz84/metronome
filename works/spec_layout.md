# spec_layout — раскладка `.metronome/`, карта владения, профили, миграция

- **Задача плана:** T0.1 (`works/main_upd_plan.md`, Волна 0, lane L7).
- **Роль документа:** источник правды по **форме** `.metronome/` для задач T1.3, T1.5,
  T3.1, T3.3, T5.1, T5.2, T0.5. Что где лежит, кто чем владеет, что перезаписывает
  `update`, как устроены профили и миграция.
- **Первоисточники требований:** `review/rab.md` §4.1, §5.1, §5.2, §6.4, §13/Ф1.1–Ф1.3,
  §12; план T0.1.
- **Зафиксированные решения (rab §12, не пересматриваются):** мы — фреймворк; гарантируем
  дисциплину; scope — один человек / N устройств / M агентов; ядро — английское;
  процедуры — в CLI.
- **Согласованные интерфейсы Волны 0 (не меняются):** верхний уровень
  `.metronome/{core,config,state,docs/<lang>}/`; CLI — `.metronome/metronome`
  (POSIX sh поверх `claim.py`).

---

## 0. Резюме (для исполнителей волн 1–3)

1. `.metronome/` делится на три класса владения: **M** (metronome-owned, заменяется
   `update` целиком), **U** (user-owned, `update` не пишет; посевы только
   create-if-absent), **S** (машинное состояние, не в git, трогается только CLI).
2. `update` пишет **только** в M-зону; `PROJECT.md`, `config/**`, `state/**` переживают
   любой `update` (закрывает rab §4.1, §6.4).
3. Пути всех ссылок канонизированы одной таблицей (§6): `config/dev-ids.txt` вместо
   `agents/dev-ids.txt`, `docs/<lang>/SETUP.md` вместо `.metronome/SETUP.md`
   (закрывает rab §5.1, §5.2). В дереве ровно один `docs/<lang>/`, равный
   `manifest.lang` (Д5 `spec_i18n.md`).
4. Профили `lite|standard|full` — воронка по оси «сколько механики»: lite — правила без
   процесса; standard — + методология (карточки, вердикты); full — + реестр claims
   (rab §13/Ф1.3, §7.7).
5. Миграция со старой (плоской) раскладки v0.1.0: детект по `layout=` в манифесте,
   перенос пользовательских данных, замена ядра, prune старых путей, бэкап-каталог,
   отчёт, откат (§8).
6. Реализуемо текущим стеком: POSIX sh + git + tar/awk/sed/grep/find (§10). Никаких
   новых зависимостей.

---

## 1. Проблема (что чиним)

| # | Дефект (rab) | Суть | Чем закрыт здесь |
|---|---|---|---|
| 1 | §4.1, §13/Ф0.2 | `update` копирует `kit/` поверх `.metronome/` целиком и затирает `PROJECT.md` шаблоном | `PROJECT.md` — класс U, посев только create-if-absent (§2, §4, §5) |
| 2 | §6.4, §13/Ф1.1 | `update` нарушает собственный принцип «один писатель на зону»: нет карты владения `.metronome/` | Карта владения — вся спека; ядро концепта в §2 |
| 3 | §5.1, §13/Ф0.4 | `agents/dev-ids.txt` не существует: реестр лежит в `.metronome/templates/`, доки ссылаются в `agents/` | Реестр переезжает в `config/dev-ids.txt`, сеется установщиком; канон путей §6 |
| 4 | §5.2, §13/Ф0.5 | `.metronome/SETUP.md` упоминается в 5 местах, реальный путь `.metronome/docs/SETUP.md` | Канонический путь `.metronome/docs/<lang>/SETUP.md`, единая таблица §6 |
| 5 | §5.4 (часть) | `update` не удаляет файлы, убранные из kit | M-зона заменяется **целиком**, а не поверх (§5.2-U3) |
| 6 | §13/Ф1.2 (частично) | деталям ядра за router-блоком нужен дом | `core/CORE.md` в дереве (§3.1); контент — T3.2 |
| 7 | §7.7, §13/Ф1.3 | нет воронки: первый экран — полная церемония | профили §7 |

Принципиальная позиция (rab §6.4): **правильный фикс — не exclude-лист «preserve
PROJECT.md», а карта владения**. Патч-список лечит симптом; карта — концепт. Временный
фикс T1.3 живёт до T3.1 и после него удаляется.

---

## 2. Принципы и классы владения

### 2.1 Классы

| Класс | Кто пишет | Судьба при `update` | В git целевого репо |
|---|---|---|---|
| **M** — metronome-owned | только установщик (`install`/`update`/миграция) | заменяется **целиком** | да |
| **U** — user-owned | пользователь (и CLI для `config/device`) | не читается и не пишется; исключение — посев create-if-absent (§2.3) | да, кроме `config/device` |
| **S** — machine state | CLI и хуки | не трогается; исключение — `state/tmp/` (§2.4) | нет (gitignore) |

Пользовательские правки в M-зоне запрещены тем же контрактом, что и правки внутри
маркеров блока: «не редактируй внутри». Кастомизация процесса — `PROJECT.md`,
`config/`, профили; глубокая кастомизация — форк kit с фиксацией версии (T3.6).

### 2.2 Правило одного писателя, применённое к самому metronome

`update` — это писатель, который обязан уважать зоны, как любой агент методологии.
Отсюда два инварианта верхнего уровня:

- **I1.** Ни один байт существующего U-файла не изменяется ни одной командой
  установщика.
- **I2.** M-зона после `update` в точности равна профильно-языковому набору kit'а
  (profile + lang): файлов старых версий не остаётся (замена, а не наслоение).

(Нумерация `U1–U7` зарезервирована за §5.2 — единственным источником для тестов;
верхнеуровневые инварианты здесь обозначены `I1/I2`, чтобы исключить коллизию.)

### 2.3 Посевы (seeds)

Посев — U-файл, эталон которого лежит в M-зоне (`core/templates/`). Правило: **create-if-absent**
— и на `install`, и на `update` (самовосстановление случайно удалённого). Существующий
файл никогда не перезаписывается. Перечень посевов закрыт и приведён в §4; добавление
нового посева — изменение этой спеки.

### 2.4 Зона `state/tmp/`

`state/tmp/` — общий scratch установщика и CLI: staging для атомарных замен (§5.4),
временные файлы команд. Контракт: содержимое не переживает завершившуюся операцию
(best-effort очистка); никто не читает его как источник правды. Это единственная часть
S-зоны, куда установщику разрешено писать.

---

## 3. Целевое дерево `.metronome/`

### 3.1 Дерево (layout = 2)

```
.metronome/
├── metronome            # [M] CLI: POSIX sh поверх core/tools/claim.py (контракт — T0.2)
├── manifest.txt         # [M] манифест установки (генерируется, §3.4)
├── .gitattributes       # [M] eol-политика скриптов
├── .gitignore           # [M] игнорирует /config/device и /state/
├── PROJECT.md           # [U] специфика проекта (заполняет пользователь)
├── core/                # [M] ЯДРО — заменяется update целиком
│   ├── CORE.md          #     детали ядра за router-блоком (исходник kit/docs/<lang>/CORE.md; контент — T3.2)
│   ├── hooks/
│   │   ├── pre-push             # защита истории защищённых веток
│   │   └── prepare-commit-msg   # атрибуция (T1.4)
│   ├── tools/
│   │   └── claim.py      #     хелпер реестра (stdlib; только full)
│   └── templates/       #     эталоны для посевов + рабочие шаблоны
│       ├── PROJECT.md   #     эталон посева .metronome/PROJECT.md
│       ├── device.sample#     эталон для config/device (копирует пользователь/doctor)
│       ├── dev-ids.txt  #     эталон посева config/dev-ids.txt
│       ├── protected    #     эталон посева config/protected
│       ├── task-card.md  #     рабочий шаблон карточки (standard+)
│       └── verdict.md   #     рабочий шаблон вердикта (standard+)
├── docs/                # [M] документация; ЕДИНСТВЕННЫЙ набор == manifest.lang
│   ├── en/              #     canonical (rab §14)
│   │   ├── SETUP.md
│   │   ├── METHODOLOGY.md   # standard+
│   │   ├── ROLES.md         # standard+
│   │   └── COORDINATION.md  # full
│   └── ru/              #     поддерживаемый перевод; тот же набор имён
├── config/              # [U] ПОЛЬЗОВАТЕЛЬ — update не пишет (кроме посевов §2.3)
│   ├── device           #     идентичность устройства (локальный, НЕ в git)
│   ├── dev-ids.txt      #     реестр устройств (в git)
│   └── protected        #     защищённые ветки, по одной на строку (в git)
└── state/               # [S] МАШИНА — не в git, update не трогает (кроме tmp)
    ├── claims/          #     локальный кэш/checkout ветки claims (full)
    ├── tmp/             #     scratch (§2.4)
    └── state.json       #     machine-readable состояние (схема — T0.2/T2.2)
```

Примечания:

- `docs/` — верхний уровень, а не `core/docs/`, потому что язык выбирается независимо
  от ядра. В `docs/` существует ровно один подкаталог `<lang>`, равный
  `manifest.lang` (Д5 `spec_i18n.md`); смена языка — замена набора, не накопление.
  Пользовательские языки — только через форк kit (T3.6), не файлы в `docs/`.
- `metronome` (CLI) — верхний уровень, не `core/`: короткий стабильный путь, на который
  ссылается router-блок («запусти `.metronome/metronome start`», rab §15).
- Каталог `agents/` (карточки, вердикты) в корне целевого проекта установщик **не
  создаёт** — минимум вторжений; он появляется с первой карточкой (Оркестратор/CLI).
  Ссылки на `agents/...` в доках — только на паттерны путей, не на конкретные файлы.

### 3.2 Структура kit и маппинг kit → `.metronome/` (что реализует T3.1)

Kit-структура — плоская, по `spec_i18n.md` §5.1 (нормативно там): языковые исходники
живут в `kit/docs/<lang>/` и `kit/templates/<lang>/`; код — в `kit/hooks/`,
`kit/tools/`, `kit/metronome`. Установщик переносит их в целевую раскладку по
маппингу ниже — это и есть «один писатель на зону» на стороне копирования:

| kit (исходник) | → `.metronome/` (цель) | класс |
|---|---|---|
| `kit/metronome` | `metronome` | M |
| `kit/.gitattributes` | `.gitattributes` | M |
| `kit/.gitignore` (новый файл) | `.gitignore` | M |
| `kit/hooks/**` | `core/hooks/**` | M |
| `kit/tools/**` (`claim.py`) | `core/tools/**` | M |
| `kit/templates/<lang>/**` | `core/templates/**` (уровень `<lang>` снимается; профильный фильтр §7) | M |
| `kit/docs/<lang>/CORE.md` | `core/CORE.md` | M |
| `kit/docs/<lang>/*.md` (кроме `CORE.md`) | `docs/<lang>/*.md` | M |
| `kit/templates/<lang>/PROJECT.md` | `PROJECT.md` | посев U |
| `kit/templates/<lang>/dev-ids.txt` | `config/dev-ids.txt` | посев U (full) |
| `kit/templates/<lang>/protected` | `config/protected` | посев U |
| — (генерируется) | `manifest.txt` | M |
| `AGENTS-BLOCK.md` / `AGENTS-BLOCK.<lang>.md` (корень репо kit'а) | блок в `AGENTS.md` целевого репо | вне `.metronome/` |

Свойства маппинга:

- Все установленные пути — ASCII и не зависят от `lang` (`spec_i18n` §5.2): вариант
  языка выбирается при копировании, рантайм-подстановок нет.
- `kit/templates/<lang>/` — источник и M-копии в `core/templates/` (рабочие шаблоны и
  эталоны посевов), и самих посевов U (create-if-absent; копируется напрямую из kit,
  поэтому шаги «посев» и «замена M» не зависят от порядка и от старого дерева).
  Шаблоны, не зависящие от языка (`device.sample`, `protected`), байт-идентичны во
  всех наборах — паритет-тест `spec_i18n` §7.2 проходит тривиально.
- Интерфейс Волны 0 «CLI `.metronome/metronome` поверх `kit/tools/claim.py`»
  выполняется буквально: kit-путь не меняется; целевой путь обёрнутого хелпера —
  `core/tools/claim.py`.

### 3.3 Форматы файлов конфигурации

`config/device` (ключ=значение, `#` — комментарий; парсится grep/sed):

```
# Идентичность устройства. Локальный файл — не коммитится.
id=pc-01
email=you@example.com
```

`config/protected` (по одной ветке на строку):

```
# Защищённые ветки: по одной на строку ('#' — комментарий).
# Читает core/hooks/pre-push.
master
main
```

`config/dev-ids.txt` — формат нынешнего шаблона `kit/templates/dev-ids.txt`
(комментарии + таблица `id  описание`), без изменений.

`.metronome/.gitignore` (M, поставляется kit'ом):

```
/config/device
/state/
```

`.metronome/.gitattributes` (M, поставляется kit'ом):

```
core/hooks/** text eol=lf
core/tools/** text eol=lf
metronome text eol=lf
```

### 3.4 Манифест

Формат прежний (`key=value`, читается `sed -n "s/^key=//p"`). Новые поля: `layout`,
`profile`, `lang`:

```
namespace=.metronome
version=<VERSION kit>
layout=2
profile=standard
lang=en
agents_md=created        # created | injected — прежние решения сохраняются
hookspath_set=yes
hookspath_previous=
```

`layout` — версия самой раскладки: даёт будущим установщикам детект старых установок и
цепочку миграций `1 → 2 → …`. Отсутствие поля = layout 1 (v0.1.0).

Значения по умолчанию: `lang=en` для новых установок, `lang=ru` для миграции
(legacy-детект — `spec_i18n` §6.4); `profile=standard` для новых установок,
`profile=full` для миграции (§7.3, §8.3).

---

## 4. Карта владения: файл → владелец → перезаписывается?

### 4.1 Внутри `.metronome/`

| Путь | Владелец | `update` перезаписывает? | В git |
|---|---|---|---|
| `metronome` | metronome | **да** (замена файла) | да |
| `manifest.txt` | metronome | **да** (перезапись с сохранением прежних решений) | да |
| `.gitattributes`, `.gitignore` | metronome | **да** | да |
| `core/**` (профильный набор) | metronome | **да** — каталог заменяется целиком | да |
| `docs/**` (единственный `<lang>` == `manifest.lang`) | metronome | **да** — набор заменяется целиком; иные `docs/<X>/` удаляются (правило одного набора, Д5 `spec_i18n`) | да |
| `PROJECT.md` | пользователь | **нет**; посев create-if-absent (эталон — `core/templates/PROJECT.md`) | да |
| `config/dev-ids.txt` | пользователь | **нет**; посев (только профиль full) | да |
| `config/protected` | пользователь | **нет**; посев (+строка `claims` при full) | да |
| `config/device` | пользователь (устройство) | **нет** — никогда, даже посева | нет (gitignore) |
| `state/**` | CLI/машина | **нет** (только `state/tmp/` как scratch) | нет (gitignore) |
| `state/state.json` | CLI | **нет**; создаётся CLI (T0.2), не установщиком | нет |

### 4.2 За пределами `.metronome/`

| Объект | Владелец | Действия установщика |
|---|---|---|
| Управляемый блок в `AGENTS.md` | metronome (между маркерами) | вписать/заменить при install/update; снять при uninstall; валидация парности маркеров + бэкап — T1.1 |
| Хвост `AGENTS.md` вне маркеров | пользователь | никогда |
| `core.hooksPath` (локальный git-config) | устройство | set-if-unset / unset-only-if-ours; значение `.metronome/core/hooks` |
| `metronome.devId/email/protected` (локальный git-config) | устройство | **legacy**: читаются только миграцией (§8.3, M2); не пишутся и не удаляются установщиком; судьба — T5.2 |
| `agents/**` в корне проекта | пользователь (методология) | никогда |

---

## 5. Правило `update`: что и когда перезаписывается

### 5.1 Матрица режимов

| Режим | M-зона | Посевы U (отсутствующие) | Существующие U | `state/` | Блок `AGENTS.md` | `core.hooksPath` |
|---|---|---|---|---|---|---|
| `install` (первый) | записывается | создаются | — | создаются каталоги | создаётся/вписывается | set-if-unset |
| `update` | **заменяется целиком** | create-if-absent | не трогаются, отчёт «сохранён» | только `tmp/` scratch | перезаписывается (после валидации парности, T1.1) | прежние решения сохраняются |
| миграция (§8) | заменяется + prune старых путей | создаются из данных старой установки | **переносятся** | создаётся | перезаписывается | `.metronome/hooks` → `.metronome/core/hooks` |
| смена профиля/lang | заменяется по новому набору (profile + lang); `docs/` — к единственному набору | по потребностям нового профиля | не трогаются | — | перезаписывается | сохраняются |
| `uninstall` (§9) | удаляется | — | спросить/сохранить | спросить/сохранить | снимается | unset-only-if-ours |

### 5.2 Инварианты (тестовые утверждения; матрица для T0.5)

- **U1.** Ни один существующий U-файл не изменён `update` (побайтово).
- **U2.** `state/claims/`, `state/state.json` не изменены `update`.
- **U3.** M-зона после `update` равна профильно-языковому набору kit'а (profile +
  lang): файл, удалённый из kit'а, исчезает из `.metronome/`; в `docs/` ровно один
  подкаталог, равный `manifest.lang`.
- **U4.** `agents_md` / `hookspath_*` решения переживают `update` (манифест читается
  до замены).
- **U5.** Идемпотентность: повторный `update` без изменений kit'а не меняет ничего.
- **U6.** Замена файла/каталога — только через staging + `mv`; после успеха `state/tmp/`
  чист (кроме последнего бэкапа, §5.4).
- **U7.** `update` печатает отчёт: заменено (версия), сохранено (по каждому U-файлу),
  создано (посевы), действия с `core.hooksPath`.

### 5.3 Алгоритм (POSIX sh; install ≡ update + детект миграции)

```
update(target, profile?, lang?):
 1. guard: target — корень git-репозитория (T1.2; иначе отказ).
 2. layout = manifest_get layout
    если layout != 2 ИЛИ найдены признаки старой раскладки (§8.1) → migrate(); выход.
  3. profile = аргумент profile=<p> или manifest.profile;
     lang = аргумент lang=<l> (грамматика обоих — spec_i18n §6.1: key=value
     в любом порядке; профиль парсит T3.1/T3.3) или manifest.lang
     (новая установка: en; legacy: ru — spec_i18n §6.4).
 4. ensure_dirs: .metronome/config, .metronome/state/tmp, (full: state/claims).
 5. посевы U (create-if-absent, §2.3): PROJECT.md; config/protected
    (+строка claims при full); config/dev-ids.txt (только full);
    config/device — НИКОГДА не сеется (отсутствие = сигнал холодного старта, T5.1).
 6. staging: state/tmp/stage.$$ ; собрать профильный набор M по маппингу §3.2:
    kit/hooks → core/hooks; kit/tools → core/tools;
    kit/templates/<lang>/{task-card,verdict}.md + device.sample → core/templates/;
    kit/docs/<lang>/CORE.md → core/CORE.md;
    kit/docs/<lang>/*.md (без CORE.md) → docs/<lang>/ (фильтр по профилю §7);
    kit/metronome, kit/.gitattributes, kit/.gitignore → верхний уровень.
 7. swap (§5.4): для каждого M-объекта: старый → state/tmp/trash.$$ ; новый → место;
    в docs/: заменить docs/<lang>/ и удалить все иные подкаталоги (один набор, U3);
    chmod +x metronome core/hooks/*.
 8. manifest: перечитать прежние agents_md/hookspath_* ДО замены; записать новый
    (layout=2, profile, lang).
 9. блок: do_block_write (после валидации парности маркеров — T1.1).
10. core.hooksPath: пусто → set .metronome/core/hooks; наш (любой из известных нам
    путей, см. миграцию) → обновить на .metronome/core/hooks; чужой → не трогать + warn.
11. cleanup: rm -rf state/tmp/stage.$$ trash.$$.
12. отчёт (U7).
```

Шаги 4–5 выполняются **до** любых замен: посевы опираются только на kit и не зависят
от старого содержимого.

### 5.4 Атомарность, бэкап, окно замены

- Замена каталога: `mv old → state/tmp/trash.$$; mv staged → target`. Окно, в котором
  пути нет, — два `mv` (миллисекунды). Известный trade-off: push в это окно обойдёт
  хук. Правило: `update` запускает владелец вручную, не во время работы агентов.
- Замена файла: запись во `state/tmp/…` + `mv` (атомарно в пределах каталога).
- Бэкап: перед заменой M-зона упаковывается в `state/tmp/backup-<старая
  версия>.tgz` (SHOULD). Это «последний шанс», не архив: `state/tmp/` транзиентен.
  Для миграции обязателен полноценный бэкап-каталог вне `state/` (§8.3).
- `--dry-run` (печать плана без записи) — SHOULD, реализуется вместе с T3.1.

### 5.5 Отчёт `update` (форма)

```
metronome <VERSION>: обновлено (layout=2, profile=standard, lang=en)
  заменено: core/ (12 файлов), docs/en/, metronome, manifest.txt
  сохранено: PROJECT.md, config/dev-ids.txt, config/protected
  создано:   —
  core.hooksPath: .metronome/core/hooks (наш)
  next: заполни .metronome/PROJECT.md, затем .metronome/metronome doctor
```

---

## 6. Канонические пути (единый источник для T1.5, T3.2, T3.5)

Правило «одно правило — одно место» (rab §5.5): перечень путей живёт **только** в этой
таблице и в справке CLI (генерируется из него — T0.3/T3.5). Докам запрещено хардкодить
пути мимо неё. `<lang>` — значение `manifest.lang`; в дереве ровно один такой каталог
(Д5 `spec_i18n`).

| Что | Канонический путь |
|---|---|
| Специфика проекта | `.metronome/PROJECT.md` |
| CLI | `.metronome/metronome` |
| Настройка устройства | `.metronome/docs/<lang>/SETUP.md` |
| Методология волн/карточек | `.metronome/docs/<lang>/METHODOLOGY.md` |
| Роли | `.metronome/docs/<lang>/ROLES.md` |
| Координация/реестр | `.metronome/docs/<lang>/COORDINATION.md` |
| Детали ядра (за router) | `.metronome/core/CORE.md` |
| Реестр устройств | `.metronome/config/dev-ids.txt` |
| Идентичность устройства | `.metronome/config/device` |
| Защищённые ветки | `.metronome/config/protected` |
| Хук истории | `.metronome/core/hooks/pre-push` |
| Хук атрибуции | `.metronome/core/hooks/prepare-commit-msg` |
| Хелпер реестра | `.metronome/core/tools/claim.py` |
| Карточки/вердикты (пользовательские) | `agents/<wave>/tasks/<task-id>.md`, `agents/<wave>/verdicts/<task-id>.md` |
| Машинное состояние | `.metronome/state/state.json` |

Замены дрейфовавших путей (для T1.5; левая колонка — встречается в текущих доках/коде):

| Было (ошибочно/устарело) | Стало |
|---|---|
| `.metronome/SETUP.md` | `.metronome/docs/<lang>/SETUP.md` |
| `agents/dev-ids.txt` | `.metronome/config/dev-ids.txt` |
| `.metronome/templates/dev-ids.txt` (де-факто реестр) | `.metronome/config/dev-ids.txt` |
| `.metronome/templates/task-card.md`, `verdict.md` | `.metronome/core/templates/…` |
| `.metronome/hooks/pre-push` | `.metronome/core/hooks/pre-push` |
| `.metronome/tools/claim.py` | `.metronome/core/tools/claim.py` |
| `.metronome/docs/SETUP.md` (плоский) | `.metronome/docs/<lang>/SETUP.md` |
| `git config metronome.protected "…"` | `.metronome/config/protected` (файл; git-config — legacy-фолбэк, §8.4) |
| `git config metronome.devId/email` | `.metronome/config/device` (git-config — legacy-фолбэк, §8.4) |

Совместимость чтения (переходный период, волны 1–3): хуки и CLI читают файл `config/…`,
при отсутствии файла — fallback на старый `git config metronome.*`, при отсутствии
 обоих — значения по умолчанию. Установщик git-config **не пишет и не удаляет**.

---

## 7. Профили `lite | standard | full`

### 7.1 Ось различий

Воронка (rab §7.7) — по оси «сколько **механики**» (не «сколько церемонии»):

- **lite** — правила без процесса: жёсткие правила, зоны, `PROJECT.md`, хуки, CLI.
  Нет волн, карточек, вердиктов, реестра. Для: один агент за раз, минимум контекста.
- **standard** — + методология: волны, карточки, роли, **вердикты** (как дисциплина),
  ветки задач. Координация параллельной работы — конвенцией зон и карточек. Для: M
  агентов с непересекающимися зонами.
- **full** — + механика реестра: `claim.py`, ветка `claims`, dev-ids,
  heartbeat/takeover, атомарное взятие. Для: N устройств, параллельная работа.

**Отклонение от rab §13/Ф1.3** (там: «full — + реестр/**вердикты**»): вердикты отнесены к
standard, потому что вердикт — файл и дисциплина (rab §12: «вердикт = advisory»), а
единственная механика — реестр (rab §12: «реестр — заменяемый backend»). Граница
профилей проходит по механике; «активность реестра» как признак full — в соответствии
с планом T3.3.

### 7.2 Наборы по профилю

| Компонент | lite | standard | full |
|---|---|---|---|
| Блок: правила, зоны, router на CLI | да | да | да |
| Блок: секции протокола задач и вердиктов | нет | да | да |
| Блок: секции реестра (claims, dev-ids) | нет | нет | да |
| `metronome` (CLI), `manifest.txt`, `.gitattributes`, `.gitignore` | да | да | да |
| `core/hooks/{pre-push,prepare-commit-msg}` | да | да | да |
| `core/CORE.md` | да | да | да |
| `core/templates/{PROJECT.md,device.sample,protected}` | да | да | да |
| `core/templates/{task-card.md,verdict.md}` | нет | да | да |
| `core/templates/dev-ids.txt` → посев `config/dev-ids.txt` | нет | нет | да |
| `core/tools/claim.py` | нет | нет | да |
| `docs/<lang>/SETUP.md` | да | да | да |
| `docs/<lang>/{METHODOLOGY,ROLES}.md` | нет | да | да |
| `docs/<lang>/COORDINATION.md` | нет | нет | да |
| Каталог `state/claims/` | нет | нет | да |
| Строка `claims` в посеве `config/protected` | нет | нет | да |
| `state/{tmp,state.json}` (каталоги/дом) | да | да | да |

Источники по языкам: `core/CORE.md` ← `kit/docs/<lang>/CORE.md`; шаблоны ←
`kit/templates/<lang>/` (маппинг §3.2). CLI ставится во всех профилях; подкоманды
вне профиля отвечают явной ошибкой с подсказкой сменить профиль (контракт — T0.2).

### 7.3 Профиль в манифесте, дефолты, смена

- `manifest.profile` ∈ {lite, standard, full}; `update` без флага сохраняет профиль.
- Дефолт для новых установок — **standard** (воронка: реестр — осознанный opt-in для
  N устройств). Дефолт миграции — **full** (см. §8.3, M8).
- Смена профиля: повторный `install`/`update` с флагом профиля (синтаксис — T3.3).
  M-зона заменяется по новому набору (понижение full → standard удаляет `claim.py`);
  U-зона не трогается (`config/dev-ids.txt` остаётся у пользователя, просто не
  используется).
- Смена языка: `update … lang=<l>` (`spec_i18n` §6.1) — языковые файлы M-зоны и
  `docs/` заменяются, прочие `docs/<X>/` удаляются, печатается «lang switched».
- Состав **секций блока** по профилю — реализация T3.2/T3.3 (источник блока в корне
  репо kit'а); раскладка фиксирует только, что блок живёт в `AGENTS.md` целевого
  репозитория и не является файлом `.metronome/`.

---

## 8. Миграция со старой раскладки (layout 1 → 2)

### 8.1 Что такое «старая раскладка» (v0.1.0)

```
.metronome/
├── PROJECT.md            # пользовательский (возможно с правками!) — путь не меняется
├── manifest.txt          # без layout= ; поля agents_md, hookspath_*
├── .gitattributes        # hooks/** text eol=lf
├── hooks/{pre-push,prepare-commit-msg}
├── docs/{SETUP,COORDINATION,ROLES,METHODOLOGY}.md   # плоско, без <lang>/
├── templates/{task-card.md,verdict.md,dev-ids.txt}  # dev-ids — де-факто реестр
└── tools/claim.py
```

Плюс в целевом репо: блок в `AGENTS.md`; `core.hooksPath=.metronome/hooks`;
локальные `git config metronome.{devId,email,protected}`.

**Детект (до любых записей):** `manifest.txt` существует и не содержит `layout=`; ИЛИ
существует `.metronome/hooks/`, `.metronome/tools/` или `.metronome/templates/`.
**Резюмирующий детектор** (миграция прервана): `layout=2` в манифесте, но старые
каталоги `hooks|tools|templates` ещё существуют → дозавершить prune (шаг M6) и
посевы, не повторяя замену.

### 8.2 Что считается пользовательскими данными (переносится безусловно)

1. `.metronome/PROJECT.md` — **остаётся на месте** (путь не менялся), ничего не делает.
2. Реестр устройств, в порядке приоритета источников:
   - `agents/dev-ids.txt` в корне целевого репо (если пользователь последовал докам);
   - `.metronome/templates/dev-ids.txt` (де-факто реестр старой раскладки);
   - иначе — посев из эталона (только full).
3. `git config metronome.protected` (локальный) → `config/protected` (разбить по
   пробелам на строки); иначе посев.
4. `git config metronome.devId` + `metronome.email` → `config/device`
   (`id=…`, `email=…`); только если файл ещё не существует.
5. `agents/**` в корне проекта — не трогается вовсе.

### 8.3 Алгоритм миграции

```
migrate():
 M1. guard корня репозитория (T1.2) и существования .metronome.
 M2. прочитать и удержать в переменных: старый манифест (version, agents_md,
     hookspath_*), git config metronome.{devId,email,protected},
     реестр устройств по приоритету §8.2.
 M3. бэкап-каталог $target/.metronome.bak.<oldver>/
     (если существует — суффикс-таймстамп; не перезаписывать):
       metronome.tgz         — вся старая .metronome/
       user-data/dev-ids.txt — выбранная копия реестра (§8.2)
 M4. обычный install-путь §5 (шаги 3–11) с параметрами:
       profile = full (соответствие старому набору; флагом можно понизить),
       lang    = ru (legacy-детект — spec_i18n §6.4; флагом переопределяется),
       посевы: config/dev-ids.txt ← user-data (если был); config/protected ← из
       git-config (если был) или эталон; config/device ← из git-config (если был).
     PROJECT.md при этом не трогается (create-if-absent).
 M5. prune старых M-путей (после M3 и M4):
       rm -rf .metronome/hooks .metronome/tools .metronome/templates
       удалить плоские файлы .metronome/docs/*.md (только файлы верхнего уровня,
       каталоги <lang>/ не трогать)
 M6. core.hooksPath: если значение .metronome/hooks (наш старый путь) →
     git config core.hooksPath .metronome/core/hooks; прочие ветки — как в §5.3.10.
 M7. manifest: layout=2, profile, lang, перенесённые agents_md/hookspath_*.
 M8. отчёт миграции (см. ниже).
```

Отчёт миграции — построчно: «перенесено» (каждый U-объект: откуда → куда), «сохранено»,
«создано», «удалено» (старые M-пути), путь бэкапа, команды отката, напоминание
закоммитить в основной ветке удаления старых путей (иначе git покажет их как
незакоммиченные удаления).

### 8.4 Граничные случаи

- **Не git-репо:** шаги с git-config пропускаются с warn (данные не переносятся);
  остальное мигрируется.
- **Прерванная миграция:** повторный запуск; резюмирующий детектор §8.1 завершает
  prune/посевы; замены идемпотентны.
- **Старая установка без манифеста** (ручная): детект по каталогам; `agents_md`
  выводится из фактов (`AGENTS.md` существует → injected, иначе created);
  `hookspath_*` — из текущего `core.hooksPath`.
- **Пользователь уже мигрировал** (`layout=2`, старых каталогов нет): обычный `update`.
- **`config/dev-ids.txt` уже существует:** источники §8.2 игнорируются; при конфликте с
  `agents/dev-ids.txt` — предупредить «объедини вручную», ничего не удалять.
- **`agents/dev-ids.txt` скопирован в config/:** оригинал остаётся в корне проекта
  (пользовательский файл); отчёт подсказывает удалить его вручную после проверки.

### 8.5 Откат миграции

```
rm -rf .metronome
tar -xzf .metronome.bak.<oldver>/metronome.tgz        # возвращает старую .metronome/
git config core.hooksPath .metronome/hooks            # вернуть старый наш путь
# git config metronome.* установщиком не менялись — ничего восстанавливать не нужно
```

Коммит миграции в целевом репо откатывается обычным `git revert`. Бэкап-каталог
удаляется вручную после проверки.

---

## 9. `uninstall` по карте владения (детали — T5.2)

`uninstall` следует той же карте:

- удалить M-зону: `core/`, поставляемые kit'ом `docs/<lang>/`, `metronome`,
  `manifest.txt`, `.gitattributes`, `.gitignore`;
- снять блок `AGENTS.md` (текущая логика; файл удалить, если создан нами и опустел);
- `core.hooksPath`: unset-only-if-ours (значение `.metronome/core/hooks`);
- U-зона (`PROJECT.md`, `config/`) и `state/`: **не удалять молча** — спросить и/или
  перечислить в проверке остатков; git-config `metronome.*` и ветка `claims` на remote
  входят в честный residual-список (T5.2, rab §6.6).

---

## 10. Ограничения реализации

- Стек: POSIX `sh` + `git` + `tar`, `awk`, `sed`, `grep`, `find`, `chmod`, `mv`, `rm`,
  `cp`, `mkdir`, `printf` — как в текущем `install.sh`; `find` — новое разрешение
  (prune плоских файлов доков). Python — только внутри `core/tools/claim.py`.
- Временные файлы: `state/tmp/<имя>.$$` (PID-суффиксы, как сейчас); `mktemp` допустим,
  но не обязателен.
- Никаких сетевых вызовов, никаких изменений вне `target` (кроме блока `AGENTS.md` и
  точечного `git config`, перечисленного в §4.2).
- Windows: Git Bash; все пути POSIX; `chmod +x` обязателен для `metronome` и хуков
  (как сейчас для хуков).
- Guard корня репозитория (`git rev-parse --show-toplevel`) — предусловие всех команд
  (реализуется T1.2; спека на него опирается в M1 и §5.3.1).

---

## 11. За рамками (смежные спеки и задачи)

| Тема | Где |
|---|---|
| Контракт CLI, rc-коды, формат вывода, схема `state.json` | T0.2 / `spec_cli.md` |
| Правила i18n: kit-исходники по языкам (`spec_i18n` §5.1), паритет en↔ru, синтаксис `lang=`, генерация справки | T0.3 / `spec_i18n.md` |
| Контент router-блока и `core/CORE.md` | T3.2 |
| Перевод ядра и доков, набор `docs/<lang>` в kit'е | T3.4 |
| `claims/_template.json`: создать или убрать ссылку (дом — `core/templates/`) | T1.5 (rab §5.3, Ф0.7) |
| Правка ссылок в доках по таблице §6 | T1.5 |
| Реализация раскладки/миграции в `install.sh` (включая списки профилей) | T3.1 |
| Профильные флаги CLI, дефолт профиля — окончательная фиксация | T3.3 |
| `doctor`, bootstrap `config/device` | T5.1 |
| Честный residual-список uninstall | T5.2 |
| Тесты: «правка user-owned переживает update», миграция, профили | T0.5 / T6.1 |
| Форк-стори (ядро vs кастомизация) | T3.6 |

---

## Приложение А. Соответствие: rab → разделы спеки

| Пункт rab | Требование | Разделы |
|---|---|---|
| §4.1 | `update` не затирает `PROJECT.md` | 2.2–2.3, 4.1, 5.1–5.3, 8.3 (M4) |
| §5.1 | нет висячих ссылок на dev-ids; реестр сеется | 3.1, 4.1, 6 (замены путей), 8.2 |
| §5.2 | единый канонический путь `SETUP.md` | 3.1, 3.4, 6 |
| §5.4 (часть) | `update` удаляет убранные из kit файлы; бэкап | 5.2-U3, 5.4 |
| §6.4 | карта владения вместо exclude-листа | 2, 4 (весь) |
| §13/Ф1.1 | `core/`/`config/`/`state/`; «правка user-owned переживает update» | 2, 3.1, 4, 5 |
| §13/Ф1.2 (дом деталей) | `core/CORE.md` в раскладке | 3.1, 6 (контент — T3.2) |
| §13/Ф1.3 | профили `lite|standard|full` | 7 |
| §12 (решения) | фреймворк; реестр — заменяемый backend; N устройств | 1, 7.1, 11 |

## Приложение Б. Чек-лист приёмки T0.1

- [x] Спека покрывает rab §4.1 — §2, §4, §5, §8.
- [x] Спека покрывает rab §5.1, §5.2 — §3, §6.
- [x] Спека покрывает rab §13/Ф1.1–Ф1.3 — §2–§5 (Ф1.1), §3.1/§6 (Ф1.2), §7 (Ф1.3).
- [x] Таблица «файл → владелец → перезаписывается?» — §4.1 (и матрица режимов §5.1).
- [x] Схема миграции со старой раскладки — §8 (детект, данные, алгоритм, крайние
  случаи, откат).
- [x] Профили `lite|standard|full` — §7.
- [x] Реализуемо текущим установщиком (POSIX sh + git + tar; §10) — новых зависимостей
  нет, фич сверх rab нет.
