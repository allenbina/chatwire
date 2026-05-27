# Issue: fix-frontend-build-packaging
Symptom: Installing chatwire from git crashes on startup because Vite JS/CSS bundles are missing from web/frontend/dist/
Reproduction: pip install git+https://github.com/allenbina/chatwire then start the app. dist/ exists (PWA scaffolding) so the guard passes, but StaticFiles(directory=dist/assets) crashes because assets/ does not exist.
Hypothesis: The Python packaging has no build hook to compile the frontend the Dockerfile uses a multi-stage build but pip install does not.
Root cause: setup.py does not exist; pyproject.toml uses plain setuptools with no custom build step. The only working install path is from PyPI where assets were pre-built. The web/main.py guard checks _react_dist.is_dir() but does not verify that the assets/ subdirectory actually exists, so it enters the mount block and crashes.
Why the obvious fix is wrong: Simply committing built assets to git is fragile (they go stale) and was already tried (dist/ has scaffolding but not bundles). Removing the dist/ directory from git would break the guard differently.
Proposed fix: (1) Add setup.py with a custom build_py command that runs npm ci + npm run build during wheel creation, gracefully skipping if npm is unavailable. (2) Fix the guard in web/main.py to check for assets/ subdirectory existence before mounting, so the app degrades gracefully instead of crashing.
