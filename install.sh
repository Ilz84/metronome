#!/bin/sh
# metronome installer - layout=2 ownership-map.
#
#   sh install.sh install   [target] [profile=lite|standard|full] [lang=<xx>] [--dry-run]
#   sh install.sh update    [target] [profile=lite|standard|full] [lang=<xx>] [--dry-run]
#   sh install.sh status    [target]
#   sh install.sh uninstall [target]
#
# No dependencies: POSIX sh + git + tar/awk/sed/grep/find. On Windows use Git Bash.
# Output is always English (spec_i18n D4).
set -eu

DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
KIT_SRC="$DIR/kit"
VERSION=$(cat "$DIR/VERSION" 2>/dev/null || echo 0.0.0)
NS=".metronome"
AGENTS="AGENTS.md"
MANIFEST="$NS/manifest.txt"
BEGIN_PREFIX="<!-- metronome:begin"
END="<!-- metronome:end -->"
BEGIN="<!-- metronome:begin v$VERSION -->"
BLOCK_SRC="$DIR/AGENTS-BLOCK.md"

cmd=status
target=
arg_profile=
arg_lang=
dry_run=0
yes=0
no_init=0
init_nofill=0
init_id=
init_email=
init_force=0
do_commit=0
do_push=0
global_mode=0

# Globals initialised for `set -u`.
legacy=0
resume=0
legacy_seed=0
profile=
lang=
old_profile=
old_lang=
old_mode=
old_hp_set=
old_hp_prev=
hp_set=
hp_prev=
mode=
saved_u=
created_u=
stage=
trash=
legacy_devid=
legacy_email=
legacy_protected=
legacy_registry=
legacy_registry_label=
action=

say()  { printf '%s\n' "$*"; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }
die()  { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
next() { printf 'next: %s\n' "$*"; }
fail_next() { printf 'ERROR: %s\n' "$1" >&2; next "${2:--}"; exit 1; }

usage() {
    cat <<'EOF'
usage: sh install.sh <command> [target] [profile=lite|standard|full] [lang=<xx>]
                    [--no-init] [--no-fill] [--id=<id>] [--email=<e>]
                    [--commit] [--push] [--dry-run] [--yes]

commands:
  install    create or re-apply the .metronome layout, then set up this
             device (id/email + PROJECT.md auto-fill) and run doctor
             (--global installs the user-level `metronome` tool instead)
  update     replace the metronome-owned zone, keep user-owned files
  status     show installation state
  uninstall  remove the metronome-owned zone (user data is preserved)
             prompts on a terminal unless --yes/-y is given
             (--global --uninstall removes the user-level tool instead)
EOF
}

if [ $# -gt 0 ]; then
    case "$1" in
        -*) cmd=install ;;   # flags first (e.g. --global, --help) mean install
        *)  cmd=$1; shift ;;
    esac
fi
while [ $# -gt 0 ]; do
    a=$1
    case "$a" in
        profile=*) arg_profile=${a#profile=} ;;
        lang=*)    arg_lang=${a#lang=} ;;
        --dry-run) dry_run=1 ;;
        -y|--yes)  yes=1 ;;
        --no-init) no_init=1 ;;
        --no-fill) init_nofill=1 ;;
        --commit)  do_commit=1 ;;
        --push)    do_commit=1; do_push=1 ;;
        --force)   init_force=1 ;;
        --global)  global_mode=1 ;;
        --uninstall) cmd=uninstall ;;
        --id=*)    init_id=${a#--id=} ;;
        --email=*) init_email=${a#--email=} ;;
        --id)
            [ $# -ge 2 ] || die "--id requires a value"
            init_id=$2; shift ;;
        --email)
            [ $# -ge 2 ] || die "--email requires a value"
            init_email=$2; shift ;;
        -h|--help) usage; exit 0 ;;
        -*)        die "unknown option: $a" ;;
        *)
            if [ -z "$target" ]; then target=$a
            else die "unexpected argument: $a"
            fi ;;
    esac
    shift
done
[ -n "$target" ] || target=.
[ -d "$target" ] || die "project directory not found: $target"
target=$(CDPATH= cd -- "$target" && pwd -P)

case "$cmd" in
    install|update|status|uninstall) : ;;
    *) die "unknown command: $cmd (install|update|status|uninstall)" ;;
esac

in_git()        { git -C "$target" rev-parse --git-dir >/dev/null 2>&1; }
cur_hookspath() { git -C "$target" config --get core.hooksPath 2>/dev/null || true; }

manifest_get() {
    [ -f "$target/$MANIFEST" ] || return 0
    sed -n "s/^$1=//p" "$target/$MANIFEST" 2>/dev/null | sed -n 1p
}

valid_profile() {
    case "$1" in
        lite|standard|full) return 0 ;;
    esac
    return 1
}

# T1.2: core.hooksPath is relative to the repo root; installing into a
# subdirectory silently kills the hooks. Non-git targets are allowed (with a
# warning) so migration can still copy data from a manual install.
ensure_repo_root() {
    in_git || return 0
    _root=$(git -C "$target" rev-parse --show-toplevel 2>/dev/null || true)
    [ -n "$_root" ] || return 0
    _root=$(CDPATH= cd -- "$_root" && pwd -P)
    [ "$_root" = "$target" ] || \
        die "target is not the git repository root (repo root: $_root) - core.hooksPath is relative to the root; run the installer there"
}

choose_block() {
    if [ "$lang" != en ] && [ -f "$DIR/AGENTS-BLOCK.$lang.md" ]; then
        BLOCK_SRC="$DIR/AGENTS-BLOCK.$lang.md"
    else
        BLOCK_SRC="$DIR/AGENTS-BLOCK.md"
        [ "$lang" = en ] || warn "AGENTS-BLOCK.$lang.md not found; using the canonical English block"
    fi
}

# T1.1: refuse to touch AGENTS.md unless exactly one well-formed begin/end pair.
# ONE canonical rule set is shared by check, write and remove (HANDOFF §4b):
#   norm(s) strips trailing whitespace (incl. CR); a BEGIN is a line whose norm
#   starts at column 1 with the begin prefix; an END is a line whose norm equals
#   the end marker exactly. A line that merely *contains* a marker but is not
#   canonical is "drift" and is refused here - so the write/remove paths can
#   never match a marker inside prose or a fenced code block.
block_report() { # file -> "nb_c ne_c nb_l ne_l same bl el"
    awk -v bp="$BEGIN_PREFIX" -v e="$END" '
        function norm(s) { sub(/[[:space:]]+$/, "", s); return s }
        {
            line = norm($0)
            if (index(line, bp) == 1) { nb_c++; if (bl == 0) bl = NR }
            if (index(line, bp) > 0) nb_l++
            if (line == e) { ne_c++; if (el == 0) el = NR }
            if (index(line, e) > 0) ne_l++
            if (index(line, bp) > 0 && index(line, e) > 0) same = 1
        }
        END { printf "%d %d %d %d %d %d %d\n", nb_c+0, ne_c+0, nb_l+0, ne_l+0, same+0, bl+0, el+0 }
    ' "$1"
}

check_block_pairing() {
    _f="$target/$AGENTS"
    [ -f "$_f" ] || return 0
    set -- $(block_report "$_f")
    _nbc=$1; _nec=$2; _nbl=$3; _nel=$4; _same=$5; _bl=$6; _el=$7
    [ "$_nbl" -eq 0 ] && [ "$_nel" -eq 0 ] && return 0
    _bak="$target/$NS.bak"
    if [ "$_nbl" -ne "$_nel" ] || [ "$_nbl" -gt 1 ]; then
        cp -p "$_f" "$_bak"
        die "$AGENTS has unpaired or duplicate metronome markers (begin=$_nbl, end=$_nel) - file left unchanged; backup: $_bak"
    fi
    if [ "$_same" -eq 1 ]; then
        cp -p "$_f" "$_bak"
        die "$AGENTS has '$BEGIN_PREFIX' and '$END' on one line - file left unchanged; backup: $_bak"
    fi
    if [ "$_nbc" -ne 1 ] || [ "$_nec" -ne 1 ]; then
        cp -p "$_f" "$_bak"
        die "$AGENTS has a non-canonical metronome marker (indent/leading blank or stray text on the marker line) - file left unchanged; backup: $_bak"
    fi
    if [ "$_bl" -ge "$_el" ]; then
        cp -p "$_f" "$_bak"
        die "$AGENTS has '$END' before '$BEGIN_PREFIX' - file left unchanged; backup: $_bak"
    fi
}

