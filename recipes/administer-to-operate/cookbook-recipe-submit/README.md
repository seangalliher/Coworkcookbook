# Submit a Recipe to the Cowork Cookbook

A Copilot Cowork skill that turns your prompt, task or custom skill into a Cowork Cookbook recipe, checks it against the cookbook's rules, removes private details, and files it as a Recipe request issue from your own browser.

## Business value

Makes contributing a recipe a single Cowork request instead of a manual packaging job. Contributors get a schema-valid, privacy-checked submission, and maintainers get consistent, reviewable requests with the full recipe attached.

## What it does

1. **Builds the recipe.** From your current task, prompt or skill, it writes `recipe.yaml`, a reusable `prompt.md` with placeholders, a `README.md` in the cookbook's section pattern, and a `VERIFICATION.md` when the recipe changes data. It reads the cookbook's live process taxonomy to pick a valid tag.
2. **Validates it.** A bundled checker applies the cookbook's recipe schema and content rules: required fields, allowed plugins, slugs, alt text on every image, and skill-package limits.
3. **Removes private details.** It scans every file for emails, phone numbers, tenant IDs, org URLs, customer names and secrets, and looks at every screenshot. Secrets always block the submission; anything else needs your explicit OK.
4. **Shows you a preview.** You see the exact issue title, every field and the files to attach, and nothing is published until you approve.
5. **Files the issue.** In your signed-in browser it fills the five-field Recipe request form, hands you the tab to drag in the recipe ZIP (the browser can't upload files on its own), and creates the issue after your approval. It reports the issue link.

If the browser isn't available, it gives you the recipe ZIP and ready-to-paste issue text instead. If you have no GitHub account, you can upload the same ZIP at [coworkcookbook.com/submit](https://coworkcookbook.com/submit); the site re-checks it and a bot opens a draft pull request for the maintainer. The skill itself never opens pull requests and never files security problems publicly.

## Prerequisites

- Copilot Cowork access, with the local browser connected to Cowork
- A GitHub account, signed in within that browser
- Install the `cookbook-recipe-submit` skill: drop the skill folder at `Documents/Cowork/skills/cookbook-recipe-submit/` in your OneDrive, or publish it as a Cowork plugin and turn it on under **+ > Customize**
- No Dynamics 365 plugin is required. The skill does not read or change any business system; it publishes one public GitHub issue after you approve it

## Step-by-step

1. Install the skill from the `skill/` folder of this recipe.
2. In the Cowork conversation where you built something worth sharing, paste the prompt from `prompt.md` or simply say *"Submit this to the Cowork Cookbook."* Attach screenshots of a real run.
3. Give your GitHub handle if Cowork asks for it.
4. Review the preview, including any privacy findings, and approve it.
5. When Cowork hands you the GitHub tab, drag the recipe ZIP (and, optionally, the screenshots) into the form, then hand the tab back.
6. Approve the final **Create**. Cowork reports the new issue link.

## Expected output

A public **Recipe request** issue on the cookbook repo with the business process, plugin, goal, inputs and outputs, and data-safety answer filled in, the recipe files inlined, and the complete recipe ZIP attached. In chat, a short report with the issue link, the validation result and how each privacy finding was resolved.

The captures below are from the skill's first live run, which filed the Demo Environment Video recipe.

![GitHub Recipe request form with the title, business process, Cowork plugin and Goal fields filled in](screenshots/01-recipe-request-form-filled.png "The filled-in Recipe request form, before creating the issue.")

![The created issue titled Recipe request Demo Environment Video, number 5, showing the business process, plugin and goal](screenshots/02-issue-created.png "The issue created from the first live run.")

![Issue comment with the recipe's screenshots shown inline, starting with the Seller's Day title card and the Sales accelerator work list](screenshots/03-screenshots-comment.png "Screenshots added to the issue in a follow-up comment.")

## Status: beta

Version 1.0.0-beta. The first live submission (issue #5) succeeded. Two form details found in that run, a required Inputs / outputs field and a Data safety checkbox, are now handled by the skill. Please report problems through the cookbook's GitHub issues.

## Skills used

OOTB: —

Plugin actions: none required. The skill drives your signed-in browser and uses Cowork's built-in script runner and file tools.

Custom: `cookbook-recipe-submit` — the installable artifact in `skill/`.

## License

Recipe content CC-BY-4.0 — see repo `LICENSE`. Skill scripts MIT — see `skill/LICENSE`.

Cowork Cookbook is an independent community project by Sean Galliher. It is not an official Microsoft product.

Microsoft 365 Copilot, Cowork and Dynamics 365 are trademarks of Microsoft Corporation.
