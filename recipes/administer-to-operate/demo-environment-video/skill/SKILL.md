---
name: demo-environment-video
description: |
  Makes a polished demo video of the user's own demo environment (Dynamics 365, Power Platform, Copilot, any web app) with Cowork: verifies the demo org, prepares and reads back demo data, captures real click-by-click screens in the signed-in browser, and renders a 1440p MP4 with zooms, click highlights, AI voiceover and captions, plus SRT, thumbnail, notes, a verified ZIP and an optional click-through player. Use when asked to "record a demo video of my environment", "narrated walkthrough of my Dynamics 365 sandbox", "demo video with captions and click highlights" or "click-through video of my demo". Do NOT use for promo videos of public sites with no demo environment (use a separate promo-video skill, if you have one), slide decks (pptx), or editing an uploaded video.
license: CC-BY-4.0 for the instructions and docs; MIT for the scripts, templates and tests. See LICENSE.
compatibility: Microsoft 365 Copilot Cowork with the local browser (simple_browser) signed in to a demo environment, core-RunScript, host-PodcastGenerate and host-CopyArtifact. Python 3 with Pillow, NumPy and SciPy; ffmpeg; Node.js and a headless Chromium for the optional player test.
metadata:
  category: communication
  icon: VideoClip
  version: "1.0.0-beta"
  author: Sean Galliher
  updated: "2026-12-19"
---

# Demo environment video

## Overview
Turns a storyline in the user's **own demo environment** into a customer-ready video built only
from real, captured screens. Deliverables (in `working/<slug>/deliver/`, published to `output/`):

| File | What it is |
|---|---|
| `<Title> (1440p).mp4` | 2560x1440, 30 fps, H.264 + AAC, -14 LUFS, burned-in captions |
| `<Title> - Captions.srt` | Same captions as the burned-in ones |
| `<Title> - Thumbnail.jpg` | 1280x720 from real (masked) screens |
| `<Title> - Presenter Notes.md` | Chapters, talking points, what's real, environment changes |
| `<Title> - Video package.zip` | **Stored ZIP of all of the above, byte-checked: the copy to play** |
| Optional | Silent MP4 for live talk-over; `<Title> - Scene player.zip` (offline click-through) |

## When to Use
- "Record a demo video of my environment / sandbox / demo org."
- "Narrated walkthrough of my Dynamics 365 (or Power Apps, Copilot) demo."
- "Demo video with captions and click highlights", "click-through video presentation of my demo".
- A colleague shares this skill and wants the same for their own demo tenant.

## When NOT to Use
- A promo or explainer of a public website or concept with no demo environment: use a separate
  promo-video skill, if you have one (this skill needs a signed-in demo environment).
- Slide decks (pptx), still images or posters (image-operations), audio only (host-PodcastGenerate).
- Trimming or re-editing a video the user uploads, or live screen recording: not supported; say so.

## Quick Start
```text
User: "Record a 3-minute narrated demo video of my Dynamics 365 Sales sandbox: work list,
       pipeline dashboard, then update one opportunity. Customer audience."
1. Intake + new_project.py -> P/STATE.md, script.json, shots.json, masks.json
2. Browser: confirm demo org + demo account -> prepare data (read back) -> dry-run AI features
3. br.py captures: full screen, before/after clicks, typing frames, real answers
4. script.json -> host-PodcastGenerate -> audio.py master -> captions_split.py
5. shots.json + masks.json -> film.py --sheet/--stills (look) -> --render
6. video.py mux -> verify.py PASS -> film.py --thumbnail -> notes -> package.py zip + check -> CopyArtifact
```

## Tools
| Tool | Used for |
|---|---|
| simple_browser-browser_actions | The signed-in demo environment: identity check, data prep, captures |
| core-RunScript | `scripts/br.py` single-attempt step runs (DOM + screenshots saved to disk) |
| host-PodcastGenerate | Narration: `single_host`, standard neural voice, natural speed |
| host-CopyArtifact | Publish from `working/` to `output/` (`surface="output"`) |
| Connector reads (optional) | Only after confirming they point at the same demo org |
| Bash + Python, ffmpeg, node | The bundled scripts |

## Workflow
Set `SKILL` to this skill's folder (in Cowork: `/mnt/user-config/skills/demo-environment-video`),
work in `P = working/<slug>/`, and keep `P/STATE.md` current so "continue" resumes cleanly.

1. **Intake** ([references/environment-and-capture.md](references/environment-and-capture.md)):
   environment URL, storyline beats, audience, length (default ~3 min), voice (default
   `en-US-EmmaMultilingualNeural`), outputs, optional deck slide for the theme. Ask one question only
   if the URL is missing. `python3 $SKILL/scripts/new_project.py P --title "<Title>" --env-url <url> --window-title "<Product>  ·  Demo environment"`.
