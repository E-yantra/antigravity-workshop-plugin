"""The e-Yantra SO-101 arm for this workspace: Menagerie's SO-101 with the printed wrist camera mount.

The arm in the e-Yantra lab carries TheRobotStudio's Wrist_Cam_Mount_32x32_UVC_Module_SO101 (it
replaces the fixed jaw) and a Zebronics Zeb-Crisp Pro webcam. The camera sits on the other side of
the jaw from Menagerie's mount and is tilted 25 degrees, so images from Menagerie's model do not
match the real camera. The model in robots/so101_eyantra/ comes from the e-Yantra Physical AI sim
lab (see robots/so101_eyantra/SOURCE.txt).

Use it directly:

    import so101_eyantra
    model = so101_eyantra.load_model()          # arm on the floor scene (scene.xml)
    spec = so101_eyantra.load_spec()            # the arm alone, as an MjSpec

Importing this module also redirects mujoco_playground (used by the Robotics plugin's
PlaygroundSim2Real and setup_scene) from Menagerie's SO-101 to this model, so its scenes, IK and
wrist camera use the printed mount. Import it before mujoco_playground builds a scene:

    import so101_eyantra  # noqa: F401  (first)
    from playground_sim2real import PlaygroundSim2Real

Check the setup:  python so101_eyantra.py --check
Turn the redirect off for one run:  SO101_EYANTRA_DISABLE=1 python ...
"""

import importlib.abc
import importlib.util
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
MODEL_DIR = ROOT / "robots" / "so101_eyantra"
SO101_XML = MODEL_DIR / "so101.xml"
SCENE_XML = MODEL_DIR / "scene.xml"
WRIST_CAMERA = "wrist_cam"
MOUNT_MESH = "wrist_cam_mount_32x32_uvc_so101"
# The URI that mujoco_playground and the Robotics plugin load the SO-101 from.
MENAGERIE_SO101 = "mujoco_menagerie/robotstudio_so101/so101.xml"
_ASSET_MODULE = "mujoco_playground._src.sim.asset"


def load_spec():
    """The e-Yantra SO-101 arm alone, as an MjSpec."""
    import mujoco

    return mujoco.MjSpec.from_file(str(SO101_XML))


def load_model(scene=True):
    """An MjModel of the arm, on Menagerie's floor scene by default."""
    import mujoco

    return mujoco.MjModel.from_xml_path(str(SCENE_XML if scene else SO101_XML))


def _patch_asset_module(module):
    """Sends mujoco_playground's Menagerie SO-101 URI to the e-Yantra model; other URIs are unchanged."""
    registry = getattr(module, "_SOURCE_REGISTRY", None)
    if not isinstance(registry, dict) or "github" not in registry:
        return False
    original = registry["github"]
    if getattr(original, "_eyantra_so101", False):
        return True
    local_asset = module.LocalAsset

    class _Redirect:
        _eyantra_so101 = True

        def __call__(self, uri):
            if uri.split("?", 1)[0].endswith(MENAGERIE_SO101):
                return local_asset("local:" + str(SO101_XML))
            return original(uri)

        def __getattr__(self, name):
            return getattr(original, name)

    registry["github"] = _Redirect()
    return True


class _PatchOnImport(importlib.abc.MetaPathFinder):
    """Patches mujoco_playground's asset registry right after it is first imported."""

    # A marker rather than isinstance: the module can be loaded twice (once by a venv .pth hook,
    # once as __main__), giving two different classes. Two hooks that ask each other would recurse.
    _eyantra_so101_hook = True

    def find_spec(self, name, path, target=None):
        if name != _ASSET_MODULE:
            return None
        for finder in sys.meta_path:
            if getattr(finder, "_eyantra_so101_hook", False) or not hasattr(finder, "find_spec"):
                continue
            spec = finder.find_spec(name, path, target)
            if spec is not None and spec.loader is not None:
                loader = spec.loader
                exec_module = loader.exec_module

                def exec_and_patch(module, _exec=exec_module):
                    _exec(module)
                    _patch_asset_module(module)

                loader.exec_module = exec_and_patch
                return spec
        return None


def install():
    """Turns the redirect on (done on import). Safe to call more than once."""
    if os.environ.get("SO101_EYANTRA_DISABLE") == "1":
        return
    if _ASSET_MODULE in sys.modules:
        _patch_asset_module(sys.modules[_ASSET_MODULE])
    elif not any(getattr(f, "_eyantra_so101_hook", False) for f in sys.meta_path):
        sys.meta_path.insert(0, _PatchOnImport())


def check():
    """Loads the model (and the playground scene, if installed) and prints what it finds."""
    import mujoco

    ok = True
    model = load_model()
    cam = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, WRIST_CAMERA)
    mesh = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, MOUNT_MESH)
    print(f"Model: {SO101_XML}")
    print(f"  {model.nbody} bodies, {model.njnt} joints, {model.nu} actuators")
    print(f"  wrist camera '{WRIST_CAMERA}': {'found, fovy %.0f' % model.cam_fovy[cam] if cam >= 0 else 'MISSING'}")
    print(f"  printed mount mesh: {'found' if mesh >= 0 else 'MISSING'}")
    ok = ok and cam >= 0 and mesh >= 0
    if importlib.util.find_spec("mujoco_playground") is None:
        print("mujoco_playground: not installed in this Python (the redirect will apply once it is)")
        return ok
    if os.environ.get("SO101_EYANTRA_DISABLE") == "1":
        print("mujoco_playground: redirect turned off by SO101_EYANTRA_DISABLE=1")
        return ok
    from mujoco_playground import asset

    path = asset.get("github:google-deepmind/" + MENAGERIE_SO101).path
    redirected = pathlib.Path(str(path)).resolve() == SO101_XML.resolve()
    print(f"mujoco_playground SO-101 URI -> {path} ({'e-Yantra model' if redirected else 'NOT redirected'})")
    ok = ok and redirected
    try:
        from mujoco_playground.robots.so101.sim import scene

        scene_model = scene.so101_aloha_table().compile()
        has_mount = any(MOUNT_MESH in scene_model.mesh(i).name for i in range(scene_model.nmesh))
        has_cam = mujoco.mj_name2id(scene_model, mujoco.mjtObj.mjOBJ_CAMERA, "robot/" + WRIST_CAMERA) >= 0
        print(f"playground so101_aloha_table: printed mount {'found' if has_mount else 'MISSING'}, "
              f"robot/{WRIST_CAMERA} {'found' if has_cam else 'MISSING'}")
        ok = ok and has_mount and has_cam
    except Exception as e:  # report, do not hide: a playground version change can break this
        print(f"playground so101_aloha_table: could not build ({type(e).__name__}: {e})")
        ok = False
    return ok


install()

if __name__ == "__main__":
    if "--check" in sys.argv:
        result = check()
        print("OK" if result else "PROBLEM: see the lines above")
        sys.exit(0 if result else 1)
    print(__doc__)
