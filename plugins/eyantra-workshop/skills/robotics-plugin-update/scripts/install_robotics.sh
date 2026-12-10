#!/usr/bin/env bash
# Install or update Google DeepMind's Robotics plugin for Antigravity, plus the MuJoCo API skills
# that the GitHub version of the plugin does not bundle.
#
#   install_robotics.sh            install/update both
#   install_robotics.sh --check    only show installed and latest versions
#   install_robotics.sh --no-mujoco-skills
set -euo pipefail

PLUGIN_URL="${PLUGIN_URL:-https://github.com/google-deepmind/robotics-antigravity-plugin}"
PLUGIN_JSON_URL="${PLUGIN_JSON_URL:-https://raw.githubusercontent.com/google-deepmind/robotics-antigravity-plugin/main/plugins/robotics/plugin.json}"
MUJOCO_REPO="${MUJOCO_REPO:-https://github.com/google-deepmind/mujoco.git}"
SKILLS_DIR="${SKILLS_DIR:-$HOME/.gemini/config/skills}"
MARKER=".installed-by-robotics-plugin-update"

say() { printf '%s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

installed_version() {
  agy plugin list --json 2>/dev/null | python3 -c '
import json, sys
try:
    plugins = json.load(sys.stdin)
except Exception:
    plugins = []
for p in plugins:
    if p.get("name") == "robotics":
        print(p.get("version", "?"), "enabled" if p.get("enabled") else "DISABLED", len(p.get("skills", [])), "skills")
        break
else:
    print("not installed")'
}

latest_version() {
  curl -fsSL --max-time 20 "$PLUGIN_JSON_URL" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])' 2>/dev/null || echo "unknown (GitHub not reachable)"
}

install_mujoco_skills() {
  local tmp n=0 kept=0 d name
  tmp="$(mktemp -d)"
  git clone --quiet --depth 1 --filter=blob:none --sparse "$MUJOCO_REPO" "$tmp/mujoco"
  git -C "$tmp/mujoco" sparse-checkout set doc/skills
  mkdir -p "$SKILLS_DIR"
  for d in "$tmp"/mujoco/doc/skills/*/; do
    [[ -f "$d/SKILL.md" ]] || continue
    name="$(sed -n 's/^name:[[:space:]]*//p' "$d/SKILL.md" | head -1 | tr -d '"'\''[:space:]')"
    [[ -n "$name" ]] || continue
    if [[ -e "$SKILLS_DIR/$name" && ! -f "$SKILLS_DIR/$name/$MARKER" ]]; then
      say "  kept   $name (a skill with this name was not installed by this script)"
      kept=$((kept + 1))
      continue
    fi
    rm -rf "${SKILLS_DIR:?}/$name"
    cp -r "$d" "$SKILLS_DIR/$name"
    git -C "$tmp/mujoco" log -1 --format='mujoco %h %cs' >"$SKILLS_DIR/$name/$MARKER"
    say "  [ok]   $name"
    n=$((n + 1))
  done
  rm -rf "$tmp"
  if ((kept)); then say "MuJoCo skills: $n installed in $SKILLS_DIR, $kept kept"; else say "MuJoCo skills: $n installed in $SKILLS_DIR"; fi
}

main() {
  local check=0 mujoco=1
  for a in "$@"; do
    case "$a" in
      --check) check=1 ;;
      --no-mujoco-skills) mujoco=0 ;;
      *) die "Unknown option $a" ;;
    esac
  done
  command -v agy >/dev/null 2>&1 || die "The Antigravity CLI 'agy' is not on PATH. Install Antigravity first."
  local before latest
  before="$(installed_version)"
  latest="$(latest_version)"
  say "Robotics plugin installed: $before"
  say "Robotics plugin latest:    $latest"
  ((check)) && exit 0

  agy plugin install "$PLUGIN_URL"
  agy plugin enable robotics >/dev/null 2>&1 || true
  ((mujoco)) && install_mujoco_skills
  say "Robotics plugin now:       $(installed_version)"
  say "Start a new conversation (or restart Antigravity) to load the new skills."
}
main "$@"
