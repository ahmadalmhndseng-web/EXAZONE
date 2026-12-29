"""Blender for style 24: a separate program in its own Python environment, which the studio only starts (Blender is GPL-3.0). Installed once, on request."""
import shutil
import subprocess
import sys

from . import paths
from .errors import StudioError

VERSION, PYTHON = "5.3.1", "3.13"
PACKAGES = (f"bpy=={VERSION}", "numpy>=2")


def version():
    """The version of the Blender that is installed, or None."""
    from mfs_motion import diorama
    try:
        r = subprocess.run([diorama.blender(), "-I", "-c", "import bpy, numpy; print('BLENDER', bpy.app.version_string)"], capture_output=True, text=True, timeout=180)
    except (StudioError, subprocess.SubprocessError, OSError):
        return None
    return next((x.split()[1] for x in r.stdout.splitlines() if x.startswith("BLENDER ")), None)


def install(say=print):
    """Load Blender from PyPI into its own folder. Returns its version."""
    if v := version():
        return v
    home, uv = paths.BLENDER, shutil.which("uv")
    if not uv and "%d.%d" % sys.version_info[:2] != PYTHON:
        raise StudioError(f"Blender {VERSION} needs Python {PYTHON}, and this is {sys.version.split()[0]}. Install uv (pip install uv), which brings it, and run mfs setup --blender again")
    say(f"loading Blender {VERSION} (about 430 MB; 1.3 GB on disk) into {home}")
    make = [uv, "venv", "--quiet", "--allow-existing", "-p", PYTHON, str(home)] if uv else [sys.executable, "-m", "venv", str(home)]
    py = str(home / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python"))
    load = [uv, "pip", "install", "--quiet", "--python", py, *PACKAGES] if uv else [py, "-m", "pip", "install", "--quiet", *PACKAGES]
    for c in (make, load):
        r = subprocess.run(c, capture_output=True, text=True)
        if r.returncode:
            raise StudioError(f"Blender could not be installed: {(r.stderr or r.stdout).strip()[-600:]}")
    if not (v := version()):
        raise StudioError("Blender was loaded but does not start. On Debian or Ubuntu: apt install libxrender1 libxi6 libxkbcommon0 libsm6 libgl1 libegl1")
    return v
