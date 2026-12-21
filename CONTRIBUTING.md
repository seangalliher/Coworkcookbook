# Contributing

Thanks for your interest in the Cowork Cookbook!

## Ways to contribute

### Share a recipe on the website (easiest, no GitHub account)

Go to [coworkcookbook.com/submit](https://coworkcookbook.com/submit). Write your recipe in the form (prompt, a few details, optional screenshots and one skill ZIP), or upload a complete recipe ZIP such as the one the Cowork **Submit a recipe** skill builds. "Check my recipe" shows what will be created without sending anything.

When you submit, a bot opens a **draft pull request** here, labelled `community` (plus `has-skill` or `mutates-data` where they apply). The site:

- always saves the recipe as `status: draft` and writes only under `recipes/<area>/<id>/`,
- blocks submissions that contain secrets, and flags personal data and risky skill code for the reviewer,
- strips hidden metadata from screenshots, and accepts only text and image files in a skill.

A maintainer reads it (every script, for a skill), then merges it as a draft or runs it against a tenant first and marks it `verified`. Nothing is published until it is merged. A pull request stays visible on GitHub even if it is closed unmerged, so keep private data out.

### Ask for a recipe, or file a fix

Use the templates in `.github/ISSUE_TEMPLATE/`:
- **Recipe request** — propose a new recipe
- **Recipe broken** — flag a recipe that no longer works
- **Taxonomy update** — propose a change to the business-process tree

### Open a pull request yourself

Fork the repo, add a folder under `recipes/<process-area>/<recipe-slug>/` (see below) and open a PR. CI runs the same checks the website applies.

## Reporting security issues

For security disclosures, see [`SECURITY.md`](SECURITY.md). Do **not** file security issues publicly.

## Connected ERP demo verification

Use `verification_scope: erp-demo-limited` for a read-only Dynamics 365 ERP recipe that produced a usable result from a real demo company with disclosed limitations. Check the exact prompt version, source coverage, totals and actual deliverable. Record the date and service in metadata. Document any clarification, observed result, independent reconciliation and limitations in the README. Keep raw data, identifiable screenshots and private links out of the repository. Incomplete workbooks, missing evidence and unresolved material differences stay in draft.

## Synthetic verification

A person or an agent may verify a read-only prompt by running its current version in Copilot Cowork with fictional inputs. Record the example, expected finding, test date, execution method and observed result in the README. Set `verification_scope` to `synthetic` and include the Cowork service and date in the build field. This verifies only the supplied-input path. Keep connected data, writes, sending and scheduling out of these tests. Never publish private task links or tenant data.

## Before adding a prompt

- Search the process first. If the same inputs support the same decision and output, improve the existing recipe. A new tool or title alone does not justify a separate entry.
- Name the reader, input fields, decision rule and concrete output. Give a synthetic example and the expected result. For a brief, specify timing, the metric to check, exceptions and what to do next.
- Use supplied examples in isolation. For connected work confirm the company, reporting window and scope. Separate proposed changes from execution. Require explicit approval for writes, sends or scheduling.
- Keep old links working. For consolidation, retain a deprecated source with a direct mapping to the active recipe in taxonomy/redirects.yaml.
- After a substantive rewrite, return to draft until the new prompt has its own verification evidence. Keep previous evidence clearly dated and separate.

## Repo conventions

### Licensing

Two licenses apply:
- **Content** (markdown, YAML, BPMN, screenshots) — [CC-BY-4.0](LICENSE)
- **Code** (skill companion files, scripts) — [MIT](LICENSE-CODE)

When you contribute, you agree your contribution is under the matching license.

### Recipe layout

Every recipe is a folder under `recipes/<process-area>/<recipe-slug>/`. See `recipes/source-to-pay/sample-recipe/` for a worked example. The schema is `schemas/recipe.schema.json`.

### Slugs

Slugs are kebab-case and **permanent**. If a slug needs to change, add an entry to `taxonomy/redirects.yaml` so the old URL keeps resolving.

### Image alt text

Every image referenced in a recipe markdown file **must** have non-empty alt text. CI fails the PR otherwise.

### Skill packages

Custom skills follow the [Cowork skill format](https://learn.microsoft.com/en-us/microsoft-365/copilot/cowork/use-cowork#cowork-skills):
- Folder with `SKILL.md` (uppercase, YAML frontmatter `name` + `description`)
- Up to 20 companion files
- 10 MB total, 1 MB for `SKILL.md`

CI builds `skill.zip` and a SHA-256 hash.

## Branch protection on `main`

The following rules are enforced:
- Pull request required (no direct pushes)
- At least one maintainer approval (CODEOWNERS-routed)
- All required status checks must pass (`validate` workflow)
- Linear history (no merge commits)
- Force-pushes and branch deletion disabled

## Code of conduct

By participating, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md).
