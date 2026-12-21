---
name: cookbook-recipe-submit
description: |
  Turns a Copilot Cowork task, prompt or custom skill into a Cowork Cookbook recipe (coworkcookbook.com) and submits it as a public "Recipe request" GitHub issue through the person's own signed-in browser: builds recipe.yaml, prompt.md, README and screenshots, validates them against the cookbook schema, scrubs personal and tenant data, shows a preview for approval, then files the issue. Use when asked to "submit this to the Cowork Cookbook", "share this recipe on coworkcookbook.com", "turn this into a cookbook recipe" or "file a recipe request". Do NOT use for reporting a broken recipe or a taxonomy change (use the repo's other issue templates), security problems (private reporting only), or opening pull requests.
license: CC-BY-4.0 for the instructions and docs; MIT for the scripts and tests. See LICENSE.
compatibility: Microsoft 365 Copilot Cowork with the local browser (simple_browser) connected and signed in to GitHub, plus host-CopyArtifact. Python 3 standard library only.
metadata:
  category: productivity
  icon: BookAdd
  version: "1.0.2-beta"
  author: Sean Galliher
  updated: "2026-12-20"
---
# Submit a recipe to the Cowork Cookbook

Package what the person built in Cowork as a cookbook recipe and file it as a **public GitHub
issue** on github.com/seangalliher/Coworkcookbook using the "Recipe request" form (Route A).
v1 recipes are curated by the maintainer, so the issue is the submission: **never open a pull
request or push to the repo.**

`<skill-dir>` below is the folder holding this SKILL.md (usually
`/mnt/user-config/skills/cookbook-recipe-submit`). Details live in
[references/recipe-format.md](references/recipe-format.md) (schema, taxonomy, README pattern)
and [references/submit-and-scrub.md](references/submit-and-scrub.md) (scrub rules, form
fields, browser steps, manual fallback).

## When to Use
- "Submit this to the Cowork Cookbook" / "share this as a recipe on coworkcookbook.com"
- "Turn this prompt (or my skill) into a cookbook recipe and send it in"
- "File a recipe request for what we just did"

## When NOT to Use
- A recipe that is broken, or a taxonomy change: point to the repo's "Recipe broken" or
  "Taxonomy update" issue templates.
- A security issue in the cookbook: private security reporting only, never a public issue.
- Opening a pull request, editing the repo, or publishing a skill to the Cowork skill store.

## Workflow

1. **Intake.** From the current task, the person's description or attachments, collect: the
   prompt, what it produces, plugin used, process area, whether it creates, updates, sends or
   deletes anything (`mutates_data`), any custom skill folder, screenshots or a YouTube link,
   and the author's GitHub handle and display name. Ask only for what you cannot find
   (usually the GitHub handle), in one question. Who wrote the prompt decides `generated_by`
   (`copilot` if Cowork drafted it, `human` if the person did).
2. **Pick the process tag.** Open the raw taxonomy in the browser
   (`https://raw.githubusercontent.com/seangalliher/Coworkcookbook/main/taxonomy/business-processes.yaml`)
   and choose the most specific node that truly fits; if unsure, use one of the 16 top-level
   areas. Choose a permanent kebab-case slug.
3. **Build the recipe** in `working/cookbook-recipe/<slug>/` following recipe-format.md:
   `recipe.yaml` (`status: draft`, `reviewed_by: seangalliher`, `license: CC-BY-4.0`,
   `version: "1.0.0"`, today's `created`), `prompt.md` (generalized with `<placeholders>`),
   `README.md` in the cookbook's section pattern, `screenshots/` (lowercase numbered names,
   descriptive alt text on every image), `VERIFICATION.md` when `mutates_data: true`, and
   `skill/` (copied as-is, plus an MIT/CC-BY-4.0 LICENSE if missing) for `prompt+skill`.
   Never invent results or screenshots; leave out what does not exist and say so.
4. **Validate:** `python <skill-dir>/scripts/validate_recipe.py working/cookbook-recipe/<slug> --submission`.
   Fix every ERROR and re-run until it passes (at most 3 rounds, then report what remains).