do_block_write() {
    _f="$target/$AGENTS"
    _tmp="$_f.metronome.$$"
    check_block_pairing

    # Profile-specific sections live in the block source between markers.
    # lite ships the router only; standard/full also expose the process protocol.
    _block_src="$BLOCK_SRC"
    _tmpb="$target/$NS/state/tmp/block.$$"
    if [ -f "$BLOCK_SRC" ] && [ -d "$target/$NS/state/tmp" ]; then
        awk -v prof="$profile" '
            /^<!-- metronome:profile-process -->$/ { inprof = 1; next }
            /^<!-- \/metronome:profile-process -->$/ { inprof = 0; next }
            inprof && prof == "lite" { next }
            { print }
        ' "$BLOCK_SRC" > "$_tmpb"
        _block_src="$_tmpb"
    fi

    if grep -qF "$BEGIN_PREFIX" "$_f" 2>/dev/null; then
        awk -v bp="$BEGIN_PREFIX" -v e="$END" -v beg="$BEGIN" -v bf="$_block_src" '
            function norm(s) { sub(/[[:space:]]+$/, "", s); return s }
            BEGIN { while ((getline l < bf) > 0) block = block l "\n"; close(bf) }
            {
                line = norm($0)
                if (index(line, bp) == 1) { print beg; printf "%s", block; skip = 1; next }
                if (skip && line == e) { skip = 0; print e; next }
                if (skip) next
                print
            }
        ' "$_f" > "$_tmp" && mv "$_tmp" "$_f"
    else
        { printf '\n%s\n' "$BEGIN"; cat "$_block_src"; printf '%s\n' "$END"; } >> "$_f"
    fi
    rm -f "$_tmpb"
}

do_block_remove() {
    _f="$target/$AGENTS"
    [ -f "$_f" ] || return 0
    # Removal is best-effort BY DESIGN: uninstall must still tear down the M-zone
    # and report residuals (T5.2). A half/drifted block is therefore left in
    # place with a warning, not a hard error - the write path alone hard-fails.
    set -- $(block_report "$_f")
    _nbc=$1; _nec=$2; _nbl=$3; _nel=$4; _same=$5; _bl=$6; _el=$7
    [ "$_nbl" -eq 0 ] && [ "$_nel" -eq 0 ] && return 0
    if [ "$_nbl" -ne 1 ] || [ "$_nel" -ne 1 ] || [ "$_nbc" -ne 1 ] \
        || [ "$_nec" -ne 1 ] || [ "$_same" -eq 1 ] || [ "$_bl" -ge "$_el" ]; then
        warn "metronome markers in $AGENTS are unpaired or non-canonical - block left in place"
        return 0
    fi
    _tmp="$_f.metronome.$$"
    awk -v bp="$BEGIN_PREFIX" -v e="$END" '
        function norm(s) { sub(/[[:space:]]+$/, "", s); return s }
        {
            line = norm($0)
            if (index(line, bp) == 1) { skip = 1; next }
            if (skip && line == e) { skip = 0; next }
            if (skip) next
            print
        }
    ' "$_f" > "$_tmp" && mv "$_tmp" "$_f"
}

detect_layout() {
    legacy=0
    resume=0
    if [ -f "$target/$MANIFEST" ]; then
        _lay=$(manifest_get layout)
        _lay=${_lay:-1}
        if [ "$_lay" != 2 ]; then
            legacy=1
        elif [ -d "$target/$NS/hooks" ] || [ -d "$target/$NS/tools" ] || [ -d "$target/$NS/templates" ]; then
            resume=1
        fi
    elif [ -d "$target/$NS/hooks" ] || [ -d "$target/$NS/tools" ] || [ -d "$target/$NS/templates" ]; then
        legacy=1
    fi
}

read_legacy_data() {
    legacy_devid=$(git -C "$target" config --get metronome.devId 2>/dev/null || true)
    legacy_email=$(git -C "$target" config --get metronome.email 2>/dev/null || true)
    legacy_protected=$(git -C "$target" config --get metronome.protected 2>/dev/null || true)
    legacy_registry=
    legacy_registry_label=
    if [ -f "$target/agents/dev-ids.txt" ]; then
        legacy_registry="$target/agents/dev-ids.txt"
        legacy_registry_label="agents/dev-ids.txt"
    elif [ -f "$target/$NS/templates/dev-ids.txt" ]; then
        legacy_registry="$target/$NS/templates/dev-ids.txt"
        legacy_registry_label=".metronome/templates/dev-ids.txt"
    fi
}

prepare_params() {
    old_profile=$(manifest_get profile)
    old_lang=$(manifest_get lang)
    old_mode=$(manifest_get agents_md)
    old_hp_set=$(manifest_get hookspath_set)
    old_hp_prev=$(manifest_get hookspath_previous)

    if [ "$legacy" = 1 ]; then
        profile=${arg_profile:-full}
        lang=${arg_lang:-ru}
        if [ -z "$arg_lang" ]; then
            say "legacy install detected: lang assumed \"ru\"; to switch run:"
            say "  sh install.sh update $target lang=en"
        fi
    else
        profile=${arg_profile:-${old_profile:-standard}}
        lang=${arg_lang:-${old_lang:-en}}
        if [ -n "$arg_lang" ] && [ -n "$old_lang" ] && [ "$arg_lang" != "$old_lang" ]; then
            say "lang switched: $old_lang -> $arg_lang"
        fi
        if [ -n "$arg_profile" ] && [ -n "$old_profile" ] && [ "$arg_profile" != "$old_profile" ]; then
            say "profile switched: $old_profile -> $arg_profile"
        fi
    fi

    valid_profile "$profile" || \
        die "unsupported profile: $profile (available: lite standard full)"
    if [ ! -d "$KIT_SRC/docs/$lang" ]; then
        die "unsupported lang: $lang (available: $(ls "$KIT_SRC/docs" | tr '\n' ' '))"
    fi
    choose_block
}

ensure_dirs() {
    mkdir -p "$target/$NS/config" "$target/$NS/state/tmp"
    if [ "$profile" = full ]; then
        mkdir -p "$target/$NS/state/claims"
    fi
    return 0
}

# --- U-zone seeds (create-if-absent; spec_layout section 2.3) ----------------------
seed_project() {
    _dst="$target/$NS/PROJECT.md"
    if [ -e "$_dst" ]; then
        saved_u="$saved_u PROJECT.md"
        say "  saved:   PROJECT.md"
        return 0
    fi
    cp "$KIT_SRC/templates/$lang/PROJECT.md" "$_dst"
    created_u="$created_u PROJECT.md"
    say "  created: PROJECT.md"
}

seed_protected() {
    _dst="$target/$NS/config/protected"
    if [ -e "$_dst" ]; then
        saved_u="$saved_u config/protected"
        say "  saved:   config/protected"
        return 0
    fi
    if [ "$legacy_seed" = 1 ] && [ -n "$legacy_protected" ]; then
        {
            printf "# Protected branches: one per line ('#' is a comment).\n"
            printf '# Read by core/hooks/pre-push.\n'
            for _b in $legacy_protected; do printf '%s\n' "$_b"; done
        } > "$_dst"
    else
        cp "$KIT_SRC/templates/$lang/protected" "$_dst"
    fi
    if [ "$profile" = full ] && ! grep -qx 'claims' "$_dst" 2>/dev/null; then
        printf 'claims\n' >> "$_dst"
    fi
    created_u="$created_u config/protected"
    say "  created: config/protected"
}

