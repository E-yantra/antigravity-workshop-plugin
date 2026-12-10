# Why these settings

Measured on the e-Yantra server on 2026-12-10. The server runs Qwen4-35B-A3B-FP8 on vLLM across 4
GPUs, with `--max-model-len 262144`, fp8 KV cache, room for 5,038,880 tokens of context in total.
Ten students at the full 262k use about half of that, so memory is not the limit; speed and loops are.

| Field | Value | Why |
|---|---|---|
| `contextWindow` | 262144 | The server's real limit. The addon removes the oldest turns before a request would pass it. Without it, one workshop session grew to 262,253 tokens, and the agent then resent the same failing request every 1-2 s. |
| `maxOutputTokens` | 32768 | Thinking counts toward this limit. 16k can stop a hard step halfway through its thinking, which leaves a broken tool call. The model card's 262k/131k values are for its 1M-context version. |
| `reasoningEffort` | `high` | The model's default. The card warns that low effort in agent tasks causes more failures and retries. vLLM accepts `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max` here; `off` is rejected. |
| `compactionThresholdPercent` | 60 | About 157k new tokens before the summary. That leaves room for system text, tools, a big tool result and the 32k reply. Lower it (50, 40) if compaction feels slow. Verified by the addon author on the Antigravity IDE; the desktop app may ignore it, and then `contextWindow` is still the safety net. |
| `compactionReasoningEffort` | `low` | A summary is a rewrite and does not need deep thinking. |
| `timeout` / `idleTimeout` | 900 s / 180 s | A 160k-token prompt can take a while before the first token. The server's own timeout is 900 s. |
| `maxRetries` | 1 | Retrying a failed long request only adds load on a shared server. |

Sampling (temperature 1.0, top_p 0.95, top_k 20) is left to the server, which already uses the
model card's thinking-mode values. Do not add `presence_penalty`: the card sets it to 0 for thinking
mode, and it would not stop a loop anyway, because it only acts inside one reply and every step of
an agent loop is a new request.

The key goes to Open WebUI (`/api/v1/chat/completions`). Open WebUI applies any parameters an admin
set on the model, but values Antigravity sends take priority.
