#!/bin/sh
# metronome — установщик универсального механизма командной работы агентов.
#
#   sh install.sh install   [target]   # поставить (или доустановить) в проект
#   sh install.sh update    [target]   # обновить .metronome/ из kit/
#   sh install.sh status    [target]   # показать состояние
#   sh install.sh uninstall [target]   # снять начисто (+ проверка остатков)
#
# Без зависимостей: только POSIX sh и git. Один установщик на все ОС —
# на Windows достаточно Git Bash, который идёт вместе с git.
#
# Что делает установка (минимум вторжений в проект):
#   - копирует kit/ -> .metronome/ (каталог .metronome контрактно наш);
#   - вписывает управляемый блок в AGENTS.md (или создаёт его);
#   - ставит core.hooksPath=.metronome/hooks ТОЛЬКО если он свободен;
#   - пишет .metronome/manifest.txt (подсказка для чистого снятия).
set -eu

DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
KIT_SRC="$DIR/kit"
BLOCK_SRC="$DIR/AGENTS-BLOCK.md"
VERSION=$(cat "$DIR/VERSION" 2>/dev/null || echo 0.0.0)
NS=".metronome"
AGENTS="AGENTS.md"
MANIFEST="$NS/manifest.txt"
BEGIN="<!-- metronome:begin v$VERSION -->"
BEGIN_PREFIX="<!-- metronome:begin"
END="<!-- metronome:end -->"

cmd="${1:-status}"
target="${2:-.}"

say()  { printf '%s\n' "$*"; }
warn() { printf 'ВНИМАНИЕ: %s\n' "$*" >&2; }
die()  { printf 'ОШИБКА: %s\n' "$*" >&2; exit 1; }

[ -d "$KIT_SRC" ] || die "нет каталога kit рядом со скриптом ($KIT_SRC)"
[ -d "$target" ]  || die "нет каталога проекта: $target"

in_git()        { git -C "$target" rev-parse --git-dir >/dev/null 2>&1; }
cur_hookspath() { git -C "$target" config --get core.hooksPath 2>/dev/null || true; }

# T1.2: core.hooksPath ставится относительным путём от корня репо. Установка в
# подкаталог молча делает хуки мёртвыми — поэтому требуем, чтобы target был корнем.
# --show-prefix пуст ровно тогда, когда CWD == корень (не зависит от формата путей).
ensure_repo_root() {
    in_git || return 0
    pfx=$(git -C "$target" rev-parse --show-prefix 2>/dev/null || true)
    [ -z "$pfx" ] || die "target не корень git-репозитория (префикс: $pfx) — core.hooksPath относителен корня, установка в подкаталог ломает хуки."
}

framework_collisions() {
    found=""
    [ -d "$target/.husky" ]               && found="$found .husky"
    [ -f "$target/lefthook.yml" ]         && found="$found lefthook.yml"
    [ -f "$target/lefthook.yaml" ]        && found="$found lefthook.yaml"
    [ -f "$target/.pre-commit-config.yaml" ] && found="$found .pre-commit-config.yaml"
    [ -d "$target/.githooks" ]            && found="$found .githooks"
    printf '%s' "$found"
}

manifest_get() { sed -n "s/^$1=//p" "$target/$MANIFEST" 2>/dev/null || true; }

# Вписать/заменить управляемый блок в файле $1.
do_block_write() {
    f="$1"; tmp="$f.metronome.$$"

    # T1.1: begin без end — awk ушёл бы в skip до EOF и молча удалил весь хвост.
    # Поэтому: не перезаписываем файл, сохраняем копию в .metronome.bak и отказываемся.
    if grep -qF "$BEGIN_PREFIX" "$f" 2>/dev/null && ! grep -qF "$END" "$f" 2>/dev/null; then
        bak="$target/$NS.bak"
        cp -p "$f" "$bak"
        die "$AGENTS содержит '$BEGIN_PREFIX' без '$END' — файл НЕ перезаписан; копия: $bak"
    fi

    if grep -qF "$BEGIN_PREFIX" "$f" 2>/dev/null; then
        awk -v bp="$BEGIN_PREFIX" -v e="$END" -v beg="$BEGIN" -v bf="$BLOCK_SRC" '
            BEGIN { while ((getline l < bf) > 0) block = block l "\n" }
            index($0, bp) == 1 { print beg; printf "%s", block; skip = 1; next }
            skip && $0 == e { skip = 0; print e; next }
            skip { next }
            { print }
        ' "$f" > "$tmp" && mv "$tmp" "$f"
    else
        { printf '\n%s\n' "$BEGIN"; cat "$BLOCK_SRC"; printf '%s\n' "$END"; } >> "$f"
    fi
}