2. **Identity first**: open the URL, confirm on screen the DEMO org and demo account; never write
   through a connector bound to a corporate/production org. Sign-in, MFA or consent →
   `request_browser_interaction` / `request_user_form_fill`. Never approve a write card for the user.
3. **Prepare data** with read-back: populate work lists/home screens, fill blank fields that
   dashboards need, realistic fictional data, no outbound messages, no deletes. **Dry-run every
   AI/agent feature**; if it errors, report the cause and leave it out — never fake agent output.
4. **Hero record**: one record threads the story; plan the on-camera update.
5. **Capture** ([references/environment-and-capture.md](references/environment-and-capture.md)) with `scripts/br.py`: full screen
   first, before/after every click, partial typing frames, submit → loading → real answer.
   Treat failed browser actions as budgeted per turn (about 20 in observed use; this is observed
   behavior, not a documented limit, and may change): read DOM first, ≤8 actions per call, no
   auto-retry, switch approach after 2 failures; if browser actions start failing across the board,
   save STATE.md and ask the user to say "continue".
6. **Script and voice** ([references/production.md](references/production.md)):
   one sentence per turn, every claim on screen; host-PodcastGenerate (never sped up); `audio.py`
   decode → voice → align → pace → master (-14 LUFS, TP ≤ -1.5 dBTP); optional `mix.py music` + `mix.py mix`;
   `captions_split.py` (≤2 lines × 42 chars, SRT + burned-in cues).
7. **Film** ([references/production.md](references/production.md)): write `shots.json` (full → zoom →
   full, cursor glide, amber click rings at real controls, highlights, chapter panel, cards),
   `masks.json` (avatars, emails, URLs, tenant names, diagnostics, internal notes), optional deck
   theme; `film.py --sheet` and `--stills`, VIEW them, fix, then `--render` in the background.
8. **Verify** ([references/production.md](references/production.md)): `video.py mux`, `verify.py` PASS,
   full decode, view sampled frames from the MP4 (zooms, click rings, masks). Fix before delivering.
9. **Deliver**: thumbnail, presenter notes (with the AI-voice disclosure line), `package.py zip` (stored) + `package.py check` PASS,
   host-CopyArtifact each file (`ok: true`); optional `player.py` + `player_check.cjs` PASS + ZIP.

## Output Format
Reply with a short summary: delivered files (exact names; say to play the copy inside the ZIP),
duration and voice, measured checks (verify, LUFS / true peak, PSNR min, frames, captions, ZIP
byte match), environment changes made and how they were verified, and anything left out or unverified.

## Guardrails
- Demo environment only: verify the org and account before any write; never write to a
  corporate/production org; no outbound email/messages, no deletes, no security/admin changes unless asked.
- Never type or request credentials; hand sign-in/MFA/consent to the user. Never approve cards for them.
- Never fabricate: every on-screen and spoken claim is grounded in a captured screen from this
  environment; if it wasn't captured, it isn't in the video. Only real captured states on screen. Never fake, retype or reconstruct AI/agent output, and never
  claim a skill or agent ran, a booking/approval/invoice happened, or one session did everything
  unless it was captured. Label time compression ("Waiting time shortened").
- Mask personal and tenant information in every capture at every zoom; fictional data only.
- Music only if synthesized in code (`mix.py music`) or licensed by the user; voice at natural speed.
- Disclose the synthetic narration in every narrated video: keep film.py's "Narrated with an AI voice"
  line on the end card (on by default; `shots.json` `"ai_voice_disclosure"`), and put the same line in
  the presenter notes and in any posting description you draft. Turn it off only for a silent
  talk-over render with no AI voice.
- Never deliver a file that failed verify; always ship the byte-checked stored ZIP.
- Report environment changes and anything unverified; distinguish verified results from intent.
- Build in `working/`; publish with host-CopyArtifact; don't pip install.

## Files
- `scripts/`: `film.py` (renderer, stills, contact sheet, thumbnail), `br.py` (browser steps),
  `audio.py`, `captions.py`, `captions_split.py` (SRT + cues; `--from-srt`), `mix.py` (music bed +
  mix), `video.py`, `verify.py`, `package.py` (stored ZIP + byte check), `player.py` +
  `player_check.cjs` (scene player + headless test), `new_project.py`.
- `assets/`: `templates.json` (STATE, presenter notes with the AI-voice line, script, shots, masks, theme; fictional Contoso), `player-template.html`.
- `references/`: `environment-and-capture.md`, `production.md` (film spec, narration, delivery, troubleshooting).
- `tests/selftest.py`: offline end-to-end test: `python3 $SKILL/tests/selftest.py --out working/dev-selftest`.
