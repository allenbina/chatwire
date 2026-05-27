# ADR 0004: Frontend dist/ Committed to Repository

## Status

Accepted

## Date

2025-05-15

## Context

The React frontend (web/frontend/) is built with Vite and produces static assets in web/frontend/dist/. The standard practice is to .gitignore build artifacts and rebuild during CI or installation.

However, Chatwire is distributed as a Python wheel via pipx install. The wheel includes web/frontend/dist/ as package-data. If dist/ is not committed, every installation method (pipx, pip, uv) would need Node.js and npm available to build the frontend, which is a significant friction point for users who just want a Python tool.

## Decision

Commit the built frontend assets (web/frontend/dist/) to the repository. The root .gitignore has a generic dist/ rule, so web/frontend/.gitignore explicitly negates it with !dist/ to allow these files to be tracked.

Frontend rebuilds happen during development and the updated dist/ is committed alongside source changes.

## Consequences

- Positive: pipx install chatwire works without Node.js. Users get a working web UI out of the box.
- Positive: Docker builds are faster because the frontend build stage can be skipped if dist/ is already current.
- Negative: Repository size grows with each frontend rebuild (mitigated by Vite content-hashed filenames).
- Negative: Contributors must remember to rebuild and commit dist/ when changing frontend source.
