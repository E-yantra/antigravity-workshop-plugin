#!/usr/bin/env python3
"""Put the e-Yantra SO-101 model (printed wrist camera mount) into an Antigravity workspace.

  setup_workspace.py [WORKSPACE] [--source URL_OR_DIR] [--venv VENV_OR_PYTHON] [--no-check]

WORKSPACE   the workspace folder (default: the current folder)
--source    where the model comes from. Default: the published e-Yantra sim lab
            (https://e-yantra.github.io/physical-ai-sim-lab/robots/so101/). A local sim-lab
            checkout works too: .../physical-ai-sim-lab/playground/robots/so101
--venv      a Python venv (folder) or interpreter that runs MuJoCo / mujoco_playground, e.g. the
            Robotics plugin's mujoco_playground/.venv. A .pth file is added there so every Python
            in that venv can `import so101_eyantra` and gets the redirect automatically.
--no-check  skip the final model check

Writes, inside WORKSPACE:
  robots/so101_eyantra/            the model (so101.xml, scene.xml, assets/*.stl, licences)
  robots/so101_eyantra/SOURCE.txt  where and when it was fetched, with the so101.xml checksum
  so101_eyantra.py                 load helpers + the mujoco_playground redirect
  .agents/rules/so101-eyantra-model.md   an always-on rule telling the agent to use this model
"""

import argparse
import datetime
import gzip
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request

DEFAULT_SOURCE = "https://e-yantra.github.io/physical-ai-sim-lab/robots/so101/"
HERE = pathlib.Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
REQUIRED = ["so101.xml", "scene.xml", "LICENSE", "PROVENANCE.md"]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "so101-eyantra-workspace"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def gunzip_if_needed(data):
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data


def copy_from_url(base, dest):
    base = base if base.endswith("/") else base + "/"
    top = json.loads(fetch(base + "files.json"))
    assets = json.loads(fetch(base + "assets/files.json"))
    for name in top:
        (dest / name).write_bytes(fetch(base + name))
    (dest / "assets").mkdir()
    for name in assets:
        data = gunzip_if_needed(fetch(base + "assets/" + name))
        out = name[:-3] if name.endswith(".gz") else name  # the site gzips meshes; MJCF names .stl
        (dest / "assets" / out).write_bytes(data)
    return len(top), len(assets)


def copy_from_dir(src, dest):
    n_top = 0
    for p in src.iterdir():
        if p.is_file() and p.suffix in {".xml", ".md"} or p.name == "LICENSE":
            shutil.copy2(p, dest / p.name)
            n_top += 1
    (dest / "assets").mkdir()
    n_assets = 0
    for p in sorted((src / "assets").iterdir()):
        if p.name.endswith(".stl"):
            shutil.copy2(p, dest / "assets" / p.name)
            n_assets += 1
        elif p.name.endswith(".stl.gz") and not (src / "assets" / p.name[:-3]).exists():
            (dest / "assets" / p.name[:-3]).write_bytes(gzip.decompress(p.read_bytes()))
            n_assets += 1
    return n_top, n_assets


def install_model(workspace, source):
    target = workspace / "robots" / "so101_eyantra"
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = pathlib.Path(tempfile.mkdtemp(prefix=".so101_eyantra-", dir=target.parent))
    try:
        if source.startswith(("http://", "https://")):
            n_top, n_assets = copy_from_url(source, staging)
        else:
            src = pathlib.Path(source).expanduser().resolve()
            if not (src / "so101.xml").exists():
                sys.exit(f"ERROR: {src} has no so101.xml")
            n_top, n_assets = copy_from_dir(src, staging)
        missing = [n for n in REQUIRED if not (staging / n).exists()]
        if missing:
            sys.exit(f"ERROR: the source is missing {', '.join(missing)}")
        xml = (staging / "so101.xml").read_text(encoding="utf-8")
        if "wrist_cam_mount_32x32_uvc_so101" not in xml:
            sys.exit("ERROR: this so101.xml has no printed wrist camera mount; it is not the e-Yantra model")
        digest = hashlib.sha256(xml.encode()).hexdigest()
        (staging / "SOURCE.txt").write_text(
            f"Source: {source}\nFetched: {datetime.datetime.now().isoformat(timespec='seconds')}\n"
            f"so101.xml sha256: {digest}\nFiles: {n_top} top-level, {n_assets} meshes\n",
            encoding="utf-8",
        )
        old = None
        if target.exists():
            old = target.with_name(f"so101_eyantra.previous")
            if old.exists():
                shutil.rmtree(old)
            target.rename(old)
        staging.rename(target)
        if old is not None:
            shutil.rmtree(old)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    print(f"Model: {target} ({n_top} files, {n_assets} meshes, so101.xml sha256 {digest[:12]})")
    return digest


def install_files(workspace):
    shutil.copy2(TEMPLATES / "so101_eyantra.py", workspace / "so101_eyantra.py")
    rules = workspace / ".agents" / "rules"
    rules.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEMPLATES / "so101-eyantra-model.md", rules / "so101-eyantra-model.md")
    print(f"Module: {workspace / 'so101_eyantra.py'}")
    print(f"Rule:   {rules / 'so101-eyantra-model.md'} (always on in this workspace)")


def venv_python(arg):
    p = pathlib.Path(arg).expanduser()
    if p.is_dir():
        p = p / "bin" / "python"
    if not p.exists():
        sys.exit(f"ERROR: no Python at {p}")
    return str(p)


def install_pth(python, workspace):
    site = subprocess.run([python, "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"],
                          check=True, capture_output=True, text=True).stdout.strip()
    pth = pathlib.Path(site) / "so101_eyantra_workspace.pth"
    # A path line, then an import line: Python runs import lines in .pth files at start-up.
    # The import only adds a lazy hook; nothing heavy is loaded until mujoco_playground is.
    pth.write_text(f"{workspace}\nimport so101_eyantra\n", encoding="utf-8")
    print(f"Venv hook: {pth}")


def run_check(python, workspace):
    print(f"Checking with {python} ...")
    r = subprocess.run([python, str(workspace / "so101_eyantra.py"), "--check"], cwd=workspace)
    return r.returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workspace", nargs="?", default=".")
    ap.add_argument("--source", default=DEFAULT_SOURCE)
    ap.add_argument("--venv")
    ap.add_argument("--no-check", action="store_true")
    a = ap.parse_args()
    workspace = pathlib.Path(a.workspace).expanduser().resolve()
    if not workspace.is_dir():
        sys.exit(f"ERROR: {workspace} is not a folder")
    install_model(workspace, a.source)
    install_files(workspace)
    python = None
    if a.venv:
        python = venv_python(a.venv)
        install_pth(python, workspace)
    if a.no_check:
        return 0
    if python is None:
        has_mujoco = subprocess.run([sys.executable, "-c", "import mujoco"], capture_output=True).returncode == 0
        python = sys.executable if has_mujoco else None
    if python is None:
        print("Check skipped: this Python has no mujoco. Run `python so101_eyantra.py --check` with the Python that does.")
        return 0
    return 0 if run_check(python, workspace) else 1


if __name__ == "__main__":
    sys.exit(main())
