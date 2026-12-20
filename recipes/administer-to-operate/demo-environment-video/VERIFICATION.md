# Verification: Demo Environment Video

`mutates_data: true` because the skill prepares demo data before recording (for example, sequences, activities and blank fields that dashboards need) and makes one on-camera record update.

## Safeguards built into the skill

- **Demo environment only.** Before any change, the skill confirms on screen that the browser is in the demo org and signed in with the demo account. It never writes through a connector bound to a corporate or production org.
- **The user stays in control of sign-ins and approvals.** Sign-in, MFA and consent prompts are handed back to the user; the skill never types credentials or approves a write card for them.
- **Read-back of every change.** Each data change is verified by reading it back, and the final report lists every record created or changed, with before and after values.
- **No outbound communication and no deletes.** No emails or messages are sent, and nothing is deleted.
- **No fabricated output.** AI and agent features are dry-run first; anything that errors is reported and left out of the video rather than mocked up.

## Example run (2026-12-18)

The example video, *Dynamics 365 Sales: A Seller's Day* (3:02), was produced with the workflow this skill packages, against a Dynamics 365 Sales demo environment with fictional data:

- Two Sales accelerator sequences were created and connected to 8 open opportunities, so the work list showed 8 items due today.
- Estimated close dates were added to 28 open opportunities that had none, so the dashboard and Research Agent had data for this quarter and next.
- On camera, one opportunity's description and purchase process were updated, and its sequence step was marked complete; the work list dropped from 8 to 7 items.
- The Research Agent's Quick insights are shown as returned. Its detailed analysis failed in that environment because a data connection had expired, so it was left out.
- No emails were sent and nothing was deleted.

## Status

Verified 2026-12-18 by the example run above, which used the same workflow and scripts before they were packaged. The packaged skill (1.0.0-beta) passes its offline self-test on synthetic screens and has not yet been run in other environments. Please report results from your own environment through the cookbook's GitHub issues.
