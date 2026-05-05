# Homebrew formula

This directory holds the Homebrew formula for `chat-bridge`. It lives in
the main repo for development convenience — when v0.1.0 is cut, the
formula moves to a separate `homebrew-chat-bridge` tap repo so users can
run `brew tap allenbina/chat-bridge && brew install chat-bridge`.

Until then, the formula is installable directly from this checkout.

## Trying it locally

While the formula lives here (not in a tap), install with the `--HEAD`
flag — that tells brew to clone `main` and build from there, bypassing
the placeholder stable URL/SHA:

```bash
brew install --HEAD ./Formula/chat-bridge.rb
```

Verify the install:

```bash
chat-bridge --help
chat-bridge doctor
```

To uninstall while iterating:

```bash
brew uninstall chat-bridge
```

## Release checklist (when v0.1.0 is real)

- [ ] Bump `_version.py:__version__` to `0.1.0`.
- [ ] Tag and push:
      ```
      git tag v0.1.0
      git push origin v0.1.0
      ```
- [ ] Compute the tarball SHA256:
      ```
      curl -fsSL https://github.com/allenbina/chat-bridge/archive/refs/tags/v0.1.0.tar.gz | shasum -a 256
      ```
- [ ] Update the formula's `sha256` field with that value (and remove the
      placeholder TODO comment).
- [ ] Create the tap repo: a new public GitHub repo named exactly
      `homebrew-chat-bridge` (the `homebrew-` prefix is what makes
      `brew tap allenbina/chat-bridge` find it).
- [ ] Move `Formula/chat-bridge.rb` to the tap repo (preserving the path).
      Either `git mv` it out of this repo, or leave a copy here as
      "what the latest formula looks like" for reviewers — but be aware
      `brew install ./Formula/chat-bridge.rb` will then conflict with
      `brew install allenbina/chat-bridge/chat-bridge` for users who
      have both checked out. Cleaner to have a single source of truth
      in the tap.
- [ ] Test the tap install end to end on a fresh Mac:
      ```
      brew tap allenbina/chat-bridge
      brew install chat-bridge
      chat-bridge install-agents
      chat-bridge setup
      ```

## Known follow-ups

- **Pin Python deps.** Currently `pip install` resolves at install time —
  reproducible enough for now, but a real release should use
  `Language::Python::Virtualenv` with `resource` blocks (run
  `brew update-python-resources Formula/chat-bridge.rb` once a
  `pyproject.toml` exists). See OPEN_SOURCE_PLAN.md, Phase 4.
- **Bottle building.** Phase 6 in the plan: a GitHub Actions workflow
  on tag push that builds bottles on `macos-12` (Intel) and `macos-14`
  (Apple Silicon), uploads them as release assets, and updates the
  formula in the tap with `bottle do ... end`.
- **`chat-bridge --version`.** The CLI doesn't currently support it;
  adding it would let the test block check the actual version number
  instead of just `usage:`.
