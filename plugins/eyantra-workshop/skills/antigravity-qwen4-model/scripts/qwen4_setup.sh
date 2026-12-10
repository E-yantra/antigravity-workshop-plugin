#!/usr/bin/env bash
# Connect the Antigravity desktop app (Linux) to Qwen4-35B-A3B on the e-Yantra GenAI server,
# through the unofficial antigravity-add-model addon.
#
#   qwen4_setup.sh prepare            build the addon, check the app, test the key, write the model
#   qwen4_setup.sh apply --detach     patch the app as soon as Antigravity is closed, then reopen it
#   qwen4_setup.sh status             show what is installed and configured
#   qwen4_setup.sh restore --detach   undo the patch as soon as Antigravity is closed, then reopen it
#
# The API key is read from the QWEN_API_KEY environment variable or from standard input
# (--key-stdin). It is never passed as an argument, so it does not show up in `ps`.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ADDON_REPO="${ADDON_REPO:-https://github.com/vahapogut/antigravity-add-model.git}"
# Commit tested on 2026-12-10 against the Antigravity 2.39.0 desktop app (read-only check passed).
# Set ADDON_REF=main to take the newest addon instead.
ADDON_REF="${ADDON_REF:-c59435e}"
ADDON_DIR="${ADDON_DIR:-$HOME/.local/share/antigravity-add-model}"
NODE_DIR="${NODE_DIR:-$HOME/.local/share/antigravity-add-model-node}"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/eyantra-qwen4"
LOG="$STATE_DIR/apply.log"
MODELS_FILE="${MODELS_FILE:-$HOME/.gemini/antigravity/custom_models.json}"
API_URL="${QWEN_API_URL:-http://10.129.6.150:8080/api/v1/chat/completions}"
MODEL_ID="${QWEN_MODEL_ID:-qwen4-35b-a3b}"
NODE_MIN="22.13.0"

