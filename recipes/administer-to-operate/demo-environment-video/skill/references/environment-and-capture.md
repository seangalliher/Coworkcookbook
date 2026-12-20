# Intake, environment identity and data preparation

## 1. Intake (ask once, default the rest)
| Item | Default if not given |
|---|---|
| Environment URL (the demo org/tenant or web app) | none: ask; it is the one thing you can't guess |
| Storyline beats (3-6), the product areas to show | propose beats from what the environment contains, then confirm |
| Audience | customers (polished, no internal notes); "internal SEs" allows a how-to tone |
| Length | about 3 minutes (2.5-3.5); about 2.6-3 spoken words per second |
| Voice | `en-US-EmmaMultilingualNeural` (female); `en-US-AndrewMultilingualNeural` (male); keep one voice per series |
| Output | narrated MP4 + SRT + thumbnail + presenter notes, always in a stored ZIP. Options: silent MP4 for live talk-over; click-through scene player ZIP |
| Look | default dark-blue stage; or the user's deck: a slide image (PNG/JPG) becomes the card background (`theme.json` `card_background`) |

Ask one question only when the environment URL is missing. Write the answers into `STATE.md`.

## 2. Environment identity first (before ANY write)
1. Open the URL with `simple_browser-browser_actions` `create_tab` (alone), then `get_screenshot`.
2. Confirm on screen: the org/environment name (Settings > About, the environment picker, or the
   app header) matches the DEMO environment the user named, and the signed-in account is the demo
   account (avatar menu). Record both in `STATE.md`, then mask them in the video.
3. Cowork connectors (e.g. a Dynamics 365 Sales or Dataverse connector) may point at a corporate or
   production org. Before using any connector for a write, call its "get environment" / "list
   environments" read and confirm it is the same demo org. If it isn't, or you can't tell, do the
   work in the browser instead. Never write to an org you have not identified as the demo org.
4. Sign-in page, MFA prompt, consent dialog or "pick an account": hand the tab to the user with
   `request_browser_interaction` (reason_type `two_factor_auth`/`security_verification`/`other`)
   or `request_user_form_fill` (login). Never type credentials, never ask for them in chat.
5. Approval cards (write confirmations, sensitive-action prompts) are the user's: never approve
   one on their behalf and never try to bypass one.

## 3. Prepare data, then read it back
Empty home screens make poor demos. Prepare the minimum that makes each beat real:
- Work lists / queues populated (e.g. Dynamics 365 Sales accelerator only lists items created by
  sequences connected to records: create or activate a sequence, connect a few records).
- Blank fields that dashboards and charts depend on (estimated close dates, probabilities, owners).
- A hero record with a believable history (notes, activities) for the on-camera update.
Rules:
- Realistic but fictional data; mark descriptions "(demo)" where it doesn't show on camera.
- No outbound email, Teams message, invite or notification to real people. No deletes. No changes to
  security roles or org settings unless the user explicitly asked.
- After every change, read it back (Web API GET such as `/api/data/v9.2/<entityset>?$select=...`
  opened in the tab, a list view, or a screenshot) and log it in `STATE.md` under "Changes made".

## 4. Dry-run every AI / agent feature before recording
Run each Copilot / agent prompt once, off camera. If it errors (expired data connection, missing
licence, feature not enabled, throttling): capture the error text, tell the user the cause and the
admin fix if known (e.g. "data source connection expired: Power Platform admin center >
Connections"), and leave the feature out of the video. Never mock, retype or "reconstruct" an
agent answer; only real, captured output goes on screen.

## 5. Hero record and story
Pick ONE record that threads through the beats (the work-list item you open, the deal the agent
discusses, the record you update). Plan the on-camera update (field, value, save, visible result)
and confirm it's allowed in the environment. Avoid "(sample)" records when better data exists.


# Capturing real sequential states

## Browser budget and habits (hard-won)
- In observed use the local browser tolerates about **20 failed actions per user turn**, shared
  with sub-agents and tool scripts. This is observed behavior, not a documented limit, and it may
  change. Treat every retry as costly. When browser actions start failing across the board, stop,
  save `STATE.md`, and tell the user to send any message (e.g. "continue") to resume: in observed
  use the budget resets on a new user message.
- Read the DOM (`get_dom`) before acting on a page; click by `node_id` from the current DOM, and
  re-read after anything re-renders (stale node ids fail).
- At most 8 actions per call. `navigate_to`, `create_tab`, `select_tab` and user-help actions
  are always alone in their call.
- Things that fail: screenshot while a text input has focus ("sensitive field redaction") — press
  Tab or click a neutral area first; `dom_click` on hidden checkbox inputs — click the row by
  coordinates; triple_click (unsupported); paste shortcuts (use `type`/`dom_type`).
- After 2 failures on the same control, switch approach (coordinates vs node, keyboard, a
  different view, the Web API for reads). Never loop.

## br.py — single-attempt step runner (core-RunScript)
Copy `scripts/br.py` to `.aether/scripts/br.py`, then call **core-RunScript** with
`path=".aether/scripts/br.py"` and args (full schema in the file's docstring):
```json
{"out": "working/<slug>/notes", "title": "Capture the work list",
 "steps": [
  {"do": [{"action": "get_dom"}], "save": "w00"},
  {"find": {"filter": "aria-label=\"Filter\""}, "required": true},
  {"do": [{"action": "get_screenshot"}], "save": "w01_full", "shot_to": "working/<slug>/captures/w01_full.webp"},
  {"do": [{"action": "dom_click", "node_id": "{filter}"}, {"action": "wait", "seconds": 1},
          {"action": "get_screenshot"}], "save": "w02_filter", "shot_to": "working/<slug>/captures/w02_filter.webp"}]}
```
It stops at the first error (one failure counted), saves DOM text for proof, and returns found ids.
(For scrolling captures of public pages, stitch several screenshots taken while scrolling, or
zoom the browser out so the content fits one capture; a separate promo-video skill, if you have
one, may also help. In a demo environment, br.py is the tool.)

## What to capture (1024x768 screenshots, named in order)
For every beat:
1. **Full screen before any zoom** (the viewer needs the whole product first).
2. **Before and after each click** — the menu open, the option chosen, the result.
3. **Typing in steps** — 2-3 partial frames (`..._type1/2/3`), so text appears to be typed.
4. **Submit → loading → real answer** for AI features (spinner/"working" frame, then the answer;
   scroll captures if the answer is long).
5. The on-camera update: field before, typed value, saving, saved confirmation, the downstream
   change (e.g. the work list count dropping).
Note in `STATE.md` the source-pixel coordinates of each control you clicked (from the DOM bounds
or the screenshot) — they become the click rings in `shots.json`.

## Resume pattern
`STATE.md` (created by `new_project.py` from `assets/templates.json`) holds the identity checks, the plan, every
environment change with its read-back, capture names, and a numbered resume checklist. Update it
after each step. On "continue": read it, re-select the tab (or reopen the URL), screenshot, and
carry on from the first unchecked item.
