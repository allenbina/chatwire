### https://www.reddit.com/r/chatwire/

https://x.com/chatwireapp

https://discord.gg/a2dA5kPxJS 

###         https://dsc.gg/chatwire

&nbsp;

www.linkedin.com/in/allenbina

&nbsp;

chatwire github page

allenbina github repo

demo

video

&nbsp;

email

phone

&nbsp;

&nbsp;

&nbsp;

- **9to5Mac** — they cover Mac software and iMessage workarounds regularly. Contact via their tips page or find a staff writer on Twitter.
- **MacRumors** — same deal, very relevant audience.
- **XDA Developers** — they literally published the BlueBubbles vs AirMessage comparison piece. Pitch them a "there's a third option now" angle. Find the writer of that article (Brady Snyder) and reach out directly.
- **The Verge** — long shot but they've covered iMessage alternatives. Better to target a specific writer there who covers Apple.
- **Hacker News (Show HN)** — this is actually your best single move. A well-written Show HN post can get you thousands of GitHub stars in 24 hours. The "built entirely with Claude on \$100/month" angle is legitimately interesting to that community.
- **The Changelog** — podcast and blog focused on open-source projects. They love this kind of thing.
- **CNET** — too mass-market, the install complexity will put their editors off. Skip or deprioritize.
- **YC blog** — that's essays.ycombinator.com, which is a personal blog platform. I think you mean Hacker News, which is what most people mean by "the YC thing."

&nbsp;

&nbsp;

&nbsp;

&nbsp;

### What Makes Chatwire Different

First, get this clear in your own head before writing anything, because "similar to BlueBubbles but different" is going to be the first question every journalist asks.

**BlueBubbles** is Android/Windows/Linux-first. It requires their dedicated phone app, leans on Google Firebase for message delivery, and ships as a GUI server app you run on your Mac. It's great but it's a walled ecosystem.

**AirMessage** is Android-only, proprietary (closed source), routes through AirMessage's own relay servers, and has no plugin system.

**Chatwire** is different in a few concrete ways:

- **Telegram as a first-class client** — no dedicated app required, you just use Telegram on any device. That's a genuinely novel approach.
- **Plugin-first architecture** — extensible via `pipx inject`, with auto-generated settings UI per plugin. BlueBubbles has nothing like this.
- **Self-hoster DNA** — headless CLI install, launchd daemons, Tailscale/Cloudflare Zero Trust as the intended access model, ntfy/Pushover baked in. This is written for the same people who run Jellyfin and Uptime Kuma.
- **Zero telemetry, no relay servers** — your messages never touch a third-party server unless you point a plugin at one.
- **pipx install from PyPI** — no GUI, no Electron, no 400MB download.

That's your pitch. *"iMessage relay for self-hosters and Telegram users. No dedicated app, no relay servers, plugin system, CLI-first."*

* * *

### Subreddits

These are the ones I'd hit, roughly in order of highest ROI:

**Tier 1 — most relevant audience, post here first**

- r/selfhosted — this is your primary community. The headless, plugin, Tailscale angle is exactly what they care about.
- r/BlueBubbles — people actively looking for alternatives or complaining about BlueBubbles issues. Don't trash BB, just present a different philosophy.
- r/beeper — Beeper's iMessage support got degraded; these users are actively shopping around.

**Tier 2 — good secondary reach**

- r/MacOS — Mac-specific, decent size.
- r/apple — larger but noisier, you'll get lost unless the post hooks.
- r/homelab — you know this community, they'll appreciate the architecture.
- r/Telegram — pitch the angle that Chatwire turns Telegram into your iMessage client.

**Tier 3 — worth a shot**

- r/sysadmin — the headless launchd daemon angle works here.
- r/AirMessage — small but targeted.
- r/privacy — zero telemetry, no relay servers is a strong hook here.

For the subreddit posts, don't just drop a link. Lead with the problem ("I want iMessage on my phone without installing yet another dedicated app"), describe your approach, then link. Include a screenshot of the web UI and the Telegram relay in action.

* * *

### Blog/Media Outreach