5. **Scrub** (submit-and-scrub.md §1):
   `python <skill-dir>/scripts/scrub_recipe.py working/cookbook-recipe/<slug> --allow "<author name>" <handle> --deny <names you saw>`,
   then open **every** screenshot with the `view` tool. BLOCK findings (secrets) must be
   removed, never waived. Each REVIEW finding is removed or explicitly confirmed by the
   person. Re-run until clean. Remind once that everything becomes public under CC-BY-4.0
   (content) and MIT (code).
6. **Package:** `python <skill-dir>/scripts/build_submission.py working/cookbook-recipe/<slug> working/cookbook-submission/<slug> --audience "<who it is for>"`.
   Pass `--outputs "<artifact>; <artifact>"` (and `--inputs`, `--data-changes` when the
   defaults from the prompt placeholders and prerequisites do not say it well) so the
   required "Inputs / outputs" field names what the recipe consumes and produces.
   Publish the ZIP, `issue-manual.md` and screenshots to `output/` with
   `CopyArtifact(surface="output", ...)`; check each result is `ok: true`.
7. **Preview and approval.** Show the exact Title, Business process, Cowork plugin, the Goal
   text (or its first lines plus which files are inlined), the Inputs / outputs text, the
   Data safety box to tick, and the attachment list. Ask the
   person to approve publishing. No approval, no submission.
8. **Submit (Route A)** with `simple_browser-browser_actions`, following submit-and-scrub.md §3:
   open the form, hand sign-in to the person, scroll and re-read the DOM until all fields
   show, fill the five fields (Title by select-all, Delete, type, since typing appends to the
   prefilled `[Recipe request] `; Business process; Cowork plugin; Goal; Inputs / outputs),
   tick the one Data safety box matching `mutates_data`, ask the person to drag in the ZIP and
   screenshots (`upload_attachment`), confirm the ZIP's `github.com/user-attachments/files/`
   link ends the Goal and every required field is filled, click **Create** only after the
   approval (intention `form_submit_with_pii`), then read back the issue URL and number.
9. **Fallback.** No browser, the person prefers to post it themselves, or two failures on one
   step: stop browsing and hand over the ZIP, `issue-manual.md` and the prefilled link (§4).
   Also tell them the ZIP can be uploaded at https://coworkcookbook.com/submit ("Upload a
   recipe package"); that needs no GitHub account, and the site re-checks it and queues a
   draft for the maintainer.

## Output Format
- Issue URL and number (or "manual submission files ready" with their `output/` names)
- Recipe ZIP filename and slug, process tag, plugin
- Validation result (pass, checks, warnings left)
- Scrub findings and how each was resolved (removed, replaced, confirmed by the person)

Example:
```
Submitted: https://github.com/seangalliher/Coworkcookbook/issues/42 (#42)
Recipe: weekly-ap-aging-brief (source-to-pay, dynamics-365-erp) - weekly-ap-aging-brief-recipe.zip
Validation: PASS (96 checks, 0 warnings)
Scrub: 2 findings - vendor e-mail replaced with <vendor email>; tenant URL removed from screenshot 02
```

## Guardrails

- Search the process first. If the same inputs support the same decision and output, improve the existing recipe. A new tool or title alone does not justify a separate entry.
- Name the reader, input fields, decision rule and concrete output. Give a synthetic example and the expected result. For a brief, specify timing, the metric to check, exceptions and what to do next.
- Use supplied examples in isolation. For connected work confirm the company, reporting window and scope. Separate proposed changes from execution. Require explicit approval for writes, sends or scheduling.
- Keep old links working. For consolidation, retain a deprecated source with a direct mapping to the active recipe in taxonomy/redirects.yaml.
- After a substantive rewrite, return to draft until the new prompt has its own verification evidence. Keep previous evidence clearly dated and separate.
- Public publishing: nothing is submitted without the person's explicit approval of the preview.
- Never ask for, see or type GitHub credentials; sign-in and MFA are handed to the person.
- Never submit secrets, and never submit other people's personal data or customer data.
- Never open pull requests, push commits, or file security issues publicly.
- Never fabricate screenshots, outputs or verification claims; `status` is always `draft`.
- Read the page before every browser action; do not blindly retry, and check for an existing
  issue with the same title before creating another.
- If the live form or schema differs from the references, follow the live repo and say so.
