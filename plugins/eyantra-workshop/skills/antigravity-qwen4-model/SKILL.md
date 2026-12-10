---
name: antigravity-qwen4-model
description: >-
  Connects the Antigravity desktop app on Linux to the e-Yantra Qwen4-35B-A3B model (erts GenAI
  server, Open WebUI API key) by installing the antigravity-add-model addon and adding a
  "Qwen4 35B A3B (e-Yantra)" custom model with safe limits: 262k context, 32k output, high reasoning
  effort and auto-compaction at 60%. Use this skill whenever the user wants to use Qwen, Qwen4, the
  e-Yantra / workshop / erts / local model in Antigravity, add a custom or OpenAI-compatible model,
  set up a workshop station, fix "context window exceeded" or endless command loops with the Qwen
  model, or undo or check that setup.
---

# Qwen4 (e-Yantra) in the Antigravity desktop app

This puts the e-Yantra Qwen4 model in Antigravity's model picker. It uses the unofficial
[antigravity-add-model](https://github.com/vahapogut/antigravity-add-model) addon, which patches
the app and sends its model traffic through a local proxy.

**Tell the user before you start:** the addon is not from Google. Google may suspend Antigravity
access for accounts that use it. Use a workshop Google account in Antigravity, not a personal or
staff account. Stop if the user does not agree.

## What you need

- Linux, the Antigravity **desktop app** (`/opt/antigravity` or similar). The VS Code-based
  "Antigravity IDE" is not handled by this skill.
- The station's **API key** from the workshop sheet (`sk-...`). Ask the user for it. Do not invent
  one, and do not save it anywhere except through the script.
- The e-Yantra network or VPN (the server is `10.129.6.150`).
- `git`, `curl`, `python3`. The script installs Node.js 22 for the user if Node is missing or old.

## Steps

The script is [scripts/qwen4_setup.sh](scripts/qwen4_setup.sh). Run it from this skill's folder.

1. **Prepare.** Pass the key on standard input, so it is not in the process list:

   ```bash
   printf '%s' 'THE_KEY' | bash scripts/qwen4_setup.sh prepare --key-stdin
   ```

   It tests the key against the server, downloads and builds the addon (pinned to a tested commit),
   checks that the installed app is a supported version (read-only), and writes the model to
   `~/.gemini/antigravity/custom_models.json`. Each step prints its result. If it stops, report the
   `ERROR:` line to the user; the common ones are a wrong key (401) and no VPN (cannot reach).

2. **Patch, then quit.** The app must be closed while it is patched, and you are running inside it.
   So start the background helper, then ask the user to quit:

   ```bash
   bash scripts/qwen4_setup.sh apply --detach
   ```

   Then tell the user, in these words or close: "Quit Antigravity now (Ctrl+Q or close every
   window). A password prompt will appear, because the app is installed for all users. Antigravity
   then reopens by itself with the Qwen model added." This conversation ends when they quit; that
   is expected.

3. **Check, after Antigravity reopens** (the user may ask in a new conversation):

   ```bash
   bash scripts/qwen4_setup.sh status
   ```

   Expect `Patch: installed in app.asar` and the model entry with `key set (encrypted)`. Then ask
   the user to open **Settings → Models & Usage**, confirm "Qwen4 35B A3B (e-Yantra)" is listed,
   pick it in the chat's model picker and send a short message.

## Undo or repair

- Undo the patch: `bash scripts/qwen4_setup.sh restore --detach`, then the user quits Antigravity.
- After an Antigravity update the patch is gone: run steps 1 and 2 again. If `prepare` reports
  `NOT_SUPPORTED`, the new app version is not supported by the pinned addon yet; try
  `ADDON_REF=main bash scripts/qwen4_setup.sh prepare --key-stdin` and tell the user it is untested.
- The background helper writes to `~/.local/state/eyantra-qwen4/apply.log`. Read it if the app did
  not reopen or the model is missing.

## Settings it applies

Context 262,144, max output 32,768, reasoning effort high, compaction at 60% with low effort,
1 retry, long timeouts. Read [references/settings.md](references/settings.md) only if the user
asks why, or wants to change one.

## If the agent loops on the same command

These settings stop the context from overflowing, but a model can still repeat itself. Tell the
user: press **Cancel** when the same command runs twice in a row, start a **new conversation** for
each task, and keep tasks small.