say() { printf '%s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

# --- Antigravity desktop app -------------------------------------------------------------------
find_resources() {
  if [[ -n "${AGY_RESOURCES:-}" ]]; then printf '%s\n' "$AGY_RESOURCES"; return; fi
  local candidates=() bin
  bin="$(command -v antigravity 2>/dev/null || true)"
  [[ -n "$bin" ]] && candidates+=("$(dirname "$(readlink -f "$bin")")/resources")
  candidates+=(/opt/antigravity/resources /usr/share/antigravity/resources /usr/lib/antigravity/resources
    "$HOME/.local/share/antigravity/resources" "$HOME/Applications/antigravity/resources")
  local c
  for c in "${candidates[@]}"; do
    # The desktop app ships app.asar. The VS Code-based IDE has app/out instead and is not handled here.
    if [[ -f "$c/app.asar" && ! -d "$c/app/out" ]]; then readlink -f "$c"; return; fi
  done
  return 1
}

app_binary() { printf '%s/antigravity\n' "$(dirname "$1")"; }

app_running() { pgrep -f "^$(app_binary "$1")( |$)" >/dev/null 2>&1; }

# --- Node.js -----------------------------------------------------------------------------------
version_ge() { [[ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" == "$2" ]]; }

ensure_node() {
  if [[ -x "$NODE_DIR/bin/node" ]]; then export PATH="$NODE_DIR/bin:$PATH"; fi
  local have=""
  command -v node >/dev/null 2>&1 && have="$(node --version | sed 's/^v//')"
  if [[ -n "$have" ]] && version_ge "$have" "$NODE_MIN"; then return; fi
  say "Node.js ${have:-missing}; the addon needs $NODE_MIN or newer. Installing Node 22 LTS for this user only."
  local arch
  case "$(uname -m)" in
    x86_64) arch=x64 ;;
    aarch64 | arm64) arch=arm64 ;;
    *) die "No Node.js build for $(uname -m). Install Node $NODE_MIN+ yourself and rerun." ;;
  esac
  local base="https://nodejs.org/dist/latest-v22.x" tmp line file
  tmp="$(mktemp -d)"
  curl -fsSL "$base/SHASUMS256.txt" -o "$tmp/SHASUMS256.txt"
  line="$(grep -E "node-v22\.[0-9.]+-linux-$arch\.tar\.xz$" "$tmp/SHASUMS256.txt" | head -1)"
  [[ -n "$line" ]] || die "Could not find a Node 22 linux-$arch build at $base."
  file="${line##* }"
  curl -fsSL "$base/$file" -o "$tmp/$file"
  (cd "$tmp" && printf '%s\n' "$line" | sha256sum -c --quiet -) || die "Node.js download failed its checksum."
  rm -rf "$NODE_DIR" && mkdir -p "$NODE_DIR"
  tar -xJf "$tmp/$file" -C "$NODE_DIR" --strip-components=1
  rm -rf "$tmp"
  export PATH="$NODE_DIR/bin:$PATH"
  say "Node.js $(node --version) installed in $NODE_DIR"
}

# --- Addon -------------------------------------------------------------------------------------
ensure_addon() {
  if [[ ! -d "$ADDON_DIR/.git" ]]; then
    git clone --quiet "$ADDON_REPO" "$ADDON_DIR"
  else
    git -C "$ADDON_DIR" fetch --quiet origin
  fi
  git -C "$ADDON_DIR" -c advice.detachedHead=false checkout --quiet --force "$ADDON_REF" 2>/dev/null ||
    git -C "$ADDON_DIR" -c advice.detachedHead=false checkout --quiet --force "origin/$ADDON_REF"
  say "Addon at $(git -C "$ADDON_DIR" log -1 --format='%h (%cs) %s')"
  (cd "$ADDON_DIR" && export npm_config_update_notifier=false &&
    npm ci --ignore-scripts --no-audit --no-fund --loglevel=error && npm run --silent build)
}

deploy() { (cd "$ADDON_DIR" && node scripts/deploy.mjs "$@"); }

# --- API key and endpoint ----------------------------------------------------------------------
read_key() {
  if [[ "${KEY_STDIN:-0}" == 1 ]]; then IFS= read -r QWEN_API_KEY || true; fi
  QWEN_API_KEY="$(printf '%s' "${QWEN_API_KEY:-}" | tr -d '[:space:]')"
  [[ -n "$QWEN_API_KEY" ]] || die "No API key. Set QWEN_API_KEY or pipe it in with --key-stdin."
}

test_endpoint() {
  local models_url="${API_URL%/chat/completions}/models" code body
  say "Testing $models_url ..."
  code="$(curl -s -o "$STATE_DIR/models.json" -w '%{http_code}' --max-time 15 \
    -H "Authorization: Bearer $QWEN_API_KEY" "$models_url" || true)"
  case "$code" in
    200) ;;
    000) die "Cannot reach ${models_url%%/api/*}. Join the e-Yantra network (or VPN) and retry, or pass --skip-endpoint-test." ;;
    401 | 403) die "The server refused the key (HTTP $code). Check the key on the workshop sheet." ;;
    *) die "Unexpected HTTP $code from $models_url." ;;
  esac
  grep -q "\"$MODEL_ID\"" "$STATE_DIR/models.json" || die "The key works, but model '$MODEL_ID' is not in its model list."
  say "Testing a 1-line chat completion with $MODEL_ID ..."
  body="$(printf '{"model":"%s","messages":[{"role":"user","content":"Reply with OK"}],"max_tokens":16,"reasoning_effort":"none","stream":false}' "$MODEL_ID")"
  code="$(curl -s -o "$STATE_DIR/chat.json" -w '%{http_code}' --max-time 120 -X POST \
    -H "Authorization: Bearer $QWEN_API_KEY" -H 'Content-Type: application/json' -d "$body" "$API_URL" || true)"
  [[ "$code" == 200 ]] || die "Chat completion returned HTTP $code: $(head -c 300 "$STATE_DIR/chat.json")"
  say "Endpoint OK."
  rm -f "$STATE_DIR/models.json" "$STATE_DIR/chat.json"
}

# --- Elevated deploy, run once the app is closed ------------------------------------------------
run_deploy_elevated() {
  local resources="$1"; shift
  local node_bin
  node_bin="$(command -v node)"
  # The installer backs up the app with fs.cpSync, which creates folders as 777 minus the umask,
  # and then compares folder modes with the original. Ubuntu's user umask 0002 gives 775 against
  # the app's 755 and the installer stops with APP_CHANGED. pkexec keeps the caller's umask.
  umask 022
  if [[ -w "$resources" && -w "$resources/app.asar" ]]; then
    deploy --resources "$resources" "$@"
  elif command -v pkexec >/dev/null 2>&1 && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    # Graphical password prompt. Backups go to root's state directory, so restore also runs as root.
    pkexec "$node_bin" "$ADDON_DIR/scripts/deploy.mjs" --resources "$resources" "$@"
  else
    sudo "$node_bin" "$ADDON_DIR/scripts/deploy.mjs" --resources "$resources" "$@"
  fi
}

