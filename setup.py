"""Custom setuptools build hook - builds the React frontend during wheel creation.

When pip install (or python -m build) runs, this overrides the build_py command
to execute npm ci and npm run build inside web/frontend/ before setuptools
collects package data. The resulting web/frontend/dist/ directory (Vite output)
is then swept into the wheel by the package_data globs in pyproject.toml.

If Node.js / npm is not available the build prints a warning and continues
so that installs on machines without Node still succeed (the app degrades
gracefully when assets are missing).
"""

import logging
import os
import shutil
import subprocess
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py as _build_py
from setuptools.command.sdist import sdist as _sdist

log = logging.getLogger(__name__)

_FRONTEND_DIR = Path(__file__).resolve().parent / "web" / "frontend"


def _build_frontend():
    pkg_json = _FRONTEND_DIR / "package.json"
    if not pkg_json.is_file():
        log.warning("Frontend package.json not found at %s - skipping frontend build", pkg_json)
        return

    npm = shutil.which("npm")
    if npm is None:
        log.warning("npm is not installed or not on PATH - skipping frontend build. The web UI will not be available unless assets are pre-built.")
        return

    dist_assets = _FRONTEND_DIR / "dist" / "assets"
    if dist_assets.is_dir() and any(dist_assets.iterdir()):
        log.info("Frontend assets already present - skipping rebuild")
        return

    log.info("Installing frontend dependencies (npm ci) ...")
    try:
        subprocess.check_call([npm, "ci", "--prefer-offline"], cwd=str(_FRONTEND_DIR), env={**os.environ, "CI": "true"})
    except subprocess.CalledProcessError as exc:
        log.warning("npm ci failed (exit %d) - skipping frontend build", exc.returncode)
        return

    log.info("Building frontend (npm run build) ...")
    try:
        subprocess.check_call([npm, "run", "build"], cwd=str(_FRONTEND_DIR))
    except subprocess.CalledProcessError as exc:
        log.warning("npm run build failed (exit %d) - frontend assets will be missing", exc.returncode)
        return

    log.info("Frontend build completed successfully")


class build_py(_build_py):
    """Extend build_py to compile the React frontend first."""

    def run(self):
        _build_frontend()
        super().run()


class sdist(_sdist):
    """Put the compiled frontend in the sdist.

    ``python -m build`` makes the wheel from the sdist, which has no frontend
    sources, so the frontend has to be compiled by this point. Stop if it is
    missing: a release without it would serve a blank page.
    """

    def run(self):
        _build_frontend()
        assets = _FRONTEND_DIR / "dist" / "assets"
        if not any(assets.glob("*.js")):
            raise SystemExit(f"No compiled frontend in {assets}. Install Node.js and check the npm output above.")
        super().run()


setup(cmdclass={"build_py": build_py, "sdist": sdist})