# Удалить управляемый блок из файла $1.
do_block_remove() {
    f="$1"; [ -f "$f" ] || return 0; tmp="$f.metronome.$$"
    awk -v bp="$BEGIN_PREFIX" -v e="$END" '
        index($0, bp) == 1 { skip = 1; next }
        skip && $0 == e { skip = 0; next }
        skip { next }
        { print }
    ' "$f" > "$tmp" && mv "$tmp" "$f"
}

do_install() {
    # T1.2: отказываемся ставить в подкаталог git-репозитория.
    ensure_repo_root

    mkdir -p "$target/$NS"

    # Сохраняем прежние решения (для update и честного uninstall).
    prev_mode=$(manifest_get agents_md)
    prev_hp_set=$(manifest_get hookspath_set)
    prev_hp_prev=$(manifest_get hookspath_previous)

    # --- T1.3 (ВРЕМЕННЫЙ ФИКС до T3.1): user-owned файлы не перезаписываются из kit/. ---
    # Жёсткий список вместо карты владения; полноценная ownership-map — задача T3.1.
    # Файлы, убранные из kit, не удаляются (tar -xf только распаковывает поверх).
    USER_OWNED="PROJECT.md"
    preserve_dir="$target/$NS/.metronome-preserve.$$"
    saved=""
    for uo in $USER_OWNED; do
        if [ -e "$target/$NS/$uo" ]; then
            mkdir -p "$preserve_dir/$(dirname -- "$uo")"
            cp -R "$target/$NS/$uo" "$preserve_dir/$(dirname -- "$uo")/"
            saved="$saved $uo"
        fi
    done

    # 1. Файлы системы (каталог .metronome контрактно наш — перезапись безопасна).
    ( cd "$KIT_SRC" && tar -cf - . ) | ( cd "$target/$NS" && tar -xf - )

    # Восстанавливаем user-owned поверх распакованного kit/.
    for uo in $saved; do
        cp -R "$preserve_dir/$uo" "$target/$NS/$uo"
        say "  $uo — сохранён (user-owned, не перезаписан из kit/)"
    done
    rm -rf "$preserve_dir"
    chmod +x "$target/$NS/metronome" "$target/$NS/hooks/pre-push" "$target/$NS/hooks/prepare-commit-msg" 2>/dev/null || true

    # 2. AGENTS.md: создать или вписать блок.
    a="$target/$AGENTS"
    if [ -n "$prev_mode" ]; then
        mode="$prev_mode"
    elif [ -f "$a" ]; then
        mode="injected"
    else
        mode="created"; : > "$a"
    fi
    do_block_write "$a"

    # 3. core.hooksPath — ставим только если свободен.
    hp_set="$prev_hp_set"; hp_prev="$prev_hp_prev"
    if in_git; then
        cur=$(cur_hookspath)
        if [ -z "$cur" ]; then
            git -C "$target" config core.hooksPath "$NS/hooks"
            hp_set="yes"; hp_prev=""
        elif [ "$cur" = "$NS/hooks" ]; then
            hp_set="yes"                    # уже наш, не трогаем hp_prev
        else
            hp_set="no"; hp_prev="$cur"
            warn "core.hooksPath уже задан ($cur) — хуки metronome НЕ активированы."
            col=$(framework_collisions); [ -n "$col" ] && warn "обнаружены:$col"
            warn "git не умеет объединять хуки; см. .metronome/SETUP.md (активация вручную)."
        fi
    else
        hp_set="no"; warn "это не git-репозиторий — хуки не активированы."
    fi

    # 4. Манифест.
    {
        printf 'namespace=%s\n' "$NS"
        printf 'version=%s\n' "$VERSION"
        printf 'agents_md=%s\n' "$mode"
        printf 'hookspath_set=%s\n' "$hp_set"
        printf 'hookspath_previous=%s\n' "$hp_prev"
    } > "$target/$MANIFEST"

    say "metronome $VERSION установлен в: $target"
    say "  .metronome/       — файлы системы"
    if [ "$mode" = "created" ]; then
        say "  $AGENTS          — создан (одним управляемым блоком)"
    else
        say "  $AGENTS          — вписан управляемый блок"
    fi
    if [ "$hp_set" = "yes" ]; then
        say "  core.hooksPath   — $NS/hooks"
    else
        say "  core.hooksPath   — не тронут: ${hp_prev:-не задан} (хуки не активны)"
    fi
    say "дальше: прочитай .metronome/SETUP.md и заполни .metronome/PROJECT.md"
}

