#!/usr/bin/env python3
"""Build the Cowork Cookbook "Recipe request" issue content and the recipe ZIP.

Reads a validated recipe folder and writes, into <out-dir>:
  <id>-recipe.zip          the recipe folder (single top-level folder <id>/)
  issue-fields.json        title, business_process, cowork_plugin, goal (browser-sized),
                           inputs_outputs, data_safety (the checkbox to tick)
  issue-goal-browser.md    Goal text sized for one browser field fill (<= 9,500 bytes)
  issue-goal-full.md       Goal text with every file inlined (<= 65,000 chars)
  issue-inputs-outputs.md  text for the required "Inputs / outputs" field
  issue-manual.md          ready-to-paste instructions + all field values
  prefill-url.txt          new-issue URL with title (and body when it fits)

Usage:
  python build_submission.py <recipe-folder> <out-dir> [--audience TEXT]
                              [--inputs TEXT] [--outputs TEXT] [--data-changes TEXT]

--inputs / --outputs / --data-changes override the generated "Inputs / outputs" text
(use ";" to separate bullet items). By default Inputs come from the prompt's
<placeholders> and the prerequisites, Outputs from the summary.

MIT License (c) 2026 Sean Galliher. See LICENSE.
"""
import json
import os
import re
import sys
import urllib.parse
import zipfile

sys.dont_write_bytecode = True  # the skill folder may be read-only; keep it clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recipe_yaml import load  # noqa: E402

REPO = "https://github.com/seangalliher/Coworkcookbook"
FORM_URL = REPO + "/issues/new?template=recipe-request.yml"
TITLE_PREFIX = "[Recipe request] "
BROWSER_LIMIT = 9500          # bytes; one browser field fill takes at most 10,000
ISSUE_LIMIT = 65000           # characters; GitHub issue bodies cap at 65,536
URL_LIMIT = 8000              # characters; keep prefilled URLs well under browser/GitHub limits
SKIP = {".DS_Store", "Thumbs.db", "desktop.ini"}
DATA_SAFETY = {
    True: "This recipe would CREATE or MODIFY data in Dynamics 365 (we will require a VERIFICATION.md)",
    False: "This recipe is READ-ONLY (reports, validations, summaries)",
}
FOOTER = "_Submitted from Microsoft 365 Copilot Cowork with the cookbook-recipe-submit skill._"


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _fence(text, lang):
    longest = max([len(m) for m in re.findall(r"`{3,}", text)] + [2])
    f = "`" * (longest + 1)
    return "%s%s\n%s\n%s" % (f, lang, text.rstrip("\n"), f)


def _items(text):
    return [t.strip() for t in re.split(r"[;\n]", text or "") if t.strip()]


def inputs_outputs(folder, data, inputs=None, outputs=None, data_changes=None):
    """Text for the form's required "Inputs / outputs" field."""
    if inputs:
        ins = _items(inputs)
    else:
        prompt = _read(os.path.join(folder, "prompt.md")) if os.path.isfile(os.path.join(folder, "prompt.md")) else ""
        seen, ins = set(), []
        for ph in re.findall(r"<([^<>\n/][^<>\n]{0,60})>", prompt):
            key = ph.strip().lower()
            if key and key not in seen and not re.match(r"^(https?:|!--|br\b|img\b|a\b|details|summary)", key):
                seen.add(key)
                ins.append("`<%s>`" % ph.strip())
        ins = (["Values for the prompt placeholders: " + ", ".join(ins)] if ins else []) + \
            [str(p).strip() for p in (data.get("prerequisites") or []) if str(p).strip()]
        if not ins:
            ins = ["The request in `prompt.md`; no other input"]
    outs = _items(outputs) if outputs else [data["summary"].strip()]
    lines = ["**Inputs**"] + ["- " + i for i in ins] + ["", "**Outputs**"] + ["- " + o for o in outs]
    if data.get("mutates_data"):
        lines += ["", "**Data changes:** %s See VERIFICATION.md." % (
            (data_changes or "This recipe creates or modifies data; it is meant for a demo or test environment only.").strip())]
    else:
        lines += ["", "**Data changes:** none (read-only)."]
    return "\n".join(lines) + "\n"


