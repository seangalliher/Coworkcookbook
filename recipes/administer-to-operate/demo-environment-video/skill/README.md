# demo-environment-video — a Copilot Cowork skill

Make a polished, narrated demo video of **your own demo environment** (Dynamics 365, Power
Platform, Copilot, or any web app) just by asking Cowork, for example:

> "Record a 3-minute narrated demo video of my Dynamics 365 Sales sandbox: the work list, the
> pipeline dashboard, then update one opportunity. Customer audience."

Cowork checks it is in your demo org, prepares demo data (and reads it back), captures real
click-by-click screens in your signed-in browser, writes and voices a script grounded in those
screens, and renders a 1440p MP4 with zooms, click highlights and captions — plus SRT captions, a
thumbnail, presenter notes and a byte-verified ZIP. Optional: a silent MP4 for live talk-over and
an offline click-through scene player (open `index.html`, F = full-screen video). Every narrated
video says on its end card, in the presenter notes and in any posting text it drafts that it is
narrated with an AI voice.

**Status: beta (1.0.0-beta).** Proven end to end on one live Dynamics 365 Sales demo (the example
below). The offline self-test passes on synthetic screens, with one sharpness reading (PSNR)
slightly under its target on synthetic thin text. Feedback welcome via the cookbook's GitHub issues
(github.com/seangalliher/Coworkcookbook/issues).

## Example
*Dynamics 365 Sales: A Seller's Day* (3:02) was made with this skill's workflow in a Dynamics 365 Sales demo environment with fictional data. Screenshots and the full recipe are in the Cowork Cookbook: https://coworkcookbook.com/

## Requirements
- **Microsoft 365 Copilot Cowork** with personal skills enabled. This skill runs only in Cowork,
  with your local browser connected to it. It relies on Cowork's built-in browser, script-runner,
  narration and artifact tools; their names and limits can change, so a Cowork update may need a
  skill update.
- **A demo environment** you're allowed to change (a trial or demo tenant/org with fictional data),
  never a production or corporate org.
- **Your browser connected to Cowork** and **signed in to the demo environment** with the demo
  account (Cowork's browser tab uses that browser profile's sign-ins). If a sign-in or MFA prompt
  appears, Cowork hands the tab to you.
- About 30-90 minutes of Cowork time for a 3-minute video (capture, narration, render).

## Install it in your own Cowork
1. Download `demo-environment-video-1.0.0-beta.zip` and extract it. You get a folder named
   `demo-environment-video` containing `SKILL.md`, `scripts/`, `references/`, `assets/` and `tests/`.
2. Add it as a personal skill. Depending on your Cowork client, one of these routes will apply:
   - **Cowork Skills settings / Customize → Skills → Upload skill** (if your client offers it), and
     choose the ZIP or the extracted folder; or
   - copy the `demo-environment-video` folder into your Cowork skills folder in OneDrive
     (`.../Cowork/skills/demo-environment-video/`, next to your other skills), keeping the folder name; or
   - attach the ZIP in a Cowork chat and say: *"Install this skill as a personal skill named
     demo-environment-video."*
3. Start a new conversation and say: *"Record a demo video of my environment"*. Cowork should
   pick up the skill (ask *"show my skills"* to confirm it is listed).

## Tips
- Tell Cowork the story in 3-6 beats and the one "hero" record to follow.
- To match your deck, attach a slide image and say "use this slide as the card background".
- Default voice is `en-US-EmmaMultilingualNeural`; ask for `en-US-AndrewMultilingualNeural` for a male voice.
- In practice the browser tolerates about 20 failed actions per turn (observed behavior, not a
  documented limit). If Cowork pauses and asks you to say "continue", just do — it resumes from
  its `STATE.md` checklist.
- Always play the MP4 **inside the delivered ZIP** (standalone uploads can be altered in delivery).

## What it will and won't do
- Works only in the demo org you confirm; no outbound emails or messages, no deletes.
- Never fakes AI or agent output: a feature that errors is reported and left out.
- Masks avatars, emails, URLs and tenant names; labels shortened waiting time.
- Discloses the AI voice on the end card ("Narrated with an AI voice"), in the presenter notes and
  in any posting description.

## Check the toolchain (optional)
```bash
python3 /mnt/user-config/skills/demo-environment-video/tests/selftest.py --out working/dev-selftest --quick
```

## License
Instructions and docs: CC BY 4.0. Scripts, templates and tests: MIT. © 2026 Sean Galliher.
See `LICENSE`.

Cowork Cookbook is an independent community project by Sean Galliher. It is not an official Microsoft product.

Microsoft 365 Copilot, Cowork and Dynamics 365 are trademarks of
Microsoft Corporation.