do_uninstall() {
    mode=$(manifest_get agents_md)
    hp_prev=$(manifest_get hookspath_previous)

    # 1. Снять блок; если файл был создан нами и опустел — удалить.
    a="$target/$AGENTS"
    if [ -f "$a" ]; then
        do_block_remove "$a"
        if [ "$mode" = "created" ] && ! grep -q '[^[:space:]]' "$a"; then
            rm -f "$a"
        fi
    fi

    # 2. Вернуть core.hooksPath.
    if in_git; then
        cur=$(cur_hookspath)
        if [ "$cur" = "$NS/hooks" ]; then
            git -C "$target" config --unset core.hooksPath || true
            [ -n "$hp_prev" ] && git -C "$target" config core.hooksPath "$hp_prev" || true
        fi
    fi

    # 3. Удалить каталог.
    rm -rf "$target/$NS"

    # 4. Проверка остатков — видимое доказательство чистого снятия.
    say "metronome удалён из: $target"
    left=0
    if [ -f "$target/$AGENTS" ] && grep -qF "$BEGIN_PREFIX" "$target/$AGENTS" 2>/dev/null; then
        warn "в $AGENTS остались маркеры metronome"; left=1
    fi
    [ -d "$target/$NS" ] && { warn "остался каталог $NS"; left=1; }
    if in_git && [ "$(cur_hookspath)" = "$NS/hooks" ]; then
        warn "core.hooksPath всё ещё указывает на удалённый каталог"; left=1
    fi
    if [ "$left" = "0" ]; then
        say "проверка остатков: чисто — маркеров, каталога и core.hooksPath нет."
        say "примечание: коммиты с .metronome/ в истории не переписываются (агенты читают рабочее дерево)."
    else
        warn "проверка остатков нашла хвосты — см. выше."
    fi
}

do_status() {
    say "metronome — состояние: $target"
    if [ -f "$target/$MANIFEST" ]; then
        say "  установлен: да, версия $(manifest_get version)"
    elif [ -d "$target/$NS" ]; then
        say "  каталог $NS есть, но манифеста нет (установлен вручную?)"
    else
        say "  установлен: нет"
    fi
    a="$target/$AGENTS"
    if [ -f "$a" ] && grep -qF "$BEGIN_PREFIX" "$a" 2>/dev/null; then
        say "  блок в $AGENTS: есть"
    else
        say "  блок в $AGENTS: нет"
    fi
    if in_git; then
        cur=$(cur_hookspath)
        if [ "$cur" = "$NS/hooks" ]; then
            # T1.2: не рапортуем «наш», если каталога хуков фактически нет.
            if [ -d "$target/$NS/hooks" ]; then
                say "  core.hooksPath: $cur (наш)"
            else
                say "  core.hooksPath: $cur — но каталога $NS/hooks НЕТ (хуки мертвы)"
            fi
        elif [ -z "$cur" ]; then
            say "  core.hooksPath: не задан — хуки metronome НЕ активны"
        else
            say "  core.hooksPath: $cur (чужой) — хуки metronome НЕ активны"
        fi
        col=$(framework_collisions)
        if [ -n "$col" ]; then say "  конкурирующие хуки:$col"; fi
    else
        say "  git: нет"
    fi
}

case "$cmd" in
    install)   do_install ;;
    update)    do_install; say "обновлено из kit/ до версии $VERSION" ;;
    uninstall) do_uninstall ;;
    status)    do_status ;;
    *) die "неизвестная команда: $cmd (install|update|status|uninstall)" ;;
esac
