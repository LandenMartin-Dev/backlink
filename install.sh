#!/usr/bin/env bash
#
# install.sh — install backlink into ~/.local/bin and verify the CLI.
#
# Usage:
#   ./install.sh            # install into $PREFIX/bin (default: ~/.local)
#   PREFIX=/usr/local ./install.sh
#   ./install.sh --check    # only verify, do not install
#
set -euo pipefail

PREFIX="${PREFIX:-$HOME/.local}"
BIN_DIR="$PREFIX/bin"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ok()   { printf '  [x] %s\n' "$*"; }
fail() { printf '  [!] %s\n' "$*" >&2; exit 1; }

CHECK_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --check) CHECK_ONLY=1 ;;
    -h|--help)
      sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) fail "unknown argument: $arg" ;;
  esac
done

[[ -f "$SRC_DIR/app.py" ]]      || fail "app.py not found"
[[ -f "$SRC_DIR/src/record.py" ]] || fail "src/record.py not found"
[[ -f "$SRC_DIR/src/reconstruct.py" ]] || fail "src/reconstruct.py not found"
[[ -f "$SRC_DIR/src/outher.py" ]] || fail "src/outher.py not found"
[[ -f "$SRC_DIR/utils/osys.py" ]] || fail "utils/osys.py not found"

PYTHON="${PYTHON:-$(command -v python3 || true)}"
[[ -n "$PYTHON" ]] || fail "python3 not found on PATH"
ok "python: $PYTHON"

"$PYTHON" - <<'PY'
import importlib.util as u, sys
missing = [m for m in ("yaml",) if u.find_spec(m) is None]
if missing:
    sys.exit(f"missing: {', '.join(missing)} — install with: pip install -r requirements.txt")
PY
ok "imports satisfy requirements.txt"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat >"$TMP/test.json" <<'JSON'
{"app": {"name": "backlink", "version": "1.0.0"}}
JSON

cat >"$TMP/test.blk" <<'BLK'
@test.json
WRITE *1700000000* <app.name, "backlink">
WRITE *1700000100* <app.version, "1.0.0">
BLK

"$PYTHON" "$SRC_DIR/app.py" --help >/dev/null || fail "--help failed"
"$PYTHON" "$SRC_DIR/app.py" -w "$TMP/test.json" -t 1700000000 \
  | grep -q '"name"' || fail "reconstruct exact failed"
"$PYTHON" "$SRC_DIR/app.py" -w "$TMP/test.json" -t 1700000050 \
  | grep -q 'Closest unix time is 1700000000' || fail "reconstruct closest failed"
"$PYTHON" "$SRC_DIR/app.py" -w "$TMP/test.json" -o "$TMP/out.json" >/dev/null \
  || fail "reconstruct --output failed"
[[ -s "$TMP/out.json" ]] || fail "--output file is empty"
ok "CLI smoke tests passed"

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  ok "check-only mode complete"
  exit 0
fi

mkdir -p "$BIN_DIR"

INSTALL_ROOT="$PREFIX/share/backlink"
rm -rf "$INSTALL_ROOT"
mkdir -p "$INSTALL_ROOT"
cp -R "$SRC_DIR/app.py" "$SRC_DIR/src" "$SRC_DIR/utils" "$INSTALL_ROOT/"
cp -R "$SRC_DIR/requirements.txt" "$INSTALL_ROOT/" 2>/dev/null || true

LAUNCHER="$BIN_DIR/backlink"
cat >"$LAUNCHER" <<EOF
#!/usr/bin/env bash
exec "\${PYTHON:-$PYTHON}" "$INSTALL_ROOT/app.py" "\$@"
EOF
chmod +x "$LAUNCHER"
ok "installed: $LAUNCHER"

ok "Done! try: backlink --help"