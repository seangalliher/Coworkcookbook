# Privacy scrub and GitHub submission details

## 1. Privacy and safety scrub (before anything leaves Cowork)

Run `python scripts/scrub_recipe.py <recipe-folder> --allow "<author name>" <author-handle> --deny <terms...>`.
Pass under `--deny` every name you noticed while gathering the recipe that must not be
published: people other than the author, customer and partner names, the person's company or
tenant name, environment or org names, project code names.

| Severity | Kinds | What to do |
|---|---|---|
| BLOCK | private keys, GitHub/AWS/Slack/OpenAI/Google keys, JWT or bearer tokens, SAS or storage keys, connection strings, password or secret assignments | Remove. Never waivable, even if the person says it is fake. Tell them to rotate a real one. |
| REVIEW | e-mail, phone, GUID or tenant ID, org or tenant URLs (*.dynamics.com, *.sharepoint.com, *.onmicrosoft.com, powerapps, powerbi, azurewebsites, dev.azure.com, Teams or OneDrive links ...), IP addresses, internal markers (`Confidential`, `Internal only`, `NDA`, `pre-release` ...), user paths, named terms, image metadata, unscannable binaries | Replace with a neutral placeholder (`<your org URL>`, `Contoso`, `user@example.com`) or remove; keep it only when the person explicitly confirms it is meant to be public (for example their own public GitHub handle). |

Text that only documents a marker is not a finding: in markdown, the internal-marker and
user-path rules skip fenced code blocks and inline `code`, and in any file they skip a line
marked `scrub: ignore-line` or a region between `scrub: ignore-begin` and `scrub: ignore-end`
(the scanner's own rule table uses this). The result counts these skips under `suppressed`;
look at them. Secrets are never skipped: BLOCK rules (and the other REVIEW rules) scan code
and marked lines too. Never add an ignore marker to hide something real.

Also check by reading, because no regex finds them: personal names other than the author,
customer names, internal project names, ticket numbers, real record values (amounts, IDs) in
prompts and README text.

**Screenshots:** open every image listed under `images_to_view` with the `view` tool and look
for account names, avatars and initials, e-mail addresses, tenant or org names and URLs in
the address bar, customer or employee data, notifications, chat previews, and browser tabs.
If one shows anything, tell the person what and where; they can replace the screenshot, or
you can crop or blur it with Python (Pillow, if available) and view it again. Re-save images
to strip EXIF/metadata when flagged. Record each finding and its resolution for the result.

Re-run the scan until it is clean or every remaining REVIEW item is confirmed by the person.
Remind them once: the issue, its attachments and the recipe become **public**, under
CC-BY-4.0 (content) and MIT (code).

## 2. The issue form (Recipe request)

URL: https://github.com/seangalliher/Coworkcookbook/issues/new?template=recipe-request.yml
Needs a signed-in GitHub account.

| Field | Required | Value from `issue-fields.json` |
|---|---|---|
| Title | yes | `title` - prefilled with `[Recipe request] `; select all and replace the whole value (typing appends to the prefix) |
| Business process * | yes | `business_process` (text input), e.g. `source-to-pay/invoice-validation` |
| Cowork plugin * | yes | `cowork_plugin` (text input), e.g. `dynamics-365-erp` or `none` |
| Goal * | yes | `goal` (markdown textarea); attachments are added in this box ("Paste, drop, or click to add files") and appear as links at the end of the text |
| Inputs / outputs * | yes | `inputs_outputs` (markdown textarea, "What data does the recipe consume? What artifact does it produce?"); Create fails with "Field can not be empty" if left blank |
| Data safety | tick one | `data_safety` - exactly one of the two checkboxes, matching `mutates_data`: "This recipe would CREATE or MODIFY data in Dynamics 365 (we will require a VERIFICATION.md)" (true) or "This recipe is READ-ONLY (reports, validations, summaries)" (false) |

That is five fields plus the Data safety checkbox group (verified on the live form,
2026-12-19). Inputs / outputs and Data safety sit below the fold: the first DOM read may not
list them.

Other templates exist (Recipe broken, Taxonomy update) - not for submissions. A security
problem in the cookbook goes through the repo's **private security reporting** (Security tab,
"Report a vulnerability"), never a public issue.

Size limits: one browser field fill takes at most 10,000 bytes, so `goal` is pre-sized to
<= 9,500 bytes; files that do not fit are named as "in the attached ZIP". GitHub caps issue
bodies at 65,536 characters (`issue-goal-full.md` stays under 65,000). GitHub attachments:
images up to 10 MB, ZIP files up to 25 MB.

