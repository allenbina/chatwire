# Issue: doc-install-and-deploy-flow

Symptom: No documentation exists for the multiple install/deploy paths, causing repeated failures where agents and the human hit the same "dist/assets missing" crash.

Reproduction: Install from git without Node/npm and try to load the web UI — crash on missing assets with no guidance on why or how to fix.

Hypothesis: The install section of README.md is incomplete and ARCHITECTURE.md does not cover the frontend build/packaging story.

Root cause: The project has multiple install paths (PyPI, git, local clone, Docker, Homebrew) with no documentation about which ones require Node/npm for the frontend build. The README install section does not mention the frontend build requirement. ARCHITECTURE.md does not explain that dist/assets/ is a build artifact (not committed) while the rest of dist/ is committed.

Why the obvious fix is wrong: Simply adding "run npm build" to the README would be incomplete — users need to understand which install paths auto-build the frontend, which require manual builds, and which ship pre-built assets. The fix needs to be comprehensive across both README.md and ARCHITECTURE.md.

Proposed fix: Rewrite the README Install section to document all install paths with clear Node/npm requirements. Add a Packaging and Deployment section to ARCHITECTURE.md explaining the frontend build pipeline and dist/ layout. Add a gotcha about dist/assets/ being a build artifact.