wait_then_deploy() {
  local mode="$1" resources="$2" waited=0
  shift 2
  mkdir -p "$STATE_DIR"
  {
    say "$(date -Is) waiting for Antigravity to close ($mode)"
    while app_running "$resources"; do
      sleep 2
      waited=$((waited + 2))
      if ((waited > 1800)); then say "Gave up after 30 minutes; Antigravity is still open."; exit 1; fi
    done
    sleep 3 # let the language server exit too
    local status=0
    if [[ "$mode" == restore ]]; then
      run_deploy_elevated "$resources" --restore || status=$?
    else
      run_deploy_elevated "$resources" || status=$?
    fi
    if ((status == 0)); then msg="Antigravity $mode finished. Reopening."; else msg="Antigravity $mode FAILED (exit $status). See $LOG"; fi
    say "$(date -Is) $msg"
    command -v notify-send >/dev/null 2>&1 && notify-send "Qwen4 for Antigravity" "$msg" || true
    setsid nohup "$(app_binary "$resources")" >/dev/null 2>&1 < /dev/null &
    exit "$status"
  } >>"$LOG" 2>&1
}

# --- Commands ----------------------------------------------------------------------------------
cmd_prepare() {
  local skip_test=0
  for a in "$@"; do
    case "$a" in
      --key-stdin) KEY_STDIN=1 ;;
      --skip-endpoint-test) skip_test=1 ;;
      *) die "Unknown option $a" ;;
    esac
  done
  mkdir -p "$STATE_DIR"
  read_key
  local resources
  resources="$(find_resources)" || die "No Antigravity desktop app found. Set AGY_RESOURCES=/path/to/resources."
  say "Antigravity desktop app: $resources"
  ((skip_test)) || test_endpoint
  ensure_node
  ensure_addon
  deploy --check --resources "$resources"
  printf '%s' "$QWEN_API_KEY" | python3 "$SCRIPT_DIR/write_model_config.py" \
    --file "$MODELS_FILE" --api-url "$API_URL" --model-id "$MODEL_ID" --key-stdin
  say "Prepared. Next: $0 apply --detach, then quit Antigravity."
}

cmd_apply_or_restore() {
  local mode="$1"; shift
  local detach=0
  for a in "$@"; do
    case "$a" in
      --detach) detach=1 ;;
      *) die "Unknown option $a" ;;
    esac
  done
  local resources
  resources="$(find_resources)" || die "No Antigravity desktop app found. Set AGY_RESOURCES=/path/to/resources."
  ensure_node
  [[ -d "$ADDON_DIR/dist" ]] || die "Run '$0 prepare' first."
  mkdir -p "$STATE_DIR"
  if ((detach)); then
    # A new session, so it survives Antigravity quitting (this command may run inside Antigravity).
    setsid nohup "$0" "_wait-$mode" "$resources" >/dev/null 2>&1 < /dev/null &
    say "Waiting in the background (PID $!). Quit Antigravity now (Ctrl+Q, or close every window)."
    say "A password prompt will appear, then Antigravity reopens by itself. Log: $LOG"
  else
    app_running "$resources" && die "Antigravity is open. Quit it first, or use --detach."
    if [[ "$mode" == restore ]]; then run_deploy_elevated "$resources" --restore; else run_deploy_elevated "$resources"; fi
  fi
}

cmd_status() {
  local resources
  resources="$(find_resources)" || { say "Antigravity desktop app: not found"; resources=""; }
  [[ -n "$resources" ]] && say "Antigravity desktop app: $resources ($(app_running "$resources" && echo running || echo closed))"
  if [[ -d "$ADDON_DIR/.git" ]]; then say "Addon: $(git -C "$ADDON_DIR" log -1 --format='%h (%cs)')"; else say "Addon: not downloaded"; fi
  if [[ -n "$resources" ]] && grep -aq "modelPatch" "$resources/app.asar" 2>/dev/null; then
    say "Patch: installed in app.asar"
  else
    say "Patch: not installed"
  fi
  python3 "$SCRIPT_DIR/write_model_config.py" --file "$MODELS_FILE" --show --model-id "$MODEL_ID" || true
  [[ -f "$LOG" ]] && { say "Last log lines ($LOG):"; tail -n 5 "$LOG"; }
  return 0
}

main() {
  local cmd="${1:-}"
  shift || true
  case "$cmd" in
    prepare) cmd_prepare "$@" ;;
    apply) cmd_apply_or_restore apply "$@" ;;
    restore) cmd_apply_or_restore restore "$@" ;;
    status) cmd_status ;;
    _wait-apply) ensure_node; wait_then_deploy apply "$1" ;;
    _wait-restore) ensure_node; wait_then_deploy restore "$1" ;;
    *) sed -n '2,11p' "$0"; exit 2 ;;
  esac
}
main "$@"
