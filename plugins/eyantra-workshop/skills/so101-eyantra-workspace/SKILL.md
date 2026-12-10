---
name: so101-eyantra-workspace
description: >-
  Adds the latest e-Yantra SO-101 arm model (Menagerie SO-101 with the printed TheRobotStudio wrist
  camera mount and webcam, from the e-Yantra Physical AI sim lab) to the current Antigravity
  workspace, and makes the Robotics plugin, mujoco_playground and every SO-101 simulation, plan or
  command in that workspace use it instead of the default Menagerie / Hugging Face SO-101. Use this
  skill whenever the user wants to set up an SO-101 or robotics workspace for the e-Yantra lab or
  workshop, use "our" / the lab's / the sim lab's / the modified SO-101, the printed or TRS camera
  mount, a different wrist camera position, or update the SO-101 model in a workspace.
---

# e-Yantra SO-101 model in this workspace

The lab's SO-101 has a printed wrist camera mount, so its wrist camera sits in a different place
from the default model the Robotics plugin loads (Menagerie `robotstudio_so101`). This skill
copies the lab's model into the workspace and redirects the plugin to it.

## Steps

1. **Workspace.** Use the folder Antigravity has open as the workspace (ask the user if unsure).

2. **Find the Python that runs the simulations.** The Robotics plugin's `mujoco-playground` skill
   uses a clone of mujoco_playground with its own venv. Look for `mujoco_playground/.venv` in the
   workspace or its parent, or ask the user. If there is none yet, continue without `--venv`;
   the user can rerun this skill after the playground is installed.

3. **Run the setup** from this skill's folder:

   ```bash
   python3 scripts/setup_workspace.py WORKSPACE --venv PATH/TO/mujoco_playground/.venv
   ```

   It downloads the newest model from the published sim lab
   (`https://e-yantra.github.io/physical-ai-sim-lab/robots/so101/`), and refuses a model without
   the printed mount. It writes:
   - `robots/so101_eyantra/`: the model, with `SOURCE.txt` recording the source, date and checksum
   - `so101_eyantra.py`: load helpers and the redirect for mujoco_playground
   - `.agents/rules/so101-eyantra-model.md`: an always-on rule telling the agent to use this model
   - with `--venv`: a small `.pth` file in that venv, so every script there uses the model
     automatically, even without `import so101_eyantra`

   Offline, or to use a local sim-lab checkout instead:
   `--source /path/to/physical-ai-sim-lab/playground/robots/so101`.

4. **Check the result.** The run ends with the model check. It must print `OK`, after lines
   saying the printed mount and `robot/wrist_cam` are found and that the mujoco_playground SO-101
   URI goes to the e-Yantra model. If it prints `PROBLEM`, report the lines above it. Without a
   venv that has mujoco, the check is skipped; run `python so101_eyantra.py --check` later with
   the right Python.

5. **Tell the user** the model is in place. From now on, SO-101 work in this workspace uses it:
   the rule tells the agent, and scripts get it through `import so101_eyantra` or the venv hook.
   A new conversation picks up the rule.

## Good to know

- Only the simulation model changes. The real arm, its calibration and LeRobot are not touched.
- The wrist camera's field of view is still Menagerie's 61 degrees until the webcam is measured;
  that comes with a later model update. Run this skill again to update.
- To turn the redirect off for one run: `SO101_EYANTRA_DISABLE=1 python ...`. To remove it,
  delete the `.pth` file the setup printed, `so101_eyantra.py`, the rule and `robots/so101_eyantra/`.
- If a plugin skill tells the agent to fetch another SO-101 model (a Hugging Face / LeRobot URDF,
  TheRobotStudio's original files), the rule overrides it in this workspace.
