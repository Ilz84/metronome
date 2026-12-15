#!/bin/sh
# bootstrap.sh - one network entry point for the metronome kit.
#
# In a project (install the artifact):
#   curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh
# Once per machine (install the global tool):
#   curl -fsSL https://raw.githubusercontent.com/Ilz84/metronome/latest/bootstrap.sh | sh -s -- --global
#
# `latest` is a moving alias tag pointing to the current release commit; the
# release's bootstrap.sh pins DEFAULT_REF to that same release (matches VERSION)
# and clones it. `--ref` (or METRONOME_REF) is an explicit opt-in to another
# ref. `--from <kit-dir>` (or METRONOME_KIT_SRC) skips the network for
# tests/offline use.
set -eu

DEFAULT_REF=v0.2.4
URL=${METRONOME_URL:-https://github.com/Ilz84/metronome.git}
REF=${METRONOME_REF:-$DEFAULT_REF}
SRC=${METRONOME_KIT_SRC:-}
global_mode=0
pass=

say() { printf '%s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; printf 'next: %s\n' "see bootstrap.sh --help" >&2; exit 1; }

usage() {
    cat <<'EOF'
usage: bootstrap.sh [--global] [--ref <tag|main>] [--from <kit-dir>]
                    [profile=lite|standard|full] [lang=<xx>]
                    [--id=<id>] [--email=<e>] [--commit|--push] [--no-init]
                    [--dry-run]

  (default)   install .metronome/ into the current git repository
  --global    install the user-level `metronome` tool (once per machine)
  --ref       git ref to clone (default: the release tag pinned in this script, matching VERSION)
  --from      use a local kit checkout instead of cloning (offline/tests)
EOF
    exit 0
}

while [ $# -gt 0 ]; do
    case "$1" in
        -h|--help) usage ;;
        --global)  global_mode=1 ;;
        --ref)     [ $# -ge 2 ] || die "--ref requires a value"; REF=$2; shift ;;
        --ref=*)   REF=${1#--ref=} ;;
        --from)    [ $# -ge 2 ] || die "--from requires a path"; SRC=$2; shift ;;
        --from=*)  SRC=${1#--from=} ;;
        *)
            pass="$pass
$1" ;;
    esac
    shift
done

case "$REF" in
    main|v[0-9]*) ;;
    *) [ -n "$SRC" ] || die "invalid --ref: $REF (use a release tag or main)" ;;
esac

tmp=
cleanup() { [ -z "${tmp:-}" ] || rm -rf "$tmp"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

if [ -n "$SRC" ]; then
    src=$SRC
else
    tmp=$(mktemp -d)
    [ -n "$tmp" ] || die "cannot create a temporary directory"
    git clone --quiet --depth 1 --branch "$REF" "$URL" "$tmp/metronome" \
        || die "git clone failed for ref: $REF"
    src="$tmp/metronome"
    case "$REF" in
        v[0-9]*)
            got=$(cat "$src/VERSION" 2>/dev/null || true)
            want=${REF#v}
            [ "$got" = "$want" ] || die "VERSION mismatch for $REF (got ${got:-none})"
            ;;
    esac
fi

[ -f "$src/install.sh" ] || die "not a metronome kit: $src"

OLDIFS=$IFS
IFS='
'
set -- $pass
IFS=$OLDIFS

if [ "$global_mode" = 1 ]; then
    sh "$src/install.sh" --global "$@"
else
    target=$(git rev-parse --show-toplevel 2>/dev/null || true)
    [ -n "$target" ] || die "not inside a git repository - run this from your project, or use --global"
    sh "$src/install.sh" install "$target" "$@"
fi
