"""Plugin installation from multiple sources: PyPI, zip upload, git repo.

Centralises install/uninstall logic so API endpoints and CLI commands share
a single code path.  All pip operations target the chatwire venv (the
interpreter running this process).

Security note: zip and git installs run ``pip install`` which executes
setup.py — only install packages you trust.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("chatwire.plugin_installer")

MAX_ZIP_BYTES = 10 * 1024 * 1024  # 10 MB


@dataclass
class PluginInfo:
    """Return value from install operations."""
    name: str
    version: str | None = None
    tier: str = "notify"
    install_source: str = "pypi"
    install_url: str | None = None
    update_policy: str = "manual"
    status: str = "installed"

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


class PluginInstaller:
    """Handles plugin installation from all sources."""

    def __init__(
        self,
        venv_path: Path | None = None,
        config_dir: Path | None = None,
    ):
        # venv_path: root of the venv (sys.prefix inside a venv).
        self.venv_path = venv_path or Path(sys.prefix)
        self.config_dir = config_dir or (Path.home() / ".chatwire" / "plugins")
        self.config_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def install_from_pypi(self, package: str) -> PluginInfo:
        """Install a package from PyPI into the chatwire venv."""
        import asyncio

        pip = self._get_venv_pip()
        cmd = [pip, "install", package]

        def _run():
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if result.returncode != 0:
                raise RuntimeError(
                    f"pip install failed: {(result.stderr or result.stdout)[:500]}"
                )
            return result

        await asyncio.to_thread(_run)

        dist_name = package.split("==")[0].split("[")[0]
        version = self._get_installed_version(dist_name)

        info = PluginInfo(
            name=dist_name,
            version=version,
            install_source="pypi",
            tier="notify",
        )
        self._save_install_metadata(dist_name, info)
        return info

    async def install_from_zip(self, zip_path: Path) -> PluginInfo:
        """Install a plugin from a local zip file."""
        import asyncio

        # Validate size.
        if zip_path.stat().st_size > MAX_ZIP_BYTES:
            raise ValueError(
                f"Zip file too large ({zip_path.stat().st_size} bytes, max {MAX_ZIP_BYTES})"
            )

        if not zipfile.is_zipfile(zip_path):
            raise ValueError("File is not a valid zip archive")

        with tempfile.TemporaryDirectory(prefix="chatwire-zip-") as tmpdir:
            tmp = Path(tmpdir)
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(tmp)

            # The package root may be inside a single subdirectory.
            pkg_root = self._find_package_root(tmp)
            validation = self._validate_package(pkg_root)

            pip = self._get_venv_pip()
            cmd = [pip, "install", str(pkg_root)]

            def _run():
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                if result.returncode != 0:
                    raise RuntimeError(
                        f"pip install failed: {(result.stderr or result.stdout)[:500]}"
                    )

            await asyncio.to_thread(_run)

        name = validation["name"]
        version = self._get_installed_version(name) or validation.get("version")
        info = PluginInfo(
            name=name,
            version=version,
            install_source="zip",
            tier="notify",
        )
        self._save_install_metadata(name, info)
        return info

    async def install_from_git(
        self, url: str, update_policy: str = "manual"
    ) -> PluginInfo:
        """Clone a git repo and install the package from it."""
        import asyncio

        if update_policy not in ("manual", "startup", "daily"):
            raise ValueError(f"Invalid update_policy: {update_policy!r}")

        if not (url.startswith("https://") or url.startswith("git://")
                or url.startswith("http://") or url.startswith("file://")):
            raise ValueError(f"Invalid git URL: {url!r} (must be https://, git://, or file://)")

        # Clone into a persistent cache dir so we can pull later.
        cache_dir = self.config_dir / "_git_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)

        # Derive a stable dir name from the URL.
        repo_name = url.rstrip("/").rsplit("/", 1)[-1]
        if repo_name.endswith(".git"):
            repo_name = repo_name[:-4]
        clone_dir = cache_dir / repo_name

        def _clone():
            if clone_dir.exists():
                shutil.rmtree(clone_dir)
            result = subprocess.run(
                ["git", "clone", "--depth", "1", url, str(clone_dir)],
                capture_output=True, text=True, timeout=120,
            )
            if result.returncode != 0:
                raise RuntimeError(
                    f"git clone failed: {(result.stderr or result.stdout)[:500]}"
                )

        await asyncio.to_thread(_clone)

        validation = self._validate_package(clone_dir)

        pip = self._get_venv_pip()

        def _install():
            result = subprocess.run(
                [pip, "install", str(clone_dir)],
                capture_output=True, text=True, timeout=120,
            )
            if result.returncode != 0:
                raise RuntimeError(
                    f"pip install failed: {(result.stderr or result.stdout)[:500]}"
                )

        await asyncio.to_thread(_install)

        name = validation["name"]
        version = self._get_installed_version(name) or validation.get("version")
        info = PluginInfo(
            name=name,
            version=version,
            install_source="git",
            install_url=url,
            update_policy=update_policy,
            tier="notify",
        )
        self._save_install_metadata(name, info)
        return info

    async def uninstall(self, name: str, purge: bool = False) -> None:
        """Uninstall a plugin package and optionally remove config/state."""
        import asyncio

        pip = self._get_venv_pip()

        def _run():
            result = subprocess.run(
                [pip, "uninstall", "-y", name],
                capture_output=True, text=True, timeout=120,
            )
            # Exit 1 = package not installed — acceptable.
            if result.returncode not in (0, 1):
                raise RuntimeError(
                    f"pip uninstall failed: {(result.stderr or result.stdout)[:500]}"
                )

        await asyncio.to_thread(_run)

        # Remove git cache if present.
        git_cache = self.config_dir / "_git_cache" / name
        if git_cache.exists():
            shutil.rmtree(git_cache, ignore_errors=True)

        if purge:
            plugin_dir = self.config_dir / name
            if plugin_dir.exists():
                shutil.rmtree(plugin_dir, ignore_errors=True)

    async def update_git_plugins(self) -> list[PluginInfo]:
        """Pull and reinstall all git-installed plugins that allow updates.

        Returns a list of PluginInfo for plugins that were updated.
        """
        import asyncio

        updated: list[PluginInfo] = []
        if not self.config_dir.exists():
            return updated

        for child in self.config_dir.iterdir():
            if not child.is_dir() or child.name.startswith("_"):
                continue
            meta_path = child / "install_meta.json"
            if not meta_path.exists():
                continue
            try:
                meta = json.loads(meta_path.read_text())
            except Exception:
                continue
            if meta.get("install_source") != "git":
                continue
            if meta.get("update_policy") == "manual":
                continue

            url = meta.get("install_url")
            if not url:
                continue

            repo_name = url.rstrip("/").rsplit("/", 1)[-1]
            if repo_name.endswith(".git"):
                repo_name = repo_name[:-4]
            clone_dir = self.config_dir / "_git_cache" / repo_name

            if not clone_dir.exists():
                continue

            def _pull_and_install(cd=clone_dir):
                # Pull latest.
                r = subprocess.run(
                    ["git", "-C", str(cd), "pull", "--ff-only"],
                    capture_output=True, text=True, timeout=60,
                )
                if r.returncode != 0:
                    log.warning("git pull failed for %s: %s", cd, r.stderr[:200])
                    return False
                # Reinstall.
                pip = self._get_venv_pip()
                r2 = subprocess.run(
                    [pip, "install", "--upgrade", str(cd)],
                    capture_output=True, text=True, timeout=120,
                )
                return r2.returncode == 0

            ok = await asyncio.to_thread(_pull_and_install)
            if ok:
                version = self._get_installed_version(child.name)
                info = PluginInfo(
                    name=child.name,
                    version=version,
                    install_source="git",
                    install_url=url,
                    update_policy=meta.get("update_policy", "manual"),
                )
                self._save_install_metadata(child.name, info, update_check=True)
                updated.append(info)

        return updated

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _validate_package(self, path: Path) -> dict:
        """Check for pyproject.toml or setup.py and chatwire entry points.

        Returns {"name": ..., "version": ...} on success.
        Raises ValueError on validation failure.
        """
        has_pyproject = (path / "pyproject.toml").exists()
        has_setup_py = (path / "setup.py").exists()

        if not has_pyproject and not has_setup_py:
            raise ValueError(
                "Package must contain pyproject.toml or setup.py"
            )

        name = None
        version = None

        if has_pyproject:
            name, version = self._parse_pyproject(path / "pyproject.toml")

        if not name and has_setup_py:
            # Fall back: derive name from directory.
            name = path.name

        if not name:
            name = path.name

        # Check for chatwire entry points.
        if has_pyproject:
            if not self._has_chatwire_entry_points(path / "pyproject.toml"):
                raise ValueError(
                    "Package must declare chatwire.integrations or chatwire.themes "
                    "entry point in pyproject.toml"
                )

        return {"name": name, "version": version}

    def _parse_pyproject(self, path: Path) -> tuple[str | None, str | None]:
        """Extract name and version from pyproject.toml (best-effort)."""
        text = path.read_text()
        name = None
        version = None
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("name") and "=" in stripped:
                val = stripped.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    name = val
            if stripped.startswith("version") and "=" in stripped:
                val = stripped.split("=", 1)[1].strip().strip('"').strip("'")
                if val:
                    version = val
        return name, version

    def _has_chatwire_entry_points(self, pyproject_path: Path) -> bool:
        """Check if pyproject.toml declares chatwire entry points."""
        text = pyproject_path.read_text()
        return (
            "chatwire.integrations" in text
            or "chatwire.themes" in text
        )

    def _find_package_root(self, extracted_dir: Path) -> Path:
        """Find the actual package root inside an extracted zip.

        If the zip contains a single top-level directory, use that.
        Otherwise use the extracted_dir itself.
        """
        children = [c for c in extracted_dir.iterdir() if not c.name.startswith(".")]
        if len(children) == 1 and children[0].is_dir():
            candidate = children[0]
            if (candidate / "pyproject.toml").exists() or (candidate / "setup.py").exists():
                return candidate
        return extracted_dir

    def _get_venv_pip(self) -> str:
        """Return path to pip in chatwire's venv."""
        # Use the same Python that's running this process.
        return sys.executable

    def _get_installed_version(self, dist_name: str) -> str | None:
        """Get the installed version of a distribution."""
        import importlib.metadata
        try:
            return importlib.metadata.version(dist_name)
        except importlib.metadata.PackageNotFoundError:
            return None

    def _save_install_metadata(
        self,
        name: str,
        info: PluginInfo,
        update_check: bool = False,
    ) -> None:
        """Persist install metadata alongside the plugin config."""
        plugin_dir = self.config_dir / name
        plugin_dir.mkdir(parents=True, exist_ok=True)
        meta_path = plugin_dir / "install_meta.json"

        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        existing = {}
        if meta_path.exists():
            try:
                existing = json.loads(meta_path.read_text())
            except Exception:
                pass

        meta = {
            "install_source": info.install_source,
            "install_url": info.install_url,
            "update_policy": info.update_policy,
            "installed_at": existing.get("installed_at", now),
            "last_update_check": now if update_check else existing.get("last_update_check"),
        }

        meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True))

    def get_install_metadata(self, name: str) -> dict | None:
        """Load persisted install metadata for a plugin."""
        meta_path = self.config_dir / name / "install_meta.json"
        if not meta_path.exists():
            return None
        try:
            return json.loads(meta_path.read_text())
        except Exception:
            return None


def detect_source_type(source: str) -> str:
    """Auto-detect install source type from a string.

    Returns one of: 'zip', 'git', 'pypi'.
    """
    if source.endswith(".zip") or (os.path.isfile(source) and source.endswith(".zip")):
        return "zip"
    if source.startswith(("https://", "git://", "http://", "file://")):
        return "git"
    return "pypi"