**MKBHD** — be realistic: he gets hundreds of pitches and this is too niche for his audience. Maybe worth a cold DM on Twitter/X but don't bank on it.

The better targets for this specific product:

- **9to5Mac** — they cover Mac software and iMessage workarounds regularly. Contact via their tips page or find a staff writer on Twitter.
- **MacRumors** — same deal, very relevant audience.
- **XDA Developers** — they literally published the BlueBubbles vs AirMessage comparison piece. Pitch them a "there's a third option now" angle. Find the writer of that article (Brady Snyder) and reach out directly.
- **The Verge** — long shot but they've covered iMessage alternatives. Better to target a specific writer there who covers Apple.
- **Hacker News (Show HN)** — this is actually your best single move. A well-written Show HN post can get you thousands of GitHub stars in 24 hours. The "built entirely with Claude on \$100/month" angle is legitimately interesting to that community.
- **The Changelog** — podcast and blog focused on open-source projects. They love this kind of thing.
- **CNET** — too mass-market, the install complexity will put their editors off. Skip or deprioritize.
- **YC blog** — that's essays.ycombinator.com, which is a personal blog platform. I think you mean Hacker News, which is what most people mean by "the YC thing."

* * *

### What to Send Them

**For journalists/bloggers:**

- 3-sentence pitch in the email subject + body — what it is, who it's for, the "built with Claude" hook.
- Link to GitHub.
- 2-3 screenshots (web UI, Telegram relay working, setup wizard).
- Offer to hop on a 15-minute call or provide a pre-configured test environment if they want to try it hands-on.
- You don't need to send a PDF cold — attach it only if they reply and ask for more.

**For the Show HN / subreddit posts:**

- Write it yourself, first-person, tell the story. "I built X because Y, here's how it works, here's what's different." The AI-assisted dev story is a hook, include it — "one person, \$100/month Claude plan, 201 commits."

* * *

### The PDF / Press Kit

One page, clean. Sections:

1.  **What it is** — one paragraph, plain English.
2.  **How it's different** — 3-4 bullets vs BlueBubbles/AirMessage.
3.  **How it was built** — the AI angle. "Built by one developer using Claude as a pair programmer, \$100/month Claude Pro plan, zero outside funding." This is genuinely interesting and newsworthy in 2025/26.
4.  **Screenshots** — web UI, Telegram relay, setup wizard.
5.  **Install** — `pipx install chatwire` — keep it short.
6.  **GitHub + contact info**.

Want me to draft the PDF, the Show HN post, or the email pitch template? Those are all different documents with different tones and I'd approach each one differently.

&nbsp;

&nbsp;

Practical answers:

**X/Twitter** — You don't *need* to be on it, but you should reserve the handle even if you never post. Takes 5 minutes, costs nothing, and prevents someone else from squatting `@chatwire` and causing confusion. You can put "not active here, find us on GitHub" in the bio. That's totally normal for open source projects.

**What you actually need instead** — a GitHub Discussions tab or a Discord. Selfhosted/dev communities live in Discord. BlueBubbles has one, AirMessage has one. If someone hits a wall during install, they want to ask a question somewhere with a fast turnaround. GitHub Issues works for bugs but feels heavy for "quick question." Pick one: Discord is easier to grow, GitHub Discussions keeps everything in one place.

**Mastodon** — worth a free account at fosstodon.org specifically. That's where the open source / selfhosted crowd is. Much lower volume than X but extremely targeted — exactly your audience. Posts there get picked up by r/selfhosted regulars.

**Landing page** — yes, do this, and GitHub Pages is the right move. You already have the repo. It's free, takes an hour, lives at `allenbina.github.io/chatwire` or you point a custom domain at it. Journalists and bloggers want something they can link to that isn't a raw GitHub repo. The README is great for developers but a landing page with a screenshot, one-liner description, and an install command converts way better for general audiences. There are simple static site generators (Astro, Jekyll) that work out of the box with GitHub Pages.

**Short version of what I'd actually do:**

