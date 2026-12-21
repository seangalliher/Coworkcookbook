# cookbook-recipe-submit — a Copilot Cowork skill

Share what you built in Copilot Cowork with everyone on the **Cowork Cookbook**
(coworkcookbook.com). Just ask Cowork, for example:

> "Submit what we just did to the Cowork Cookbook as a recipe."

Cowork turns your task, prompt or custom skill into a complete cookbook recipe
(`recipe.yaml`, `prompt.md`, `README.md`, screenshots, `VERIFICATION.md` when it changes data,
and your `skill/` folder if there is one), checks it against the cookbook's schema, scrubs it
for personal, customer and tenant data, shows you a preview, and — once you approve — files it
as a **"Recipe request" GitHub issue** on github.com/seangalliher/Coworkcookbook through your
own signed-in browser. You get the issue link back, plus a ZIP of the recipe.

**Status: beta (1.0.0-beta, updated 2026-12-19).** The scripts pass an offline self-test and
validate a real cookbook recipe, and the first live submission succeeded (issue #5,
2026-12-19); the browser submission follows the live GitHub form (five fields plus a Data
safety checkbox), which GitHub or the cookbook can change. Feedback welcome via the cookbook's GitHub issues.

## Requirements
- **Microsoft 365 Copilot Cowork** with personal skills enabled and your **local browser
  connected to Cowork**. Cowork's browser tab uses that browser profile's sign-ins.
- A **GitHub account**. If you are not signed in, Cowork hands the tab to you to sign in; it
  never asks for or types your password.
- Python 3 in Cowork (standard library only; nothing to install).

## Install it in your own Cowork
1. Download `cookbook-recipe-submit-1.0.0-beta.zip` and extract it. You get a folder named
   `cookbook-recipe-submit` with `SKILL.md`, `scripts/`, `references/` and `tests/`.
2. Add it as a personal skill. Depending on your Cowork client, one of these routes applies:
   - **Customize → Skills → Upload skill** (if your client offers it), choosing the ZIP or folder; or
   - copy the `cookbook-recipe-submit` folder into your Cowork skills folder in OneDrive
     (`Documents/Cowork/skills/cookbook-recipe-submit/`), keeping the folder name; or
   - attach the ZIP in a Cowork chat and say: *"Install this skill as a personal skill named
     cookbook-recipe-submit."*
3. Start a new conversation and say *"show my skills"* to confirm it is listed.

## What it will and won't do
- **Will** ask before publishing: you see the exact issue title, fields and attachments first.
- **Will** block secrets (keys, tokens, passwords, connection strings) outright, and flag
  e-mails, phone numbers, tenant IDs, org URLs, internal markers and names for you to remove
  or confirm. It also looks at every screenshot for visible account or tenant details.
- **Will** mark submissions `status: draft`; the maintainer reviews and verifies recipes.
- **Won't** open pull requests or push to the repo itself, file security problems publicly,
  or invent screenshots or results.
- File uploads: Cowork's browser cannot attach files itself, so it asks you to drag the recipe
  ZIP and screenshots into the issue's Goal box. If the browser isn't available, you get the
  ZIP, a ready-to-paste `issue-manual.md` and a prefilled link to submit it yourself. With no
  GitHub account you can upload the same ZIP at https://coworkcookbook.com/submit instead.

Everything you submit is public, under CC-BY-4.0 (content) and MIT (code), as the cookbook's
contribution terms state.

## Files
- `SKILL.md` — the instructions Cowork follows
- `references/recipe-format.md` — the recipe schema, taxonomy and README pattern
- `references/submit-and-scrub.md` — privacy scrub rules, form fields, browser steps, fallback
- `scripts/validate_recipe.py` — schema and content validator (stdlib only)
- `scripts/scrub_recipe.py` — privacy and secrets scan
- `scripts/build_submission.py` — builds the issue text, prefilled link and recipe ZIP
- `scripts/recipe_yaml.py` — small YAML reader used by the scripts
- `tests/selftest.py` — offline self-test: `python tests/selftest.py [recipe-folder]`

## License
Instructions and docs: CC BY 4.0. Scripts and tests: MIT. © 2026 Sean Galliher. See `LICENSE`.

Cowork Cookbook is an independent community project by Sean Galliher. It is not an official Microsoft product.

Microsoft 365 Copilot, Cowork and Dynamics 365 are trademarks
of Microsoft Corporation.
