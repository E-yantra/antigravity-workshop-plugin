# e-Yantra Workshop plugin for Antigravity

Three skills that set up an Antigravity station on Linux for the e-Yantra Physical AI workshop.

| Skill | What it does |
|---|---|
| `antigravity-qwen4-model` | Adds the e-Yantra **Qwen4 35B A3B** model to the Antigravity desktop app, with limits that keep long agent sessions inside the model's context window. |
| `robotics-plugin-update` | Installs or updates Google DeepMind's [Robotics plugin](https://github.com/google-deepmind/robotics-antigravity-plugin) and the [MuJoCo skills](https://github.com/google-deepmind/mujoco/tree/main/doc/skills). |
| `so101-eyantra-workspace` | Puts the e-Yantra **SO-101** model (printed wrist camera mount) into a workspace, so simulations use it instead of the default SO-101. |

## Install

```bash
agy plugin install https://github.com/E-yantra/antigravity-workshop-plugin
```

Then start a new conversation in Antigravity and ask, for example:

- "Set up the e-Yantra Qwen model in Antigravity"
- "Install or update the robotics plugin"
- "Add the e-Yantra SO-101 model to this workspace"

To update the plugin later, run the same install command again.

## Before you set up the Qwen model

- **Use a workshop Google account in Antigravity.** The Qwen skill installs
  [antigravity-add-model](https://github.com/vahapogut/antigravity-add-model), an unofficial addon
  that patches Antigravity. Google may suspend Antigravity access for accounts that use it.
- You need the station's **API key** from the workshop sheet, and the e-Yantra network or VPN.
- It supports the Antigravity **desktop app** on Linux. It does not support the VS Code-based
  Antigravity IDE.
- The app must be closed while it is patched. The skill asks you to quit Antigravity, asks for
  your password, and then reopens Antigravity by itself.

## If the agent repeats the same command

Press **Cancel** when the same command runs twice in a row, start a new conversation for each
task, and keep tasks small.

## What each skill changes

| Skill | Files |
|---|---|
| Qwen model | `~/.local/share/antigravity-add-model` (the addon), `~/.gemini/antigravity/custom_models.json` (the model; the key is encrypted on first start), the Antigravity install folder (patched, with a backup). Undo with the skill's `restore` step. |
| Robotics plugin | `~/.gemini/config/plugins/robotics`, `~/.gemini/config/skills/mujoco-*` |
| SO-101 model | In the workspace: `robots/so101_eyantra/`, `so101_eyantra.py`, `.agents/rules/so101-eyantra-model.md`. Optionally a `.pth` file in the simulation Python venv. |

## Licence

Apache License 2.0. The SO-101 model comes from
[MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie) and
[TheRobotStudio](https://github.com/TheRobotStudio/SO-ARM100), both Apache 2.0.