seed_dev_ids() {
    [ "$profile" = full ] || return 0
    _dst="$target/$NS/config/dev-ids.txt"
    if [ -e "$_dst" ]; then
        saved_u="$saved_u config/dev-ids.txt"
        say "  saved:   config/dev-ids.txt"
        if [ "$legacy_seed" = 1 ] && [ -f "$target/agents/dev-ids.txt" ]; then
            warn "config/dev-ids.txt already exists; agents/dev-ids.txt was not copied - merge them manually"
        fi
        return 0
    fi
    if [ "$legacy_seed" = 1 ] && [ -n "$legacy_registry" ]; then
        cp "$legacy_registry" "$_dst"
        say "  created: config/dev-ids.txt (from $legacy_registry_label)"
        if [ "$legacy_registry_label" = "agents/dev-ids.txt" ]; then
            warn "agents/dev-ids.txt was copied to config/dev-ids.txt; the original is left in place - remove it manually after verifying"
        fi
    else
        cp "$KIT_SRC/templates/$lang/dev-ids.txt" "$_dst"
        say "  created: config/dev-ids.txt"
    fi
    created_u="$created_u config/dev-ids.txt"
}

seed_device_legacy() {
    [ "$legacy_seed" = 1 ] || return 0
    _dst="$target/$NS/config/device"
    if [ -e "$_dst" ]; then return 0; fi
    [ -n "$legacy_devid" ] || [ -n "$legacy_email" ] || return 0
    {
        printf '# Device identity. Local file: do not commit.\n'
        [ -n "$legacy_devid" ] && printf 'id=%s\n' "$legacy_devid"
        [ -n "$legacy_email" ] && printf 'email=%s\n' "$legacy_email"
    } > "$_dst"
    created_u="$created_u config/device"
    say "  created: config/device (from legacy git config metronome.devId/email)"
}

# --- M-zone staging and atomic swap -----------------------------------------
backup_m_zone() {
    _bv="$VERSION"
    _old=$(manifest_get version)
    [ -n "$_old" ] && _bv=$_old
    _bf="$NS/state/tmp/backup-$_bv.tgz"
    set --
    for _o in metronome .gitattributes .gitignore core docs; do
        [ -e "$target/$NS/$_o" ] && set -- "$@" "$_o"
    done
    [ $# -gt 0 ] || return 0
    ( cd "$target/$NS" && tar -czf "$target/$_bf" "$@" 2>/dev/null ) || true
}

build_stage() {
    stage="$NS/state/tmp/stage.$$"
    _stage_abs="$target/$stage"
    rm -rf "$_stage_abs"
    mkdir -p "$_stage_abs/core/hooks" "$_stage_abs/core/templates" "$_stage_abs/docs/$lang"

    cp "$KIT_SRC/metronome" "$_stage_abs/metronome"
    cp "$KIT_SRC/.gitattributes" "$_stage_abs/.gitattributes"
    cp "$KIT_SRC/.gitignore" "$_stage_abs/.gitignore"

    mkdir -p "$target/$NS/state/tmp"
    _htmp="$target/$NS/state/tmp/hooks.$$.tgz"
    tar -C "$KIT_SRC/hooks" -cf "$_htmp" .
    tar -C "$_stage_abs/core/hooks" -xf "$_htmp"
    rm -f "$_htmp"
    if [ "$profile" = full ]; then
        mkdir -p "$_stage_abs/core/tools"
        cp "$KIT_SRC/tools/claim.py" "$_stage_abs/core/tools/claim.py"
        cp "$KIT_SRC/tools/dashboard.py" "$_stage_abs/core/tools/dashboard.py"
    fi

    cp "$KIT_SRC/docs/$lang/CORE.md" "$_stage_abs/core/CORE.md"
    cp "$KIT_SRC/templates/$lang/PROJECT.md" "$_stage_abs/core/templates/PROJECT.md"
    cp "$KIT_SRC/templates/$lang/device.sample" "$_stage_abs/core/templates/device.sample"
    cp "$KIT_SRC/templates/$lang/protected" "$_stage_abs/core/templates/protected"
    case "$profile" in
        standard|full)
            cp "$KIT_SRC/templates/$lang/task-card.md" "$_stage_abs/core/templates/task-card.md"
            cp "$KIT_SRC/templates/$lang/verdict.md" "$_stage_abs/core/templates/verdict.md" ;;
    esac
    if [ "$profile" = full ]; then
        cp "$KIT_SRC/templates/$lang/dev-ids.txt" "$_stage_abs/core/templates/dev-ids.txt"
    fi

    cp "$KIT_SRC/docs/$lang/SETUP.md" "$_stage_abs/docs/$lang/SETUP.md"
    cp "$KIT_SRC/docs/$lang/GUIDE.md" "$_stage_abs/docs/$lang/GUIDE.md"
    cp "$KIT_SRC/docs/$lang/DIAGRAMS.md" "$_stage_abs/docs/$lang/DIAGRAMS.md"
    case "$profile" in
        standard|full)
            cp "$KIT_SRC/docs/$lang/METHODOLOGY.md" "$_stage_abs/docs/$lang/METHODOLOGY.md"
            cp "$KIT_SRC/docs/$lang/ROLES.md" "$_stage_abs/docs/$lang/ROLES.md" ;;
    esac
    if [ "$profile" = full ]; then
        cp "$KIT_SRC/docs/$lang/COORDINATION.md" "$_stage_abs/docs/$lang/COORDINATION.md"
    fi
    return 0
}

swap_m_zone() {
    trash="$NS/state/tmp/trash.$$"
    _trash_abs="$target/$trash"
    rm -rf "$_trash_abs"
    mkdir -p "$_trash_abs"
    for _o in metronome .gitattributes .gitignore core docs; do
        if [ -e "$target/$NS/$_o" ]; then
            mv "$target/$NS/$_o" "$_trash_abs/$_o"
        fi
        mv "$target/$stage/$_o" "$target/$NS/$_o"
    done

    chmod +x "$target/$NS/metronome" 2>/dev/null || true
    for _h in "$target/$NS/core/hooks/"*; do
        if [ -f "$_h" ]; then chmod +x "$_h"; fi
    done
    return 0
}

configure_hookspath() {
    hp_set="$old_hp_set"
    hp_prev="$old_hp_prev"
    if in_git; then
        _cur=$(cur_hookspath)
        if [ -z "$_cur" ]; then
            git -C "$target" config core.hooksPath "$NS/core/hooks"
            hp_set=yes
            hp_prev=
        elif [ "$_cur" = "$NS/core/hooks" ]; then
            hp_set=yes
        elif [ "$_cur" = "$NS/hooks" ]; then
            # Legacy layout path: migrate to the new location.
            git -C "$target" config core.hooksPath "$NS/core/hooks"
            hp_set=yes
        else
            hp_set=no
            hp_prev="$_cur"
            warn "core.hooksPath is already set to $_cur - metronome hooks are NOT active"
            _col=$(framework_collisions)
            [ -n "$_col" ] && warn "detected competing hook managers:$_col"
        fi
    else
        hp_set=no
        warn "target is not a git repository - hooks are NOT active"
    fi
    return 0
}

framework_collisions() {
    _found=
    [ -d "$target/.husky" ]                  && _found="$_found .husky"
    [ -f "$target/lefthook.yml" ]            && _found="$_found lefthook.yml"
    [ -f "$target/lefthook.yaml" ]           && _found="$_found lefthook.yaml"
    [ -f "$target/.pre-commit-config.yaml" ] && _found="$_found .pre-commit-config.yaml"
    [ -d "$target/.githooks" ]               && _found="$_found .githooks"
    printf '%s' "$_found"
}

write_manifest() {
    _tmp="$target/$NS/state/tmp/manifest.$$"
    {
        printf 'namespace=%s\n' "$NS"
        printf 'version=%s\n' "$VERSION"
        printf 'layout=2\n'
        printf 'profile=%s\n' "$profile"
        printf 'lang=%s\n' "$lang"
        printf 'agents_md=%s\n' "$mode"
        printf 'hookspath_set=%s\n' "$hp_set"
        printf 'hookspath_previous=%s\n' "$hp_prev"
    } > "$_tmp"
    mv "$_tmp" "$target/$MANIFEST"
}

prune_legacy_paths() {
    rm -rf "$target/$NS/hooks" "$target/$NS/tools" "$target/$NS/templates"
    for _f in "$target/$NS/docs/"*.md; do
        if [ -f "$_f" ]; then rm -f "$_f"; fi
    done
    return 0
}

