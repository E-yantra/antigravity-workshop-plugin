#!/usr/bin/env python3
"""Add or update the Qwen4 entry in the addon's custom_models.json.

The key is read from standard input and written in plain text with file mode 600. The addon
encrypts plain-text keys the first time Antigravity starts with it (per model; other entries are
left as they are). Other models in the file are kept. The previous file is backed up next to it.

  printf %s "$KEY" | write_model_config.py --file F --api-url URL --model-id ID --key-stdin
  write_model_config.py --file F --model-id ID --show
"""

import argparse
import json
import os
import shutil
import sys
import time

ENTRY_NAME = "models/qwen4-35b-a3b-eyantra"

# Why each value: see ../references/settings.md.
SETTINGS = {
    "displayName": "Qwen4 35B A3B (e-Yantra)",
    "description": "Qwen4-35B-A3B on the e-Yantra GenAI server, through Open WebUI",
    "provider": "custom",
    "apiFormat": "openai",
    "enabled": True,
    # The server's whole window (vLLM --max-model-len). The addon drops the oldest turns
    # before a request would pass it, so a long session can no longer hit the server's limit.
    "contextWindow": 262144,
    # Thinking counts toward this. 16k can cut a hard step off mid-thought.
    "maxOutputTokens": 32768,
    # The model card warns that low effort causes more retries in agent tasks.
    "reasoningEffort": "high",
    # Summaries are a plain rewrite; they do not need deep thinking.
    "compactionReasoningEffort": "low",
    # About 157k new tokens before the IDE summarises: room for tools, system text and a 32k reply.
    "compactionThresholdPercent": 60,
    "supportsThinking": True,
    # A 160k-token prompt can take a while before the first token arrives.
    "timeout": 900000,
    "idleTimeout": 180000,
    # Retrying a failed long request only adds load on a shared server.
    "maxRetries": 1,
}


def load(path):
    if not os.path.exists(path):
        return {"models": []}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        data = {"models": data}
    data.setdefault("models", [])
    return data


def show(path, model_id):
    data = load(path)
    for m in data["models"]:
        if m.get("name") == ENTRY_NAME:
            masked = "set (encrypted)" if m.get("encrypted") else ("set (plain text, encrypted on next start)" if m.get("apiKey") else "missing")
            print(f"Model entry: {m.get('displayName')} -> {m.get('apiUrl')} [{m.get('externalModelName')}]")
            print(f"  key {masked}; context {m.get('contextWindow')}, max output {m.get('maxOutputTokens')}, "
                  f"effort {m.get('reasoningEffort')}, compaction {m.get('compactionThresholdPercent')}% at {m.get('compactionReasoningEffort')}")
            return 0
    print(f"Model entry: none in {path}")
    return 1


def write(path, api_url, model_id, key):
    data = load(path)
    entry = {"name": ENTRY_NAME, **SETTINGS, "apiUrl": api_url, "externalModelName": model_id,
             "apiKey": key, "encrypted": False}
    models = [m for m in data["models"] if m.get("name") != ENTRY_NAME]
    models.append(entry)
    data["models"] = models
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        backup = f"{path}.bak-{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(path, backup)
        os.chmod(backup, 0o600)
        print(f"Backed up the old file to {backup}")
    tmp = f"{path}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)
    print(f"Wrote '{SETTINGS['displayName']}' to {path} ({len(models)} model(s) in the file)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--file", required=True)
    p.add_argument("--api-url")
    p.add_argument("--model-id", required=True)
    p.add_argument("--key-stdin", action="store_true")
    p.add_argument("--show", action="store_true")
    a = p.parse_args()
    if a.show:
        return show(a.file, a.model_id)
    if not (a.api_url and a.key_stdin):
        p.error("--api-url and --key-stdin are required to write")
    key = sys.stdin.read().strip()
    if not key:
        p.error("empty key on standard input")
    write(a.file, a.api_url, a.model_id, key)
    return 0


if __name__ == "__main__":
    sys.exit(main())
