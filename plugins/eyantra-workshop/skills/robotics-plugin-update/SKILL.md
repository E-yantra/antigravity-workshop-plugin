---
name: robotics-plugin-update
description: >-
  Installs or updates Google DeepMind's Robotics plugin for Antigravity
  (github.com/google-deepmind/robotics-antigravity-plugin) to its latest version on Linux, and adds
  the MuJoCo API skills that the GitHub version does not bundle. Use this skill whenever the user
  wants to install, update, upgrade, reinstall or check the robotics plugin, robotics skills, MuJoCo
  skills, SO-101 / YAM / Franka skills, or asks which version of the robotics plugin is installed,
  even if they don't say "plugin".
---

# Install or update the Robotics plugin

The plugin gives Antigravity skills for MuJoCo simulation, motion planning, perception, SO-101 and
YAM bring-up, and sim-to-real. It installs with Antigravity's own CLI, `agy`. Installing over an
older copy replaces it, so the same command installs and updates.

## Steps

1. Show the versions, without changing anything:

   ```bash
   bash scripts/install_robotics.sh --check
   ```

   If the installed version already equals the latest, tell the user and ask whether to reinstall.

2. Install or update:

   ```bash
   bash scripts/install_robotics.sh
   ```

   This runs `agy plugin install https://github.com/google-deepmind/robotics-antigravity-plugin`,
   enables the plugin, and copies the MuJoCo API skills (`mujoco-python`, `mujoco-studio`,
   `mujoco-spec-editing`, `mujoco-rendering` and others) from the official MuJoCo repository into
   `~/.gemini/config/skills/`. It does not overwrite a skill of the same name that someone else
   installed. Add `--no-mujoco-skills` to skip them.

3. Check the last line: `Robotics plugin now: <version> enabled <n> skills`. The version must
   match the "latest" from step 1.

4. Tell the user to **start a new conversation** (or restart Antigravity) so the new skills load.

## Notes for the user

- The skills that call Gemini perception models need `GEMINI_API_KEY` set in the environment.
- On the e-Yantra workshop machines the SO-101 arm has a different wrist camera mount from the
  plugin's default model. Use the `so101-eyantra-workspace` skill in each robotics workspace so the
  simulation uses the e-Yantra model.
- A real robot can hurt people. The plugin's `physical_robot_safety` rule applies; keep it enabled.

## If it fails

- `agy: not found`: Antigravity's CLI is missing from PATH. It is usually `~/.local/bin/agy`.
- No network to GitHub: the install cannot work offline. Report the error line to the user.
