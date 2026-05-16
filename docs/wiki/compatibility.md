# macOS Compatibility Matrix

This page tracks which chatwire features work on which macOS versions and
hardware configurations.

Legend: ✅ works · ⚠️ works with caveats · ❌ not supported · 🔬 untested

---

## macOS version support

| Feature | 12 Monterey | 13 Ventura | 14 Sonoma | 15 Sequoia |
|---------|:-----------:|:----------:|:---------:|:----------:|
| Bridge (read chat.db) | ✅ | ✅ | ✅ | ✅ |
| Send iMessage (AppleScript) | ✅ | ✅ | ✅ | ✅ |
| Send SMS / RCS (AppleScript) | ✅ | ✅ | ✅ | ⚠️ [1] |
| Contact name resolution | ✅ | ✅ | ✅ | ✅ |
| Group chat support | ✅ | ✅ | ✅ | ✅ |
| Photo / video attachments | ✅ | ✅ | ✅ | ✅ |
| HEIC → JPEG conversion (sips) | ✅ | ✅ | ✅ | ✅ |
| Tapbacks / reactions (read) | ✅ | ✅ | ✅ | ✅ |
| Tapbacks / reactions (send) | ❌ [2] | ✅ | ✅ | ✅ |
| Edit message (send) | ❌ [2] | ✅ | ✅ | ✅ |
| Unsend message | ❌ [2] | ✅ | ✅ | ✅ |
| Edit history (`date_edited`) | ❌ [3] | ✅ | ✅ | ✅ |
| Read receipts | ✅ | ✅ | ✅ | ✅ |
| Inline replies | ✅ | ✅ | ✅ | ✅ |
| Location share cards | ✅ | ✅ | ✅ | ✅ |
| Sticker / Memoji display | ✅ | ✅ | ✅ | ✅ |
| launchd agents (auto-start) | ✅ | ✅ | ✅ | ✅ |
| `chatwire doctor` TCC checks | ✅ | ✅ | ✅ | ✅ |
| Notifications (ntfy/Telegram) | ✅ | ✅ | ✅ | ✅ |
| Web UI (all features) | ✅ | ✅ | ✅ | ✅ |
| Plugin system | ✅ | ✅ | ✅ | ✅ |

**Notes**

[1] On macOS 15 Sequoia, Apple changed how RCS messages are handled in
Messages.app. The AppleScript interface for SMS/RCS `send text` commands
behaves differently for green-bubble contacts in some configurations. iMessage
(blue bubble) is unaffected. Watch issue #87 for updates.

[2] macOS 13 Ventura added the `react with reaction` and `edit message`
AppleScript commands to Messages.app. On macOS 12, these features are not
available via AppleScript — no known workaround. The web UI hides
Edit/Unsend buttons on macOS < 13; tapback reactions should also be hidden
(currently shown but fail with a toast error — fix pending).

[3] The `date_edited` column in chat.db was added in macOS 13. On macOS 12,
edited messages show their final text but no edit history is available.

---

## Minimum macOS requirement

**macOS 12.0 (Monterey)** — this is the oldest version the author has tested.
Older versions may work but are not supported.

macOS 11 (Big Sur) is missing some TCC privacy APIs that chatwire's `doctor`
command checks. The bridge itself may work, but `chatwire doctor` will report
unexpected results.

---

## Hardware / architecture

| | Intel (x86_64) | Apple Silicon (arm64) |
|-|:--------------:|:---------------------:|
| Bridge | ✅ | ✅ |
| sips HEIC conversion | ✅ | ✅ |
| AppleScript send | ✅ | ✅ |
| Rosetta 2 (Intel on AS) | ✅ | n/a |
| Performance | ✅ | ✅ faster |

chatwire is a pure-Python package. It runs natively on both Intel and Apple
Silicon Macs without any native extensions.

The reference install (see `docs/REFERENCE_INSTALL.md`) was first developed
on an **Intel MacBook Air (2017) running macOS 12 Monterey**. Apple Silicon
is tested on M1/M2/M3 machines running macOS 13–15.

---

## Python version support

| Python | Supported | Notes |
|--------|:---------:|-------|
| 3.9 | ⚠️ | Might work; not tested |
| 3.10 | ⚠️ | Might work; not tested |
| 3.11 | ✅ | Supported |
| 3.12 | ✅ | Supported; recommended |
| 3.13 | ✅ | Supported; default for pipx installs on macOS 15 |
| 3.14+ | 🔬 | Untested |

The `pipx install chatwire` path uses whichever Python `pipx` resolves,
typically the newest available. Homebrew installs use the brew-managed Python.
Both are ≥ 3.11 on any macOS version chatwire supports.

---

## Permissions by macOS version

Permissions are granted via **System Settings → Privacy & Security**.
See [`docs/wiki/permissions.md`](permissions.md) for grant instructions.