1.  Reserve `@chatwire` on X, never log in again.
2.  Create a fosstodon.org account and post there occasionally.
3.  Set up GitHub Discussions or a Discord invite link.
4.  Build a GitHub Pages landing page — that's your "homepage" for all outreach.

The landing page should probably happen before you send any emails or post anywhere, so journalists have somewhere clean to point people. Want me to draft the copy for it?

&nbsp;

&nbsp;

Okay, profile is pretty bare — no bio, no website, no location, and the only pinned repo is a fork of someone else's keyboard project. Before we do anything else, here's what needs to change on the profile, then I'll build the landing page and write the press bio.

**GitHub profile cleanup — do these now, takes 10 minutes:**

- Bio: something like "Data engineer by day. Builder of keyboards, bridges, and homelab nonsense. Author of chatwire."
- Location: whatever city you're comfortable with
- Website: point at the chatwire landing page once it's live
- Pinned repos: unpin the corne fork, pin `chatwire` first, then `device_audits`, then maybe one or two homelab repos if they're public. The corne fork as your only pin is actively bad — looks like you barely use GitHub.
- Create an `allenbina/allenbina` profile README — this is the special repo that shows text on your profile page. I'll draft that below too.

Now let me build everything:

Chatwire landing page — dark utilitarian aesthetic, GitHub Pages ready

Chatwire landing page — dark utilitarian aesthetic, GitHub Pages ready

Now the press bio and GitHub profile README:

Created a file, read a file

Created a file, read a file

Two files — the landing page and the press/profile doc.

**Landing page** — dark terminal aesthetic, nothing generic about it. Has the hero with install command + copy button, feature grid, comparison table against BlueBubbles and AirMessage, the story section with your stats (201 commits, \$100/month, 0 bytes sent), step-by-step install, and a CTA. Drop `index.html` into a `docs/` folder in the chatwire repo and enable GitHub Pages from that folder — live in about 2 minutes.

**Press doc** has three things:

- Short bio (one paragraph, for podcast intros / press bylines)
- Long bio (for feature articles)
- Key facts bulleted (for journalists who just want the quick reference)
- GitHub profile README you can drop into the `allenbina/allenbina` repo

**A few things to add before this goes anywhere:**

- Your email address in the press contact section — right now it just has the GitHub Issues link
- Screenshots: the comparison table has a placeholder where screenshots of the web UI would be really effective — add them to the `assets/` folder in the repo and link them in the landing page
- The "20 years data/platform engineering, California" — correct me if those details are off

**GitHub profile — the actual action items:**

1.  Create repo `allenbina/allenbina` (same name as your username), add the README from the press doc
2.  Go to profile settings: add the bio, location, and website URL
3.  Edit pinned repos: remove corne-j fork, add chatwire first

&nbsp;

&nbsp;

&nbsp;

### What to Send Them

**For journalists/bloggers:**

- 3-sentence pitch in the email subject + body — what it is, who it's for, the "built with Claude" hook.
- Link to GitHub.
- 2-3 screenshots (web UI, Telegram relay working, setup wizard).
- Offer to hop on a 15-minute call or provide a pre-configured test environment if they want to try it hands-on.
- You don't need to send a PDF cold — attach it only if they reply and ask for more.

**For the Show HN / subreddit posts:**

- Write it yourself, first-person, tell the story. "I built X because Y, here's how it works, here's what's different." The AI-assisted dev story is a hook, include it — "one person, \$100/month Claude plan, 201 commits."

&nbsp;

&nbsp;

&nbsp;

### The PDF / Press Kit

One page, clean. Sections:

1.  **What it is** — one paragraph, plain English.
2.  **How it's different** — 3-4 bullets vs BlueBubbles/AirMessage.
3.  **How it was built** — the AI angle. "Built by one developer using Claude as a pair programmer, \$100/month Claude Pro plan, zero outside funding." This is genuinely interesting and newsworthy in 2025/26.
4.  **Screenshots** — web UI, Telegram relay, setup wizard.
5.  **Install** — `pipx install chatwire` — keep it short.
6.  **GitHub + contact info**.

&nbsp;

&nbsp;

&nbsp;

&nbsp;