## 3. Browser steps (simple_browser-browser_actions)

Rules: one `create_tab` / `navigate_to` / `upload_attachment` / `request_*` action per call;
read the DOM before every action and use the node ids it gives; never guess. In practice the
browser tolerates about 20 failed actions per turn (observed, not documented): after two
failures on the same step, stop and fall back to manual submission instead of retrying.

1. `create_tab` the form URL (alone).
2. `get_dom`. If the page shows "Sign in" or redirected to github.com/login: call
   `request_user_form_fill` (reason_type `login`) or `request_browser_interaction`
   (`two_factor_auth` for MFA) on that tab, naming GitHub. Never ask for or type credentials.
   After the hand-back, `get_dom` again. If you see "404" or the template chooser, open
   `.../issues/new/choose` and pick "Recipe request".
3. Find every field first: `dom_scroll` down (for example `scroll_y` 1500) and `get_dom`
   again until the DOM lists all of Title, Business process, Cowork plugin, Goal,
   Inputs / outputs and both Data safety checkboxes. If a label differs from §2, follow the
   live form and say so.
4. Fill, verifying each with `get_dom` afterwards:
   - Title: the field is prefilled with `[Recipe request] ` and `dom_type` APPENDS to it (the
     first live run produced "[Recipe request] [Recipe request] ..."). So `dom_click` the
     title field, `dom_keypress` ["Control","a"], `dom_keypress` ["Delete"], then `dom_type`
     the full `title`. Read the value back; it must start with exactly one `[Recipe request] `.
   - Business process and Cowork plugin: `dom_type` into the text inputs whose labels match.
   - Goal: `dom_type` the `goal` text into the Goal textarea (one call, <= 9,500 bytes).
     Do not use `type` for the Goal: GitHub's editor auto-continues lists on Enter.
   - Inputs / outputs: `dom_type` the `inputs_outputs` text into that textarea (one call).
   - Data safety: `dom_click` exactly one checkbox, the one matching `data_safety`; read
     back that it is checked and the other is not.
5. Attachments: the browser tool cannot upload files. Tell the person where the ZIP and
   screenshots are (`output/`), and that they first save them to their computer, then call
   `upload_attachment` (reason_type `document`) on the tab with the instruction: "Drag
   `<zip>` and the screenshots into the Goal box, wait until each shows as a link, then hand
   back." Afterwards `get_dom`: the uploaded files appear as markdown links at the end of the
   Goal text. Confirm the ZIP's link is there (a `https://github.com/user-attachments/files/...`
   link named after the ZIP), screenshots show as image links, and no "Uploading" text
   remains. If the person skips the upload, the issue still works: say so in the preview and
   in the Goal ("files to follow").
6. Final check: scroll through the form, `get_dom` and `get_screenshot`; confirm every
   required field (Title, Business process, Cowork plugin, Goal, Inputs / outputs) is filled
   and matches the approved preview, the title has a single prefix, exactly one Data safety
   box is ticked, and the Goal holds the ZIP link.
7. Click **Create** (`dom_click`) with intention category `form_submit_with_pii` and a reason
   like "Publish your recipe as a public GitHub issue on the Cowork Cookbook". Only after the
   person approved the preview in chat.
8. `get_dom`; the tab URL is `https://github.com/seangalliher/Coworkcookbook/issues/<number>`.
   Report the URL and number. If the URL did not change, read the page for a form error, fix
   that one field, and ask before clicking Create again (never create a duplicate: first check
   the repo's issue list for your title).

## 4. Manual fallback (no browser, the person declines, or steps fail)

Deliver from `build_submission.py`: the recipe ZIP, `issue-manual.md` (step list + all field
values, the Data safety choice, the full Goal text and the Inputs / outputs text) and `prefill-url.txt` (form URL with the title; the body is added
only when the URL stays under 8,000 characters - GitHub issue forms may ignore `body`, so the
Goal text in `issue-manual.md` is the source of truth). Tell the person to open the link,
fill the five fields, tick the one Data safety box, drag in the ZIP and screenshots, and click
Create.

**No GitHub account, or no browser?** The recipe ZIP can also be uploaded at
https://coworkcookbook.com/submit ("Upload a recipe package", optionally with a name and GitHub
handle). The site re-validates it, saves it as a draft whatever `status` it says, scans for
secrets and personal data, and a bot opens a draft pull request for the maintainer. The
person presses "Check my recipe", then "Submit for review", and gets the pull request link.