| Permission | 12 Monterey | 13 Ventura | 14 Sonoma | 15 Sequoia |
|------------|:-----------:|:----------:|:---------:|:----------:|
| Full Disk Access | System Prefs | System Settings | System Settings | System Settings |
| Automation → Messages | System Prefs | System Settings | System Settings | System Settings |
| Contacts | System Prefs | System Settings | System Settings | System Settings |

> **Monterey note**: The UI is still called "System Preferences" (not "System
> Settings") on macOS 12. The permission paths are otherwise identical.

---

## iMessage feature history (when Apple introduced each feature)

| Feature | macOS version | iOS version | Year | Notes |
|---------|:------------:|:-----------:|:----:|-------|
| iMessage launch | 10.8 Mountain Lion | iOS 5 | 2012 | Basic text + photo messaging |
| Read receipts | 10.8 Mountain Lion | iOS 5 | 2012 | Per-conversation toggle |
| Group chat | 10.8 Mountain Lion | iOS 5 | 2012 | |
| Send/receive attachments | 10.8 Mountain Lion | iOS 5 | 2012 | Photos, video, audio |
| Tapback reactions (UI) | 10.12 Sierra | iOS 10 | 2016 | ❤️ 👍 👎 😂 ‼️ ❓ — stored in chat.db |
| Tapback reactions (AppleScript) | 13 Ventura | — | 2022 | `react with reaction` command |
| Inline replies (UI) | 10.15 Catalina | iOS 14 | 2020 | `reply_to_guid` in chat.db |
| Inline replies (chat.db field) | 13 Ventura | — | 2022 | `reply_to_guid` column added |
| Edit sent messages (UI) | 13 Ventura | iOS 16 | 2022 | 15-minute window, 5 edits max |
| Edit messages (AppleScript) | 13 Ventura | — | 2022 | `edit message` command |
| Unsend messages (UI) | 13 Ventura | iOS 16 | 2022 | 2-minute window |
| Unsend messages (AppleScript) | 13 Ventura | — | 2022 | |
| `date_edited` in chat.db | 13 Ventura | — | 2022 | Tracks edit history |
| Stickers / Memoji | 10.14 Mojave | iOS 12 | 2018 | Stored as image attachments |
| Link previews | 10.14 Mojave | iOS 13 | 2019 | `balloon_bundle_id` metadata |
| Location sharing | 10.15 Catalina | iOS 13 | 2019 | Maps link cards |
| RCS support | 15 Sequoia | iOS 18 | 2024 | Green-bubble interop |
| Check In (safety) | 14 Sonoma | iOS 17 | 2023 | Not accessible via AppleScript |
| Audio messages | 10.10 Yosemite | iOS 8 | 2014 | Stored as .caf attachments |

> **Key takeaway for chatwire**: macOS 13 Ventura is the dividing line.
> Reading messages, tapbacks, and attachments works on macOS 12+, but
> *sending* reactions, edits, and unsends requires macOS 13+ due to
> AppleScript API additions.

---

## chat.db schema notes

The chat.db SQLite schema has evolved across macOS versions. Chatwire handles
these differences internally:

| Field / behavior | 12 Monterey | 13 Ventura | 14+ Sonoma |
|-----------------|:-----------:|:----------:|:----------:|
| `message.is_read` | ✅ | ✅ | ✅ |
| `message.date_read` | ✅ | ✅ | ✅ |
| `message.associated_message_type` (tapbacks) | ✅ | ✅ | ✅ |
| `message.reply_to_guid` | ⚠️ [4] | ✅ | ✅ |
| `message.balloon_bundle_id` (location) | ✅ | ✅ | ✅ |
| RCS messages in chat.db | ❌ | ⚠️ | ✅ |

[4] `reply_to_guid` was added in macOS 13. On macOS 12, inline reply context
is not available from chat.db; messages still display normally, just without
the quoted-reply block.

---

## Known issues

| Issue | Affected | Status |
|-------|----------|--------|
| RCS/SMS AppleScript on Sequoia | macOS 15 | Investigating (#87) |
| Tapback send buttons shown but fail on Monterey | macOS 12 | Fix pending — hide when < 13 |
| `reply_to_guid` absent on Monterey | macOS 12 | By design — field didn't exist |
| `date_edited` absent on Monterey | macOS 12 | By design — field didn't exist |
| TCC prompts on first run require GUI session | All | By design — macOS requirement |
| `chatwire doctor` may show stale binary path after Python upgrade | All | Re-grant FDA to new binary |

---

## Testing matrix

The following configurations are actively tested before each release:

| Hardware | macOS | Python | Status |
|----------|-------|--------|--------|
| MacBook Air 2017 (Intel) | 12.7.x Monterey | 3.12 | ✅ reference install |
| MacBook Pro M2 | 14.x Sonoma | 3.13 | ✅ author's daily driver |
| MacBook Pro M3 | 15.x Sequoia | 3.13 | ✅ CI target |

Contributions with test results on other configurations are welcome — open an
issue with your hardware, macOS version, and `chatwire doctor` output.
