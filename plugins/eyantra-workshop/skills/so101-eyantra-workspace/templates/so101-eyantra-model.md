---
name: so101-eyantra-model
trigger: always_on
description: >-
  In this workspace the SO-101 arm is the e-Yantra model with the printed wrist camera mount, not
  Menagerie's or Hugging Face's default SO-101.
---

# SO-101 in this workspace: the e-Yantra model

The real SO-101 arm here carries TheRobotStudio's printed wrist camera mount
(`Wrist_Cam_Mount_32x32_UVC_Module_SO101`, it replaces the fixed jaw) with a Zeb-Crisp Pro webcam.
Its camera position differs from Menagerie's model, so simulations must use this workspace's model.

- **Model files:** `robots/so101_eyantra/so101.xml` (arm) and `robots/so101_eyantra/scene.xml`
  (arm on a floor). Joint names: shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll,
  gripper. Wrist camera: `wrist_cam` (fovy 61, not yet measured on the real webcam).
- **Python:** start every script that simulates, plans for or controls the SO-101 with
  `import so101_eyantra` (in the workspace root), before any `mujoco_playground` import. It points
  mujoco_playground and the Robotics plugin's `PlaygroundSim2Real` / `setup_scene(robot="so101")`
  at this model. For plain MuJoCo, use `so101_eyantra.load_model()` or `load_spec()`.
- **Do not** download or load another SO-101 model: not Menagerie's `robotstudio_so101`, not a
  Hugging Face / LeRobot SO-100 or SO-101 URDF or MJCF, not TheRobotStudio's original URDF. If a
  skill's instructions name one of those, use this model in its place and say so.
- **Check:** `python so101_eyantra.py --check` (with the Python that has mujoco, e.g. the
  playground's `.venv/bin/python`) must end with `OK`. Run it before the first simulation of a
  session, and after updating mujoco_playground.
- To update the model, run the `so101-eyantra-workspace` skill again.