def make_zip(folder, out_dir, rid):
    path = os.path.join(out_dir, "%s-recipe.zip" % rid)
    names = []
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, dn, fn in os.walk(folder):
            dn[:] = sorted(d for d in dn if not d.startswith(".") and d != "__pycache__")
            for f in sorted(fn):
                if f in SKIP or f.startswith(".") or f.endswith(".pyc"):
                    continue
                full = os.path.join(dp, f)
                arc = rid + "/" + os.path.relpath(full, folder).replace(os.sep, "/")
                z.write(full, arc)
                names.append(arc)
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        listed = z.namelist()
    if bad or sorted(listed) != sorted(names):
        raise SystemExit("ZIP verification failed")
    return path, names


def build(folder, out_dir, audience=None, inputs=None, outputs=None, data_changes=None):
    folder = os.path.abspath(folder)
    data = load(_read(os.path.join(folder, "recipe.yaml")))
    rid = data["id"]
    os.makedirs(out_dir, exist_ok=True)
    zpath, znames = make_zip(folder, out_dir, rid)
    zname = os.path.basename(zpath)

    shots = sorted(n.split("/", 1)[1] for n in znames if "/screenshots/" in n)
    has_skill = os.path.isdir(os.path.join(folder, "skill"))
    tags = data.get("process_tags") or []
    yt = [y for y in (data.get("youtube") or []) if y]
    us = data.get("uses_skills") or {}
    title = TITLE_PREFIX + data["title"].strip()
    business_process = tags[0] if tags else ""
    plugin = data.get("plugin", "none")
    authors = ", ".join("@" + a["github"] + (" (%s)" % a["name"] if a.get("name") else "") for a in data.get("authors") or [])

    head = ["## What the recipe accomplishes", data["summary"].strip(), ""]
    if data.get("business_value"):
        head += ["## Business value", data["business_value"].strip(), ""]
    head += ["## Who it is for", (audience or "Copilot Cowork users working in %s." % (business_process.split("/")[0] or "this process")), ""]
    details = [
        "## Recipe details",
        "- Slug: `%s`" % rid,
        "- Process tags: %s" % ", ".join("`%s`" % t for t in tags),
        "- Plugin: `%s`" % plugin,
        "- Type: `%s` | Difficulty: `%s` | Changes data: `%s`" % (data.get("recipe_type"), data.get("difficulty"), str(data.get("mutates_data")).lower()),
        "- Skills used: OOTB %s; plugin actions %s; custom %s" % (
            ", ".join(us.get("ootb") or []) or "none",
            ", ".join("%s: %s" % (p.get("plugin"), p.get("action")) for p in (us.get("plugin") or [])) or "none",
            ", ".join(us.get("custom") or []) or "none"),
        "- Authors: %s" % (authors or "n/a"),
        "- Status: `%s` (maintainers verify)" % data.get("status"),
    ]
    if yt:
        details.append("- Video: " + ", ".join(yt))
    details.append("")
    attach = ["## Attachments",
              "- `%s` - the complete recipe folder (`recipes/%s/%s/`)%s" % (
                  zname, business_process.split("/")[0], rid, ", including `skill/`" if has_skill else "")]
    for s in shots:
        attach.append("- `%s`" % s)
    attach += ["", "## License",
               "I agree my contribution is licensed under the cookbook's matching license: "
               "CC-BY-4.0 for content%s." % (" and MIT for the bundled skill code" if has_skill else ""),
               "", FOOTER]

    files = [("recipe.yaml", "yaml"), ("prompt.md", "markdown"), ("README.md", "markdown")]
    if os.path.isfile(os.path.join(folder, "VERIFICATION.md")):
        files.append(("VERIFICATION.md", "markdown"))
    blocks = [("### `%s`\n" % f) + _fence(_read(os.path.join(folder, f)), lang) for f, lang in files]

    def compose(included):
        parts = head + details + ["## Recipe files"]
        omitted = [f for (f, _), keep in zip(files, included) if not keep]
        for b, keep in zip(blocks, included):
            if keep:
                parts += [b, ""]
        if omitted:
            parts += ["The full %s %s in the attached `%s`." % (
                ", ".join("`%s`" % o for o in omitted), "is" if len(omitted) == 1 else "are", zname), ""]
        return "\n".join(parts + attach) + "\n"

    def fit(limit, measure):
        # Drop the largest file blocks first (keep recipe.yaml and prompt.md longest) until it fits.
        included = [True] * len(files)
        order = sorted(range(len(files)), key=lambda i: (i < 2, -len(blocks[i])))
        text = compose(included)
        for i in order:
            if measure(text) <= limit:
                break
            included[i] = False
            text = compose(included)
        return text, [f for (f, _), k in zip(files, included) if k]

    io_text = inputs_outputs(folder, data, inputs, outputs, data_changes)
    if len(io_text.encode("utf-8")) > BROWSER_LIMIT:
        raise SystemExit("Inputs / outputs text is over %d bytes; shorten it" % BROWSER_LIMIT)
    mutates = bool(data.get("mutates_data"))
    data_safety = DATA_SAFETY[mutates]

    goal_full, full_inc = fit(ISSUE_LIMIT, len)
    goal_browser, br_inc = fit(BROWSER_LIMIT, lambda t: len(t.encode("utf-8")))
    if len(goal_browser.encode("utf-8")) > BROWSER_LIMIT:
        raise SystemExit("Goal text is still over %d bytes with every file moved to the ZIP; shorten the summary" % BROWSER_LIMIT)

    def url(with_body):
        q = {"template": "recipe-request.yml", "title": title}
        if with_body:
            q["body"] = goal_full
        return REPO + "/issues/new?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)

    prefill = url(True)
    body_in_url = len(prefill) <= URL_LIMIT
    if not body_in_url:
        prefill = url(False)

    fields = {"form_url": FORM_URL, "title": title, "business_process": business_process,
              "cowork_plugin": plugin, "goal": goal_browser, "goal_inlined_files": br_inc,
              "inputs_outputs": io_text, "data_safety": data_safety, "mutates_data": mutates,
              "attachments": [zname] + shots, "zip": zname}
    out = {
        "issue-inputs-outputs.md": io_text,
        "issue-fields.json": json.dumps(fields, indent=2, ensure_ascii=False) + "\n",
        "issue-goal-browser.md": goal_browser,
        "issue-goal-full.md": goal_full,
        "prefill-url.txt": prefill + "\n",
    }
    manual = [
        "# Submit \"%s\" to the Cowork Cookbook" % data["title"].strip(), "",
        "1. Sign in to GitHub and open: %s" % FORM_URL,
        "   (or the prefilled link in `prefill-url.txt`%s)" % ("" if body_in_url else "; it prefills the title only"),
        "2. **Title:** `%s`" % title,
        "3. **Business process:** `%s`" % business_process,
        "4. **Cowork plugin:** `%s`" % plugin,
        "5. **Goal:** paste the Goal text between the lines below.",
        "6. **Inputs / outputs** (required): paste the Inputs / outputs text below.",
        "7. **Data safety:** tick exactly one box: \"%s\"." % data_safety,
        "8. Drag `%s`%s into the Goal box and wait until each shows as a link (a `github.com/user-attachments/files/...` link for the ZIP)." % (zname, " and the screenshots" if shots else ""),
        "9. Check all five fields are filled, then click **Create**. The issue is public.", "",
        "Security problems go through the repo's private security reporting, never a public issue.", "",
        "**No GitHub account?** Upload `%s` at https://coworkcookbook.com/submit (choose \"Upload a recipe package\"), press Check my recipe, then Submit for review." % zname, "",
        "-----8<----- Goal -----8<-----", goal_full.rstrip("\n"), "-----8<----- end -----8<-----", "",
        "-----8<----- Inputs / outputs -----8<-----", io_text.rstrip("\n"), "-----8<----- end -----8<-----", "",
    ]
    out["issue-manual.md"] = "\n".join(manual)
    for name, text in out.items():
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    return {
        "out_dir": os.path.abspath(out_dir), "zip": zname, "zip_entries": len(znames),
        "title": title, "business_process": business_process, "cowork_plugin": plugin,
        "goal_browser_bytes": len(goal_browser.encode("utf-8")), "goal_browser_inlined": br_inc,
        "goal_full_chars": len(goal_full), "goal_full_inlined": full_inc,
        "prefill_url_chars": len(prefill), "prefill_has_body": body_in_url,
        "inputs_outputs_bytes": len(io_text.encode("utf-8")), "data_safety": data_safety,
        "attachments": [zname] + shots,
    }


def main(argv):
    opts, pos, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a in ("--audience", "--inputs", "--outputs", "--data-changes"):
            if i + 1 >= len(argv):
                print(__doc__)
                return 2
            opts[a[2:].replace("-", "_")] = argv[i + 1]
            i += 2
            continue
        if a.startswith("--"):
            print(__doc__)
            return 2
        pos.append(a)
        i += 1
    if len(pos) != 2:
        print(__doc__)
        return 2
    print(json.dumps(build(pos[0], pos[1], opts.get("audience"), opts.get("inputs"),
                           opts.get("outputs"), opts.get("data_changes")), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
