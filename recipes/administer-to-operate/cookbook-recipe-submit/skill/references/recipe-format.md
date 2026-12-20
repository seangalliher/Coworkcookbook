# Cowork Cookbook recipe format (checked 2026-12-19)

Source: github.com/seangalliher/Coworkcookbook (main branch). If the live repo disagrees
with this file, the repo wins: read its `schema/` or `taxonomy/` files in the browser and
follow them, then mention the difference in your result.

## Policy that shapes a submission
- v1 recipes are curated by the maintainer. Contributors file **issues from templates**;
  community pull requests are a planned v2 feature. Never open a PR or push to the repo.
- `main` is protected (PR + maintainer approval + `validate` CI).
- Licenses: content **CC-BY-4.0**, code **MIT**. "When you contribute, you agree your
  contribution is under the matching license."
- Submit with `status: draft`; maintainers verify and set `verified`.
- Slugs are kebab-case and **permanent** once published, so choose them carefully.

## Folder layout
```
recipes/<process-area>/<recipe-slug>/
  recipe.yaml          metadata (schema below)
  prompt.md            the prompt a Cowork user pastes or adapts
  README.md            the recipe page
  screenshots/         at least one image, or a YouTube link in recipe.yaml
  VERIFICATION.md      required when mutates_data: true
  skill/               optional Cowork custom skill (recipe_type: prompt+skill)
    SKILL.md           uppercase; YAML frontmatter with name + description
    ...                up to 20 companion files, 10 MB total, SKILL.md <= 1 MB
```
- `<process-area>` is the first segment of the first process tag.
- Every image in recipe markdown needs **non-empty alt text** (CI fails otherwise).
- Screenshot names: lowercase, no spaces, numbered (`01-result.png`).
- The skill's description must stay <= 1024 characters or Cowork never loads it.

## The 16 process areas (top-level tags and folders)
acquire-to-dispose, administer-to-operate, case-to-resolution, concept-to-market,
design-to-retire, forecast-to-plan, hire-to-retire, inventory-to-deliver, order-to-cash,
plan-to-produce, project-to-profit, prospect-to-quote, record-to-report,
service-to-deliver, source-to-pay, work-management.

Deeper nodes live in `taxonomy/business-processes.yaml`, for example
`administer-to-operate/administer-system-features/configure-and-manage-copilot-capabilities`.
Read the raw file in the browser to pick the most specific node that truly fits:
https://raw.githubusercontent.com/seangalliher/Coworkcookbook/main/taxonomy/business-processes.yaml
Only use a path that exists there. If unsure, use the top-level area alone.

## recipe.yaml (additionalProperties: false)
| Key | Rule |
|---|---|
| `id` | required; kebab; `^[a-z0-9](?:[a-z0-9-]{1,78}[a-z0-9])?$`; equals the folder name |
| `title` | required; 3-120 chars |
| `summary` | required; 10-280 chars |
| `business_value` | optional; 10-500 chars (always include it) |
| `plugin` | required; `dynamics-365-erp`, `dynamics-365-cs`, `dynamics-365-sales`, `fabric-iq`, `monday-com`, `miro`, `prezi`, `none` |
| `process_tags` | required; list >= 1, unique, `^[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*$` |
| `recipe_type` | required; `prompt`, `prompt+skill`, `prompt+blueprint` |
| `blueprint` | required for prompt+blueprint: `mermaid` (*.mmd), `image` (*.png or *.svg), `inputs` [{name, value, description?}] |
| `difficulty` | required; `beginner`, `intermediate`, `advanced` |
| `mutates_data` | required; true when the recipe creates, updates, sends or deletes anything |
| `generated_by` | required; `copilot` (Cowork drafted it) or `human` (the person wrote it) |
| `reviewed_by` | required; GitHub handle; for drafts use the curator: `seangalliher` |
| `status` | required; `draft` for submissions (`verified` needs `last_verified_on` date + `verified_against_cowork_build`) |
| `license` | required; `CC-BY-4.0` (default), `CC0-1.0`, `MIT` |
| `uses_skills` | required; `ootb` (list from: Word, Excel, PowerPoint, PDF, Email, Scheduling, Calendar Management, Meetings, Daily Briefing, Enterprise Search, Deep Research, Communications, Adaptive Cards), `plugin` [{plugin, action}], `custom` [skill slugs]; use `[]` when empty |
| `authors` | required; [{github (required), name}] |
| `created` | required; quoted date `"YYYY-MM-DD"` |
| `version` | required; quoted `"x.y.z"` (start at `"1.0.0"`) |
| `prerequisites` | optional; list of strings |
| `youtube` | optional; https URLs on youtube.com, youtu.be or youtube-nocookie.com |
| `min_plugin_version` | optional string |
| `deprecated` | optional bool; true requires `deprecated_reason` |

## recipe.yaml template
```yaml
id: <slug>
title: <Title>
summary: >-
  <One or two sentences: what the recipe produces.>
business_value: >-
  <Who saves what, and why it matters.>
plugin: none
process_tags:
  - <area>[/<node>/<node>]
recipe_type: prompt
difficulty: beginner
mutates_data: false
generated_by: copilot
reviewed_by: seangalliher
status: draft
license: CC-BY-4.0
uses_skills:
  ootb: []
  plugin: []
  custom: []
prerequisites:
  - Copilot Cowork access
youtube: []
authors:
  - github: <handle>
    name: <Name>
created: "<YYYY-MM-DD>"
version: "1.0.0"
```

## README.md pattern (from recipes/administer-to-operate/d365-recipe-planner)
```markdown
# <Title>

<Summary>

## Business value
## What it does            numbered steps, plain language
## Prerequisites
## Step-by-step            1. Open Cowork ... 2. Paste the prompt from prompt.md ...
## Expected output         what the person gets + ![descriptive alt text](screenshots/01-....png)
## Skills used             OOTB: ... / Plugin actions: ... / Custom: ...
## License                 CC-BY-4.0 content (MIT for skill code)
```

## prompt.md
The exact prompt, written so someone else can reuse it: replace personal, customer and org
specifics with `<placeholders>` in angle brackets (for example `<customer name>`), and say
in one line above it what to fill in.

## VERIFICATION.md (when mutates_data: true)
Why the recipe changes data, the safeguards (demo or test environment only, confirmation
before writes, read-back, no deletes or sends unless stated), and one example run with what
changed. Use fictional data only.

## skill/ (recipe_type: prompt+skill)
Copy the person's custom skill folder as-is into `skill/`: `SKILL.md` uppercase with
frontmatter `name` and `description`; list its name under `uses_skills.custom`. Add a
LICENSE (MIT for code, CC-BY-4.0 for text) if it has none. Never include caches,
`__pycache__`, `.env`, tokens or test output with real data.