cleanup_tmp() {
    if [ -n "$stage" ]; then rm -rf "$target/$stage"; fi
    if [ -n "$trash" ]; then rm -rf "$target/$trash"; fi
    return 0
}

disp() { printf '%s' "$1" | sed 's/^ *//'; }

report() {
    _core_n=$(find "$target/$NS/core" -type f 2>/dev/null | wc -l | tr -d ' ')
    _docs_n=$(find "$target/$NS/docs" -type f 2>/dev/null | wc -l | tr -d ' ')
    _saved=$(disp "$saved_u"); [ -n "$_saved" ] || _saved='-'
    _created=$(disp "$created_u"); [ -n "$_created" ] || _created='-'

    say "metronome $VERSION: $action (layout=2, profile=$profile, lang=$lang)"
    say "  replaced: core/ ($_core_n files), docs/$lang/ ($_docs_n files), metronome, manifest.txt, .gitattributes, .gitignore"
    say "  saved:    $_saved"
    say "  created:  $_created"
    if [ "$hp_set" = yes ]; then
        say "  core.hooksPath: $NS/core/hooks (ours)"
    else
        say "  core.hooksPath: not touched: ${hp_prev:-unset} (hooks inactive)"
    fi
}

apply_layout2() {
    check_block_pairing
    ensure_dirs

    saved_u=
    created_u=
    seed_project
    seed_protected
    seed_dev_ids
    seed_device_legacy

    backup_m_zone
    build_stage
    swap_m_zone

    # AGENTS.md block.
    _a="$target/$AGENTS"
    if [ -f "$_a" ]; then
        [ -n "$old_mode" ] && mode=$old_mode || mode=injected
    else
        mode=created
        : > "$_a"
    fi
    do_block_write

    configure_hookspath
    write_manifest

    if [ "$legacy" = 1 ] || [ "$resume" = 1 ]; then
        prune_legacy_paths
    fi
    cleanup_tmp
    report
}

migrate() {
    read_legacy_data
    legacy_seed=1
    action="migrated layout 1 -> 2"

    _oldver=$(manifest_get version)
    [ -n "$_oldver" ] || _oldver=1
    _oldver=$(printf '%s' "$_oldver" | sed 's/[^A-Za-z0-9._-]/_/g')
    _bak="$target/$NS.bak.$_oldver"
    if [ -e "$_bak" ]; then
        _bak="$_bak.$(date +%Y%m%d%H%M%S)"
    fi
    mkdir -p "$_bak/user-data"
    tar -C "$target" -czf "$_bak/metronome.tgz" "$NS"
    if [ -n "$legacy_registry" ]; then
        cp "$legacy_registry" "$_bak/user-data/dev-ids.txt"
    fi

    apply_layout2

    say "migration details:"
    if [ -n "$legacy_registry" ]; then
        say "  transferred: $legacy_registry_label -> $NS/config/dev-ids.txt"
    fi
    if [ -n "$legacy_protected" ]; then
        say "  transferred: git config metronome.protected -> $NS/config/protected"
    fi
    if [ -n "$legacy_devid" ] || [ -n "$legacy_email" ]; then
        say "  transferred: git config metronome.devId/email -> $NS/config/device"
    fi
    if [ -f "$target/$NS/PROJECT.md" ]; then
        say "  kept:        $NS/PROJECT.md (untouched)"
    fi
    say "  deleted:     $NS/hooks/, $NS/tools/, $NS/templates/, flat $NS/docs/*.md"
    say "  backup:      $_bak"
    say "  rollback:    rm -rf \"$NS\" && tar -xzf \"$_bak/metronome.tgz\" -C \"$target\""
    say "  rollback:    git config core.hooksPath $NS/hooks"
    say "  reminder:    commit the removed legacy paths in the main branch"
}

print_dry_run() {
    say "metronome $VERSION: dry-run (no changes)"
    say "  target:  $target"
    if [ "$legacy" = 1 ]; then
        say "  action:  migrate layout 1 -> 2"
    elif [ -f "$target/$MANIFEST" ]; then
        say "  action:  update"
    else
        say "  action:  install"
    fi
    say "  layout:  2"
    say "  profile: $profile"
    say "  lang:    $lang"
    say "  would replace: metronome, .gitattributes, .gitignore, core/, docs/$lang/, manifest.txt"
    say "  would seed (create-if-absent): PROJECT.md, config/protected$([ "$profile" = full ] && printf ', config/dev-ids.txt')"
    if [ "$cmd" = install ] && [ "$no_init" != 1 ]; then
        say "  would init device: config/device (generated id$([ -n "$init_id" ] && printf ' %s' "$init_id"), email), PROJECT.md auto-fill"
        say "  would run: .metronome/metronome doctor"
    else
        say "  init: skipped"
    fi
    if [ "$legacy" = 1 ]; then
        _oldver=$(manifest_get version)
        [ -n "$_oldver" ] || _oldver=1
        _oldver=$(printf '%s' "$_oldver" | sed 's/[^A-Za-z0-9._-]/_/g')
        say "  would back up to: $NS.bak.$_oldver/"
        say "  would prune: $NS/hooks/, $NS/tools/, $NS/templates/, flat $NS/docs/*.md"
    fi
    say "next: run the same command without --dry-run"
}

# --- device init + commit suggestion (install only) -------------------------
# The CLI owns the single device/PROJECT.md logic (kit/metronome init). The
# installer only drives it: run with --no-doctor, then run doctor itself so the
# installer can print one final `next:` and a commit/push suggestion.
run_cli_init() {
    _log="$target/$NS/state/tmp/init.$$"
    mkdir -p "$target/$NS/state/tmp"
    set +e
    (
        cd "$target" || exit 1
        set -- init --no-doctor
        if [ -n "$init_id" ]; then set -- "$@" --id "$init_id"; fi
        if [ -n "$init_email" ]; then set -- "$@" --email "$init_email"; fi
        if [ "$init_nofill" = 1 ]; then set -- "$@" --no-fill; fi
        if [ "$init_force" = 1 ]; then set -- "$@" --force; fi
        sh .metronome/metronome "$@"
    ) > "$_log" 2>&1
    _rc=$?
    set -e
    grep -v '^next:' "$_log" || true
    rm -f "$_log"
    return "$_rc"
}

run_cli_doctor() {
    _log="$target/$NS/state/tmp/doctor.$$"
    mkdir -p "$target/$NS/state/tmp"
    set +e
    ( cd "$target" && sh .metronome/metronome doctor ) > "$_log" 2>&1
    _rc=$?
    set -e
    grep -v '^next:' "$_log" || true
    rm -f "$_log"
    return "$_rc"
}

current_branch() { git -C "$target" rev-parse --abbrev-ref HEAD 2>/dev/null || true; }

