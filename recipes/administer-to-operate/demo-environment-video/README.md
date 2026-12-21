# Demo Environment Video

A Copilot Cowork skill that records a narrated, captioned demo video of your own demo environment: it prepares the demo data, captures real click-by-click screens in your browser, and renders a polished 1440p MP4.

## Business value

Turns hours of screen recording, editing and voiceover into one Cowork request. Solution engineers and partners get a repeatable, customer-ready demo video built only from real screens of their own environment, with click highlights, captions and an honest record of what was changed.

## Example

**Dynamics 365 Sales: A Seller's Day** (3:02) follows a seller from the Sales accelerator work list to the pipeline dashboard, asks the Sales Research Agent which deals are at risk, and updates an opportunity. Cowork set up the demo data, recorded the screens, and produced the video. Recorded in a demo environment with fictional data. Narrated with an AI voice.

![Title card of the example video "A seller's day" in Dynamics 365 Sales, showing the Sales accelerator work list and a Research Agent quick insight](screenshots/01-example-video-thumbnail.jpg "Thumbnail of the example video.")

## What it does

1. **Confirms the demo environment.** Opens your environment, checks on screen that it is the demo org and the demo account, and hands the tab back to you for any sign-in, MFA or consent.
2. **Prepares the data and reads it back.** Populates home screens and work lists, fills blank fields that dashboards need, and dry-runs every AI feature. Anything that fails is reported and left out, never mocked up.
3. **Captures real screens.** Full screen first, before and after every click, prompts typed partway and in full, then the loading state and the real answer.
4. **Writes and voices the script.** Every line is grounded in what is on screen, using a standard neural voice at natural speed.
5. **Renders and checks the video.** 2560×1440 with zooms that pull back to full screen, visible click highlights, burned-in captions, title and chapter cards, and masked avatars, emails and URLs. Every file is verified before delivery.
6. **Delivers the package.** MP4, SRT captions, a thumbnail, presenter notes, and a byte-checked ZIP. Optional extras are a silent cut for live talk-over and an offline click-through scene player.

![Sales accelerator work list with the filter panel open and the Activity type option highlighted, with a caption at the bottom](screenshots/02-sales-accelerator-work-list.png "Zoomed capture with a click highlight and caption, from the example video.")

## Prerequisites

- Copilot Cowork access, with the local browser connected to Cowork
- A demo or trial environment you are allowed to change (fictional data only), **never** a production or corporate org
- Your browser signed in to that demo environment with the demo account
- Install the `demo-environment-video` skill: drop the skill folder at `Documents/Cowork/skills/demo-environment-video/` in your OneDrive, or publish it as a Cowork plugin and turn it on under **+ > Customize**
- No Dynamics 365 plugin is required: the skill works through the browser. If you use a Dynamics 365 plugin, confirm it points at the same demo org

## Step-by-step

1. Install the skill from the `skill/` folder of this recipe (or use **Download skill package** on the recipe page), so the folder lands at `Documents/Cowork/skills/demo-environment-video/`.
2. In your browser, sign in to your demo environment with the demo account.
3. Start a new Cowork task and paste the prompt from `prompt.md`, filling in your environment URL, audience and 3–6 storyline beats. Name one "hero" record to follow through the story.
4. Answer any sign-in or approval prompts when Cowork hands you the browser tab.
5. If Cowork pauses and asks you to say "continue", do so; it resumes from its saved checklist.
6. Play the MP4 **inside the delivered ZIP**. A standalone upload can be altered in delivery.

A 3-minute video typically takes 30–90 minutes of Cowork time for setup, capture, narration and rendering.

## Expected output

A short report listing the delivered files, duration, voice, measured checks (loudness, frames, captions, ZIP byte match), every environment change with before and after values, and anything left out or unverified.

![Sales Research Agent quick insights cards with the Bakersfield Refinery risk highlighted](screenshots/03-research-agent-quick-insights.png "Real Research Agent answer, highlighted in the example video.")

![Opportunity form with a click ring on the Purchase process drop-down, open to show Individual, Committee and Unknown](screenshots/04-opportunity-update-click.png "On-camera opportunity update from the example video.")

## Status: beta

Version 1.0.0-beta. The workflow produced the example video against a live Dynamics 365 Sales demo environment, and the packaged skill passes its offline self-test. It has not yet been run in other people's environments. Cowork's built-in tool names and limits can change. Please report results or problems through the cookbook's GitHub issues.

## Skills used

OOTB: —

Plugin actions: none required. The skill drives your signed-in browser and uses Cowork's built-in script runner, narration and file tools.

Custom: `demo-environment-video` — the installable artifact in `skill/`.

## License

Recipe content CC-BY-4.0 — see repo `LICENSE`. Skill scripts MIT — see `skill/LICENSE`.

Cowork Cookbook is an independent community project by Sean Galliher. It is not an official Microsoft product.

Microsoft 365 Copilot, Cowork and Dynamics 365 are trademarks of Microsoft Corporation.
