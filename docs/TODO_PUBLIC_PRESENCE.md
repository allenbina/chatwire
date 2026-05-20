# Public Presence TODO

## GitHub Cleanup
- [ ] Archive/private `python_problems`
- [ ] Archive/private `angular-essential-training`
- [ ] Archive/private `practical-python`
- [ ] Archive/private `Encoder`
- [ ] Archive/private `es-cec-input`
- [ ] Archive/private `snake-game`
- [ ] Keep `tuya-convert-os` — include on site (manually reflashed Tuya sockets before discovering the tool)
- [ ] Keep `vial-qmk` — shows QMK experience
- [ ] Add description to `allenbina.github.io`
- [ ] Add description to `dactyl_manuform`
- [ ] Pin best repos on GitHub profile

## Personal Site (allenbina.github.io)
- [ ] Design: fun/colorful style (not LinkedIn — personal projects + genuine interests)
- [ ] Build page: hero section with name + one-liner
- [ ] Build page: featured projects (chatwire, keyboards, homelab)
- [ ] Build page: brief bio
- [ ] Build page: links/socials
- [ ] User: final copy pass for voice and personality

## Chatwire Landing Page
- [ ] Build product page: hero + one-liner + screenshot
- [ ] Build product page: feature grid
- [ ] Build product page: install commands (pip/brew/uv)
- [ ] Build product page: comparison vs alternatives
- [ ] User: provide current web UI screenshots
- [ ] User: provide or design logo/icon

## Press Repo Audit
- [ ] Verify bios still accurate
- [ ] Verify press release matches current features
- [ ] Verify comparison table vs BlueBubbles/AirMessage
- [ ] Verify outreach drafts ready or outdated
- [ ] Check logo exists and is current
- [ ] Check screenshots are current UI
- [ ] Fill headshot placeholder with real photo
- [ ] Generate PDF press kit from press-kit.md

## Photos
- [x] User: decide where photos are → Immich external library on plinux
- [x] User: stage files on plinux → /home/mediafront/chatwire_photo_assets/ (979 files, 1.1GB)
- [x] Immich volume mount added (homelab-docker afb5be6, pending webhook deploy)
- [ ] Set up Immich external library (UI: Administration → Libraries → /external/chatwire_photo_assets)
- [ ] User: select 3-5 press-style headshots (candidates in newshots/)
- [ ] User: find more halloween costume pics + thermostat build photos
- [ ] Daughter face handling: emoji overlay on face. DO NOT include any photos until user reviews.
- [ ] Review PII: strip EXIF (location, camera), blur other people's names in screenshots
- [ ] Resize/optimize for web (og:image, profile, press kit sizes)

## De-LLM Pass (press materials — ongoing, even post-RC1)
- [ ] User: rewrite press kit bios, page text in own voice (press-facing stuff)
- [ ] Technical docs can stay LLM-written — that's fine
- [ ] Structure and formatting audit
- [ ] Link check across all docs

## Domains
- [x] chatwire.app owned via Cloudflare
- [ ] Point chatwire.app at chatwire landing page
- [ ] Point allenbina.uk at personal site via CF DNS
- [ ] Set up GitHub Pages CNAME

## Decisions Made
- [x] chatwire.app — owned via Cloudflare, canonical product URL
- [x] vial-qmk — keep public (shows QMK experience)
- [x] tuya-convert-os — keep public (include on site — manually reflashed sockets)
- [x] Site style — fun/colorful, not corporate
- [x] Photos — staged on plinux, Immich external library set up
- [x] Daughter photos — emoji overlay on face, no photos published without user review
- [x] De-LLM scope — press-facing text only, technical docs can stay LLM-written