base_branch() {
    _bb=$(git -C "$target" symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || true)
    _bb=${_bb#origin/}
    [ -n "$_bb" ] || _bb=main
    printf '%s' "$_bb"
}

commit_install() {
    _br=$(current_branch); _base=$(base_branch)
    if [ -z "$_br" ] || [ "$_br" = HEAD ]; then
        warn "not committing: detached HEAD"
        return 1
    fi
    if [ "$_br" != "$_base" ]; then
        warn "not committing: current branch '$_br' is not the main branch '$_base'"
        return 1
    fi
    git -C "$target" add .metronome AGENTS.md || return 1
    # File-mode is recorded at `git add`. A Windows commit otherwise stores the
    # CLI and hooks as 100644, so a POSIX clone's `init`/hooks silently lose the
    # executable bit. Pin 100755 in the index (no-op where it is already set).
    git -C "$target" add --chmod=+x .metronome/metronome .metronome/core/hooks || return 1
    if git -C "$target" diff --cached --quiet -- .metronome AGENTS.md; then
        say "commit: nothing to commit"
        return 0
    fi
    git -C "$target" commit -m "chore: install metronome" -- .metronome AGENTS.md || return 1
    say "commit: chore: install metronome"
    return 0
}

push_install() {
    _br=$(current_branch)
    if ! git -C "$target" remote get-url origin >/dev/null 2>&1; then
        warn "not pushing: no 'origin' remote"
        return 1
    fi
    if git -C "$target" push origin "$_br"; then
        say "push: origin $_br"
        return 0
    fi
    warn "push failed; the install is READY locally"
    return 1
}

print_commit_help() {
    _br=$(current_branch); { [ -n "$_br" ] && [ "$_br" != HEAD ]; } || _br=main
    say "to share this install (commit + push):"
    say "  git add .metronome AGENTS.md"
    say "  git add --chmod=+x .metronome/metronome .metronome/core/hooks"
    say "  git commit -m \"chore: install metronome\""
    say "  git push origin $_br"
    say "note: other devices see .metronome/ only after you push."
}

# --- global tool install ----------------------------------------------------
# Two levels stay separate: the tool (this cache + dispatcher, once per machine)
# and the project artifact (.metronome/, committed). --global only builds the
# tool; `metronome install` in a project installs the artifact.
write_dispatcher() { # path
    _d="$1.tmp.$$"
    cat > "$_d" <<'DISPATCHER'
#!/bin/sh
# metronome dispatcher: tool commands everywhere, project commands inside a
# metronome project. Generated by `install.sh --global`; edit only via reinstall.
set -eu
URL=${METRONOME_URL:-https://github.com/Ilz84/metronome.git}
SHARE=${METRONOME_SHARE-${HOME:-}/.local/share/metronome}
BIN=${METRONOME_BIN-${HOME:-}/.local/bin}
next() { printf 'next: %s\n' "$*"; }
die() { printf 'metronome: %s\n' "$*" >&2; next "metronome --help"; exit 64; }
safe_dir() { # value label: refuse empty/relative / '/' / '.' / '..' / HOME
    # Keep in sync with normalize_global_path in install.sh.
    [ -n "$1" ] || { printf 'metronome: refusing unsafe %s: empty path\n' "$2" >&2; next "check METRONOME_SHARE/METRONOME_BIN"; exit 1; }
    case "$1" in
        /*|[A-Za-z]:[/\\]*) : ;;
        *) printf 'metronome: refusing unsafe %s: %s (not an absolute path)\n' "$2" "$1" >&2; next "check METRONOME_SHARE/METRONOME_BIN"; exit 1 ;;
    esac
    p=$1
    while [ "${p%/}" != "$p" ] && [ "$p" != "/" ]; do p=${p%/}; done
    case "$p" in
        /|.|..) printf 'metronome: refusing unsafe %s: %s\n' "$2" "$1" >&2; next "check METRONOME_SHARE/METRONOME_BIN"; exit 1 ;;
    esac
    ps=$(printf '%s' "$p" | sed 's|\\|/|g')
    case "$ps" in
        [A-Za-z]:|[A-Za-z]:/) printf 'metronome: refusing unsafe %s: %s (drive root)\n' "$2" "$1" >&2; next "check METRONOME_SHARE/METRONOME_BIN"; exit 1 ;;
    esac
    case "/$ps/" in
        */../*) printf 'metronome: refusing unsafe %s: %s (.. component)\n' "$2" "$1" >&2; next "check METRONOME_SHARE/METRONOME_BIN"; exit 1 ;;
    esac
    if [ -n "${HOME:-}" ]; then
        h=$(printf '%s' "$HOME" | sed 's|\\|/|g')
        while [ "${h%/}" != "$h" ] && [ "$h" != "/" ]; do h=${h%/}; done
        pn=$(printf '%s' "$ps" | tr 'A-Z' 'a-z' | sed 's|^\([a-z]\):|/\1|')
        hn=$(printf '%s' "$h" | tr 'A-Z' 'a-z' | sed 's|^\([a-z]\):|/\1|')
        if [ "$pn" = "$hn" ]; then
            printf 'metronome: refusing unsafe %s: %s (HOME)\n' "$2" "$1" >&2
            next "check METRONOME_SHARE/METRONOME_BIN"; exit 1
        fi
    fi
}
safe_dir "$SHARE" METRONOME_SHARE
safe_dir "$BIN" METRONOME_BIN
cur=$(cat "$SHARE/current" 2>/dev/null || true)
case "$cur" in
    [0-9]*.[0-9]*.[0-9]*) ;;
    *)
        printf 'metronome: tool not installed (current: %s)\n' "${cur:-missing}" >&2
        next "run bootstrap.sh, or: install.sh --global"
        exit 4 ;;
esac
KIT="$SHARE/kit/$cur"
if [ ! -f "$KIT/install.sh" ]; then
    printf 'metronome: cached kit missing: %s\n' "$KIT" >&2
    next "metronome selfupdate"
    exit 4
fi

root=$(git rev-parse --show-toplevel 2>/dev/null || true)
project=
if [ -n "$root" ] && [ -f "$root/.metronome/metronome" ]; then project=$root; fi

usage() {
    cat <<'EOF'
usage: metronome <command> [args]

Tool (any directory):
  install [target] [profile=] [lang=] [--commit|--push] [--no-init] [--dry-run]
  update  [target] [profile=] [lang=] [--dry-run]
  uninstall [target] [--yes]      remove the project artifact (.metronome + AGENTS block)
  selfuninstall [--yes]           remove the tool (dispatcher + cache)
  selfupdate [<version>|--from <path>] [--check]
  version                    tool version (+ project version and drift)
  --help

Inside a metronome project (forwarded to .metronome/metronome):
  start, doctor, status, init, board, task, verdict, merge, lang, upgrade

Env: METRONOME_SHARE, METRONOME_BIN, METRONOME_URL.
EOF
    next "metronome install"
}

show_version() {
    printf 'tool: %s\n' "$cur"
    if [ -n "$project" ]; then
        pv=$(sed -n 's/^version=//p' "$project/.metronome/manifest.txt" 2>/dev/null | sed -n 1p)
        [ -n "$pv" ] || pv=unknown
        printf 'project: %s' "$pv"
        if [ "$pv" != "$cur" ]; then printf '  (drift: metronome update)'; fi
        printf '\n'
    fi
    next "-"
    exit 0
}

latest_tag() {
    if [ -n "${METRONOME_TAGS_FILE:-}" ]; then
        sed -n 's#.*refs/tags/##p' "$METRONOME_TAGS_FILE"
    else
        git ls-remote --tags --refs "$URL" 'v*' 2>/dev/null | sed -n 's#.*refs/tags/##p'
    fi | awk '/^v[0-9]+\.[0-9]+\.[0-9]+$/ {
            n = split(substr($0, 2), a, ".")
            printf "%d %d %d %s\n", a[1], a[2], a[3], $0
        }' | sort -n -k1,1 -k2,2 -k3,3 | tail -n 1 | awk '{ print $4 }'
}

do_selfupdate() {
    from=; want=; check=0
    while [ $# -gt 0 ]; do
        case "$1" in
            --from)  [ $# -ge 2 ] || die "selfupdate: --from requires a path"
                     from=$2; shift ;;
            --from=*) from=${1#--from=} ;;
            --check) check=1 ;;
            -*) die "selfupdate: unknown option: $1" ;;
            *) [ -z "$want" ] || die "selfupdate: at most one version"; want=$1 ;;
        esac
        shift
    done
    if [ -n "$from" ]; then
        src=$from
    else
        if [ -z "$want" ]; then
            want=$(latest_tag)
            [ -n "$want" ] || { printf 'metronome: no release tags found\n' >&2; next "metronome selfupdate --from <kit-dir>"; exit 1; }
        fi
        case "$want" in v*) ref=$want ;; *) ref="v$want" ;; esac
        case "$ref" in v[0-9]*) ;; *) die "selfupdate: invalid version/tag: $want" ;; esac
        if [ "$check" = 1 ]; then
            printf '%s\n' "$ref"
            next "-"
            exit 0
        fi
        tmp=$(mktemp -d)
        trap 'rm -rf "$tmp"' EXIT INT TERM
        git clone --quiet --depth 1 --branch "$ref" "$URL" "$tmp/kit" || { printf 'metronome: clone failed: %s\n' "$ref" >&2; exit 1; }
        src="$tmp/kit"
        want_version=${ref#v}
        got_version=$(cat "$src/VERSION" 2>/dev/null || true)
        if [ "$got_version" != "$want_version" ]; then
            printf 'metronome: VERSION mismatch for %s (got %s)\n' "$ref" "${got_version:-none}" >&2
            exit 1
        fi
    fi
    if [ "$check" = 1 ]; then
        if [ ! -f "$src/install.sh" ]; then
            printf 'metronome: not a metronome kit: %s\n' "$src" >&2
            next "metronome selfupdate --from <kit-dir>"
            exit 1
        fi
        printf '%s\n' "$(cat "$src/VERSION" 2>/dev/null || true)"
        next "-"
        exit 0
    fi
    if [ ! -f "$src/install.sh" ] || [ ! -d "$src/kit" ]; then
        printf 'metronome: not a metronome kit: %s\n' "$src" >&2
        next "metronome selfupdate --from <kit-dir>"
        exit 1
    fi
    sh "$src/install.sh" --global
}

cmd=${1:-}
case "$cmd" in
    --help|-h) usage; exit 0 ;;
    version|--version|-V) show_version ;;
    selfupdate) shift; do_selfupdate "$@"; exit 0 ;;
    install)
        shift
        case "${1:-}" in
            ""|-*|*=*) target=${root:-.} ;;
            *) target=$1; shift ;;
        esac
        exec sh "$KIT/install.sh" install "$target" "$@"
        ;;
    update)
        shift
        case "${1:-}" in
            ""|-*|*=*) target=${root:-.} ;;
            *) target=$1; shift ;;
        esac
        exec sh "$KIT/install.sh" update "$target" "$@"
        ;;
    uninstall)
        shift
        target=; _yes=
        while [ $# -gt 0 ]; do
            case "$1" in
                -y|--yes) _yes=--yes ;;
                profile=*|lang=*) die "uninstall: unexpected argument: $1" ;;
                -*) die "uninstall: unknown option: $1" ;;
                *) if [ -n "$target" ]; then die "uninstall: unexpected argument: $1"; fi
                   target=$1 ;;
            esac
            shift
        done
        if [ -z "$target" ]; then
            if [ -n "$root" ]; then
                target=$root
            else
                printf 'metronome: NOT_READY: not inside a git repository (pass a target path)\n' >&2
                next "metronome uninstall <target>"
                exit 4
            fi
        fi
        if [ ! -d "$target" ]; then
            die "uninstall: directory not found: $target"
        fi
        if [ -n "$_yes" ]; then
            exec sh "$KIT/install.sh" uninstall "$target" "$_yes"
        fi
        exec sh "$KIT/install.sh" uninstall "$target"
        ;;
    selfuninstall)
        shift
        _yes=
        while [ $# -gt 0 ]; do
            case "$1" in
                -y|--yes) _yes=--yes ;;
                -*) die "selfuninstall: unknown option: $1" ;;
                *) die "selfuninstall: unexpected argument: $1" ;;
            esac
            shift
        done
        if [ -n "$_yes" ]; then
            exec sh "$KIT/install.sh" --global --uninstall "$_yes"
        fi
        exec sh "$KIT/install.sh" --global --uninstall
        ;;
esac

[ -n "$cmd" ] || { usage; exit 0; }
if [ -z "$project" ] && [ "$cmd" = upgrade ]; then
    die "upgrade works inside a metronome project (run it there)"
fi

if [ -n "$project" ]; then
    if [ "$cmd" = upgrade ]; then
        shift
        if [ -n "${1:-}" ]; then exec sh "$project/.metronome/metronome" upgrade "$@"; fi
        exec sh "$project/.metronome/metronome" upgrade "$KIT"
    fi
    [ $# -gt 0 ] && shift || true
    exec sh "$project/.metronome/metronome" "$cmd" "$@"
fi

die "unknown tool command: $cmd"
DISPATCHER
    chmod +x "$_d" 2>/dev/null || true
    mv "$_d" "$1"
}

do_global_install() {
    resolve_global_paths
    _version=$VERSION
    _kitdir="$_share/kit/$_version"
    mkdir -p "$_share/kit" "$_bin"

    _tmp="$_share/kit/.tmp.$$"
    rm -rf "$_tmp"
    mkdir -p "$_tmp"
    cp "$DIR/install.sh" "$_tmp/install.sh"
    cp "$DIR/VERSION" "$_tmp/VERSION"
    [ -f "$DIR/AGENTS-BLOCK.md" ] && cp "$DIR/AGENTS-BLOCK.md" "$_tmp/"
    [ -f "$DIR/AGENTS-BLOCK.ru.md" ] && cp "$DIR/AGENTS-BLOCK.ru.md" "$_tmp/"
    [ -f "$DIR/bootstrap.sh" ] && cp "$DIR/bootstrap.sh" "$_tmp/"
    cp -R "$DIR/kit" "$_tmp/kit"
    chmod +x "$_tmp/install.sh" 2>/dev/null || true

    # Swap on the same filesystem: old cache aside, new in place, then `current`.
    _old="$_kitdir.old.$$"
    rm -rf "$_old"
    if [ -e "$_kitdir" ]; then mv "$_kitdir" "$_old"; fi
    mv "$_tmp" "$_kitdir"
    _cur="$_share/.current.$$"
    printf '%s\n' "$_version" > "$_cur"
    mv "$_cur" "$_share/current"
    rm -rf "$_old"

    write_dispatcher "$_bin/metronome"

    say "metronome: global install"
    say "  kit       v$_version -> $_kitdir"
    say "  command   $_bin/metronome"
    case ":$PATH:" in
        *":$_bin:"*) say "  PATH      $_bin (already on PATH)" ;;
        *) say "  PATH      add to your shell profile: export PATH=\"$_bin:\$PATH\"" ;;
    esac
    next "cd <your-project> && metronome install"
}

do_install() {
    [ -d "$KIT_SRC" ] || die "kit directory not found next to the script ($KIT_SRC)"
    [ -f "$KIT_SRC/metronome" ] || die "kit is incomplete: $KIT_SRC/metronome is missing"
    ensure_repo_root
    detect_layout
    prepare_params

    if [ "$dry_run" = 1 ]; then
        print_dry_run
        return 0
    fi

    if [ "$legacy" = 1 ]; then
        migrate
        return 0
    fi

    if [ "$resume" = 1 ]; then
        read_legacy_data
        legacy_seed=1
    else
        legacy_seed=0
    fi
    if [ -f "$target/$MANIFEST" ]; then
        action=updated
    else
        action=installed
    fi
    apply_layout2

    # Device + PROJECT.md + doctor: on `install` only. `update` must not touch
    # user/session state (LIF-5 U5) nor turn a registry-less update into an error.
    if [ "$cmd" != install ]; then
        return 0
    fi
    if [ "$no_init" = 1 ]; then
        say "init: skipped (--no-init)"
        next "run: .metronome/metronome init && .metronome/metronome doctor"
        return 0
    fi
    if ! in_git; then
        warn "target is not a git repository - device init skipped"
        next "git init, then re-run: sh <kit-checkout>/install.sh install $target"
        return 0
    fi

    if ! run_cli_init; then
        say "ERROR: device init failed; the layout is installed"
        next "review the output above, then: .metronome/metronome init"
        exit 1
    fi

    _drc=0
    run_cli_doctor || _drc=$?
    if [ "$_drc" -eq 4 ]; then
        # The layout and device are in place; readiness is not. A foreign
        # core.hooksPath is a supported "warn, do not touch" state, so install
        # itself succeeds and points at doctor for the fix (rc4 stays the gate
        # of `doctor`/`start`, not of the installer).
        print_commit_help
        next "run the fix commands above, then: .metronome/metronome doctor"
        return 0
    fi
    if [ "$_drc" -ne 0 ]; then
        say "ERROR: doctor failed (rc=$_drc)"
        next "review the output above, then: .metronome/metronome doctor"
        exit 1
    fi

    _committed=0
    if [ "$do_commit" = 1 ]; then
        if commit_install; then _committed=1; fi
    elif [ -t 0 ]; then
        printf 'commit and push the install? [y/N] ' >&2
        read -r _ans || _ans=
        case "$_ans" in
            y|Y|yes|YES) if commit_install; then _committed=1; do_push=1; fi ;;
        esac
    fi

    _pushed=0
    if [ "$do_push" = 1 ] && [ "$_committed" = 1 ]; then
        if push_install; then _pushed=1; fi
    fi

    if [ "$_pushed" = 1 ]; then
        say "other devices: git pull && .metronome/metronome init"
        next "metronome start"
        return 0
    fi
    _br=$(current_branch); { [ -n "$_br" ] && [ "$_br" != HEAD ]; } || _br=main
    if [ "$_committed" = 1 ]; then
        say "to share this install: git push origin $_br"
        next "git push origin $_br   (then: metronome start)"
        return 0
    fi
    print_commit_help
    next "git add .metronome AGENTS.md && git add --chmod=+x .metronome/metronome .metronome/core/hooks && git commit -m \"chore: install metronome\" && git push origin $_br"
    return 0
}

do_status() {
    ensure_repo_root
    say "metronome status: $target"
    if [ -f "$target/$MANIFEST" ]; then
        _ver=$(manifest_get version)
        _lay=$(manifest_get layout); _lay=${_lay:-1}
        _prof=$(manifest_get profile); _prof=${_prof:-standard}
        _lang=$(manifest_get lang); _lang=${_lang:-en}
        say "  installed: yes"
        say "  version:   ${_ver:-unknown}"
        say "  layout:    $_lay"
        say "  profile:   $_prof"
        say "  lang:      $_lang"
        # Drift: the managed block's marker version vs the installed version.
        _ba="$target/$AGENTS"
        if [ -f "$_ba" ] && grep -qF "$BEGIN_PREFIX" "$_ba" 2>/dev/null; then
            _bver=$(sed -n "s/.*$BEGIN_PREFIX v\([^ ]*\) -->.*/\1/p" "$_ba" | sed -n 1p)
            if [ -n "$_bver" ] && [ -n "$_ver" ] && [ "$_bver" != "$_ver" ]; then
                say "  drift:     $AGENTS block is v$_bver, installed v$_ver - run: update"
            fi
        fi
    elif [ -d "$target/$NS" ]; then
        say "  installed: no (found $NS without manifest.txt)"
    else
        say "  installed: no"
    fi

    _a="$target/$AGENTS"
    if [ -f "$_a" ] && grep -qF "$BEGIN_PREFIX" "$_a" 2>/dev/null; then
        if grep -qF "$END" "$_a" 2>/dev/null; then
            say "  block in $AGENTS: present"
        else
            say "  block in $AGENTS: present but UNPAIRED (missing end marker)"
        fi
    else
        say "  block in $AGENTS: absent"
    fi

    if [ -f "$target/$MANIFEST" ]; then
        _lang=$(manifest_get lang); _lang=${_lang:-en}
        if [ -d "$target/$NS/docs/$_lang" ]; then
            _sets=
            for _d in "$target/$NS/docs/"*/; do
                [ -d "$_d" ] || continue
                _n=${_d%/}; _n=${_n##*/}
                _sets="$_sets $_n"
            done
            _sets=$(disp "$_sets")
            if [ "$_sets" = "$_lang" ]; then
                say "  docs:      $NS/docs/$_lang (ok)"
            else
                say "  docs:      $NS/docs/$_lang expected; found: ${_sets:-none} (mismatch)"
            fi
        else
            say "  docs:      $NS/docs/$_lang MISSING"
        fi
    fi

    if in_git; then
        _cur=$(cur_hookspath)
        if [ -z "$_cur" ]; then
            say "  core.hooksPath: unset - metronome hooks inactive"
        elif [ "$_cur" = "$NS/core/hooks" ]; then
            if [ -d "$target/$NS/core/hooks" ]; then
                say "  core.hooksPath: $_cur (ours)"
            else
                say "  core.hooksPath: $_cur (ours, but the directory is missing - hooks dead)"
            fi
        elif [ "$_cur" = "$NS/hooks" ]; then
            if [ -d "$target/$NS/hooks" ]; then
                say "  core.hooksPath: $_cur (legacy ours - run update to migrate)"
            else
                say "  core.hooksPath: $_cur (legacy path, directory missing - hooks dead)"
            fi
        else
            say "  core.hooksPath: $_cur (foreign) - metronome hooks inactive"
        fi
        _col=$(framework_collisions)
        [ -n "$_col" ] && say "  competing hook managers:$_col"
    else
        say "  git:       no (hooks inactive)"
    fi

    _saved=
    for _p in PROJECT.md config/dev-ids.txt config/protected config/device state; do
        [ -e "$target/$NS/$_p" ] && _saved="$_saved $_p"
    done
    _saved=$(disp "$_saved")
    say "  saved user data: ${_saved:-none}"
}

do_uninstall() {
    if in_git; then
        _rr=$(git -C "$target" rev-parse --show-toplevel 2>/dev/null || true)
        if [ -n "$_rr" ]; then
            _rr=$(CDPATH= cd -- "$_rr" && pwd -P)
            if [ "$_rr" != "$target" ]; then
                fail_next "target is not the git repository root (repo root: $_rr)" \
                    "sh install.sh uninstall $_rr"
            fi
        fi
    fi
    # Idempotent: nothing metronome-owned is present -> report and return 0.
    _present=0
    _had_block=0
    for _x in manifest.txt metronome .gitattributes .gitignore core docs; do
        if [ -e "$target/$NS/$_x" ]; then _present=1; fi
    done
    if [ -f "$target/$AGENTS" ] && grep -qF "$BEGIN_PREFIX" "$target/$AGENTS" 2>/dev/null; then
        _present=1; _had_block=1
    fi
    if in_git; then
        case "$(cur_hookspath)" in
            "$NS/core/hooks"|"$NS/hooks") _present=1 ;;
        esac
    fi
    if [ "$_present" = 0 ]; then
        say "metronome: already uninstalled from $target"
        next "-"
        return 0
    fi
    # Human guard: prompt only on a terminal, so scripted/CI use stays
    # non-interactive; --yes/-y skips the prompt explicitly.
    if [ "$yes" -ne 1 ] && [ -t 0 ]; then
        printf 'Remove the metronome-owned zone from %s? [y/N] ' "$target" >&2
        read -r _ans || _ans=
        case "$_ans" in
            y|Y|yes|YES) : ;;
            *) say "aborted: nothing was removed"; next "-"; exit 0 ;;
        esac
    fi
    _mode=$(manifest_get agents_md)
    _hp_prev=$(manifest_get hookspath_previous)

    # 1. Remove the managed block (only when markers are paired).
    _a="$target/$AGENTS"
    if [ -f "$_a" ]; then
        do_block_remove
        if { [ "$_mode" = created ] || { [ -z "$_mode" ] && [ "$_had_block" = 1 ]; }; } \
            && ! grep -q '[^[:space:]]' "$_a" 2>/dev/null; then
            rm -f "$_a"
        fi
    fi

    # 2. Restore core.hooksPath only if it is ours.
    if in_git; then
        _cur=$(cur_hookspath)
        case "$_cur" in
            "$NS/core/hooks"|"$NS/hooks")
                git -C "$target" config --unset core.hooksPath || true
                if [ -n "$_hp_prev" ]; then
                    git -C "$target" config core.hooksPath "$_hp_prev"
                fi ;;
        esac
    fi

    # 3. Remove the M-zone; preserve U (PROJECT.md, config/) and state/.
    rm -rf "$target/$NS/core" "$target/$NS/docs"
    rm -f "$target/$NS/metronome" "$target/$NS/manifest.txt" \
          "$target/$NS/.gitattributes" "$target/$NS/.gitignore"
    rmdir "$target/$NS" 2>/dev/null || true

    say "metronome: uninstalled from $target"
    say "  removed: .metronome/{core,docs,metronome,manifest.txt}, AGENTS.md block"
    _kept=
    for _p in PROJECT.md config state; do
        if [ -e "$target/$NS/$_p" ]; then
            if [ "$_p" = PROJECT.md ]; then _kept="${_kept:+$_kept }$_p"
            else _kept="${_kept:+$_kept }$_p/"
            fi
        fi
    done
    if [ -d "$target/agents" ]; then _kept="${_kept:+$_kept }agents/"; fi
    say "  kept:    ${_kept:-none}"

    # 4. Honest residual check (T5.2 / spec_layout section 9).
    _preserved=0
    for _p in PROJECT.md config state; do
        if [ -e "$target/$NS/$_p" ]; then
            say "  preserved (user-owned, remove manually if desired): $NS/$_p"
            _preserved=1
        fi
    done

    for _b in "$target/$NS.bak" "$target/$NS.bak."*; do
        if [ -e "$_b" ]; then
            _bn=${_b##*/}
            say "  kept: $_bn (backup; remove after verifying)"
        fi
    done

    _left=0
    if [ -f "$target/$AGENTS" ] && grep -qF "$BEGIN_PREFIX" "$target/$AGENTS" 2>/dev/null; then
        warn "metronome markers remain in $AGENTS"; _left=$((_left + 1))
    fi
    if in_git; then
        _cur=$(cur_hookspath)
        case "$_cur" in
            "$NS"/*) warn "core.hooksPath still points into $NS: $_cur"; _left=$((_left + 1)) ;;
        esac
        for _k in devId email protected noreply; do
            _v=$(git -C "$target" config --get "metronome.$_k" 2>/dev/null || true)
            [ -n "$_v" ] && { say "  residual: git config metronome.$_k (installer never wrote/removed it)"; _left=$((_left + 1)); }
        done
        if git -C "$target" show-ref --verify --quiet refs/heads/claims 2>/dev/null; then
            say "  residual: local branch claims"; _left=$((_left + 1))
        fi
        if git -C "$target" show-ref --verify --quiet refs/remotes/origin/claims 2>/dev/null; then
            say "  residual: remote-tracking branch origin/claims"; _left=$((_left + 1))
        fi
    fi
    [ -d "$target/agents" ] && { say "  residual: agents/ (task cards and verdicts)"; _left=$((_left + 1)); }
    for _shim in CLAUDE.md GEMINI.md .cursorrules; do
        [ -e "$target/$_shim" ] && { say "  residual: shim $_shim (not managed by metronome)"; _left=$((_left + 1)); }
    done

    if [ "$_left" = 0 ]; then
        say "  residual check: clean (no metronome traces outside preserved user data)"
    else
        say "  residual check: $_left item(s) to review - see above"
    fi
    if in_git; then
        next "git add -A && git commit -m \"chore: remove metronome\""
    else
        next "-"
    fi
}

# --- global tool uninstall --------------------------------------------------
# Refuse obviously dangerous target roots: empty, relative, '/', '.', '..',
# $HOME, or any '..' component. A bad METRONOME_SHARE/METRONOME_BIN must never
# turn into `rm -rf /`, `rm -rf ~`, or a cwd-relative deletion. Sets _gp (no
# command substitution, so the error path can still print its `next:` line).
normalize_global_path() { # value label; sets _gp
    _v=$1; _lbl=$2
    if [ -z "$_v" ]; then
        fail_next "refusing unsafe $_lbl: empty path" "check METRONOME_SHARE/METRONOME_BIN"
    fi
    case "$_v" in
        /*|[A-Za-z]:[/\\]*) : ;;
        *) fail_next "refusing unsafe $_lbl: $_v (not an absolute path)" "check METRONOME_SHARE/METRONOME_BIN" ;;
    esac
    _p=$_v
    while [ "${_p%/}" != "$_p" ] && [ "$_p" != "/" ]; do _p=${_p%/}; done
    case "$_p" in
        /|.|..) fail_next "refusing unsafe $_lbl: $_v" "check METRONOME_SHARE/METRONOME_BIN" ;;
    esac
    _ps=$(printf '%s' "$_p" | sed 's|\\|/|g')
    case "$_ps" in
        [A-Za-z]:|[A-Za-z]:/) fail_next "refusing unsafe $_lbl: $_v (drive root)" "check METRONOME_SHARE/METRONOME_BIN" ;;
    esac
    case "/$_ps/" in
        */../*) fail_next "refusing unsafe $_lbl: $_v (.. component)" "check METRONOME_SHARE/METRONOME_BIN" ;;
    esac
    if [ -n "${HOME:-}" ]; then
        # Compare both forms cross-platform: Git Bash HOME is /c/Users/X while
        # a Windows-style path is C:\Users\X or C:/Users/X (same location).
        _h=$(printf '%s' "$HOME" | sed 's|\\|/|g')
        while [ "${_h%/}" != "$_h" ] && [ "$_h" != "/" ]; do _h=${_h%/}; done
        _pn=$(printf '%s' "$_ps" | tr 'A-Z' 'a-z' | sed 's|^\([a-z]\):|/\1|')
        _hn=$(printf '%s' "$_h" | tr 'A-Z' 'a-z' | sed 's|^\([a-z]\):|/\1|')
        if [ "$_pn" = "$_hn" ]; then
            fail_next "refusing unsafe $_lbl: $_v (HOME)" "check METRONOME_SHARE/METRONOME_BIN"
        fi
    fi
    _gp=$_p
}

global_path_present() { # path: true for a file/dir or a dangling symlink
    [ -e "$1" ] || [ -L "$1" ]
}

resolve_global_paths() {
    if [ -z "${HOME:-}" ] && { [ -z "${METRONOME_SHARE+x}" ] || [ -z "${METRONOME_BIN+x}" ]; }; then
        fail_next "refusing unsafe global paths: HOME is not set" \
            "export HOME, or set METRONOME_SHARE and METRONOME_BIN"
    fi
    normalize_global_path "${METRONOME_SHARE-${HOME:-}/.local/share/metronome}" METRONOME_SHARE
    _share=$_gp
    normalize_global_path "${METRONOME_BIN-${HOME:-}/.local/bin}" METRONOME_BIN
    _bin=$_gp
}

do_global_uninstall() {
    resolve_global_paths
    _disp="$_bin/metronome"
    if ! global_path_present "$_disp" && ! global_path_present "$_share"; then
        say "metronome: already uninstalled"
        next "-"
        return 0
    fi
    if [ "$yes" -ne 1 ] && [ -t 0 ]; then
        printf 'Remove the metronome tool (%s and %s)? [y/N] ' "$_disp" "$_share" >&2
        read -r _ans || _ans=
        case "$_ans" in
            y|Y|yes|YES) : ;;
            *) say "aborted: nothing was removed"; next "-"; exit 0 ;;
        esac
    fi
    _removed=
    if global_path_present "$_disp"; then
        rm -f "$_disp" 2>/dev/null || true
        if ! global_path_present "$_disp"; then _removed="$_disp"; fi
    fi
    if global_path_present "$_share"; then
        rm -rf "$_share" 2>/dev/null || true
        if ! global_path_present "$_share"; then _removed="${_removed:+$_removed, }$_share"; fi
    fi
    if global_path_present "$_disp" || global_path_present "$_share"; then
        fail_next "could not remove the metronome tool completely" \
            "close processes using the tool, then retry: sh <kit-checkout>/install.sh --global --uninstall"
    fi
    say "metronome: tool removed"
    say "  removed: $_removed"
    say "  kept:    project installs (they are self-contained)"
    say "  PATH:    remove the $_bin line from your shell profile (if added)"
    say "  reinstall: run bootstrap.sh --global"
    next "-"
}

if [ "$global_mode" = 1 ]; then
    case "$cmd" in
        install|uninstall) : ;;
        *) die "--global is only valid with: install, --uninstall" ;;
    esac
    [ "$dry_run" = 0 ] || die "--global does not support --dry-run"
    { [ "$do_commit" = 0 ] && [ "$do_push" = 0 ]; } || die "--global does not support --commit/--push"
    if [ "$cmd" = uninstall ]; then
        do_global_uninstall
        exit 0
    fi
    [ -d "$KIT_SRC" ] || die "kit directory not found next to the script ($KIT_SRC) - a piped install.sh cannot build the cache; use bootstrap.sh"
    do_global_install
    exit 0
fi

case "$cmd" in
    install|update) do_install ;;
    status)         do_status ;;
    uninstall)      do_uninstall ;;
esac
