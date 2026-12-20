#!/usr/bin/env python3
"""Offline self-test for cookbook-recipe-submit's scripts (no network, no GitHub).

Builds a synthetic good recipe and several broken copies in a temp folder and
checks that validate_recipe.py passes/fails them, scrub_recipe.py catches the
planted findings, and build_submission.py writes a verified ZIP and issue text.

Usage: python tests/selftest.py [path/to/a/real/recipe-folder ...]
MIT License (c) 2026 Sean Galliher. See LICENSE.
"""
import json
import os
import shutil
import struct
import sys
import tempfile
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # the skill folder may be read-only; keep it clean
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import build_submission  # noqa: E402
import scrub_recipe  # noqa: E402
import validate_recipe  # noqa: E402

GOOD_YAML = """id: weekly-ap-aging-brief
title: Weekly AP aging brief
summary: >-
  Builds a one-page accounts payable aging brief from the vendor ledger every Monday.
business_value: >-
  Saves the AP lead an hour a week and flags overdue invoices before suppliers chase them.
plugin: dynamics-365-erp
process_tags:
  - source-to-pay
recipe_type: prompt+skill
difficulty: beginner
mutates_data: false
generated_by: copilot
reviewed_by: seangalliher
status: draft
license: CC-BY-4.0
uses_skills:
  ootb: [Word, Excel]
  plugin:
    - plugin: dynamics-365-erp
      action: read vendor transactions
  custom:
    - ap-aging-brief
prerequisites:
  - Dynamics 365 Finance with the ERP plugin connected
youtube: []
authors:
  - github: example-author
    name: Example Author
created: "2026-12-19"
version: "1.0.0"
"""

README = """# Weekly AP aging brief

Builds a one-page AP aging brief.

## Expected output

![One-page AP aging brief with buckets for 0-30, 31-60 and 61-90 days](screenshots/01-brief.png)
"""

SKILL = """---
name: ap-aging-brief
description: Builds a weekly AP aging brief. Use when asked for "AP aging brief".
---
# AP aging brief
"""


def tiny_png(path):
    raw = b"\x00\xff\xff\xff"
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(data)


def make_good(base):
    d = os.path.join(base, "source-to-pay", "weekly-ap-aging-brief")
    os.makedirs(os.path.join(d, "screenshots"))
    os.makedirs(os.path.join(d, "skill"))
    files = {"recipe.yaml": GOOD_YAML, "README.md": README,
             "prompt.md": "Build my weekly AP aging brief from the vendor ledger as a one-page Word document.\n",
             "skill/SKILL.md": SKILL}
    for rel, text in files.items():
        with open(os.path.join(d, rel), "w", encoding="utf-8") as fh:
            fh.write(text)
    tiny_png(os.path.join(d, "screenshots", "01-brief.png"))
    return d


def mutate(good, base, name, fn):
    d = os.path.join(base, name, "weekly-ap-aging-brief")
    shutil.copytree(good, d)
    fn(d)
    return d


def edit(path, old, new):
    with open(path, encoding="utf-8") as fh:
        t = fh.read()
    if old not in t:
        raise ValueError("text to replace not found in %s: %r" % (path, old))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(t.replace(old, new))


def main(argv):
    ok = True
    def expect(cond, label):
        nonlocal ok
        print("%s  %s" % ("PASS" if cond else "FAIL", label))
        ok = ok and cond

    base = tempfile.mkdtemp(prefix="crs-selftest-")
    try:
        good = make_good(base)
        r, _ = validate_recipe.validate(good, submission=True)
        expect(not r.errors, "good recipe validates (%s)" % [e["message"] for e in r.errors])

        broken = {
            "empty alt text": lambda d: edit(os.path.join(d, "README.md"), "![One-page AP aging brief with buckets for 0-30, 31-60 and 61-90 days]", "![]"),
            "bad plugin enum": lambda d: edit(os.path.join(d, "recipe.yaml"), "plugin: dynamics-365-erp\nprocess", "plugin: sap\nprocess"),
            "extra key": lambda d: edit(os.path.join(d, "recipe.yaml"), "status: draft", "status: draft\ncolor: blue"),
            "mutates without VERIFICATION": lambda d: edit(os.path.join(d, "recipe.yaml"), "mutates_data: false", "mutates_data: true"),
            "unknown process area": lambda d: edit(os.path.join(d, "recipe.yaml"), "  - source-to-pay", "  - buy-stuff"),
            "verified without build": lambda d: edit(os.path.join(d, "recipe.yaml"), "status: draft", "status: verified"),
            "lowercase skill.md": lambda d: os.rename(os.path.join(d, "skill", "SKILL.md"), os.path.join(d, "skill", "skill.md")),
            "no screenshot or video": lambda d: shutil.rmtree(os.path.join(d, "screenshots")),
            "bad youtube url": lambda d: edit(os.path.join(d, "recipe.yaml"), "youtube: []", "youtube:\n  - https://vimeo.com/123"),
            "summary too short": lambda d: edit(os.path.join(d, "recipe.yaml"), "  Builds a one-page accounts payable aging brief from the vendor ledger every Monday.", "  Short."),
            "id mismatch / uppercase": lambda d: edit(os.path.join(d, "recipe.yaml"), "id: weekly-ap-aging-brief", "id: Weekly_AP"),
            "too many skill files": lambda d: [open(os.path.join(d, "skill", "f%02d.md" % i), "w").close() for i in range(21)],
        }
        for i, (label, fn) in enumerate(broken.items()):
            d = mutate(good, base, "case-%02d" % i, fn)
            r, _ = validate_recipe.validate(d, submission=True)
            expect(bool(r.errors), "broken recipe fails: %s -> %s" % (label, r.errors[0]["message"] if r.errors else "no error"))

        # Markdown code is documentation: examples in fenced blocks and inline code are not content.
        doc_md = ("# Recipe format\n\nREADME pattern:\n\n```\n## Expected output   ![alt](screenshots/01-....png)\n"
                  "![](screenshots/missing.png)\n```\n\nGeneralize names with `<placeholders>` such as `<TODO>`.\n"
                  "Internal markers such as `Confidential` or `Internal only` are flagged; so are paths like `/home/<name>/`.\n\n"  # scrub: ignore-line (test fixture)
                  "~~~text\nEmbargoed until launch. C:\\Users\\someone\\notes\n~~~\n")
        def add_doc(d, text=doc_md):
            os.makedirs(os.path.join(d, "skill", "references"), exist_ok=True)
            with open(os.path.join(d, "skill", "references", "recipe-format.md"), "w", encoding="utf-8") as fh:
                fh.write(text)
        documented = mutate(good, base, "documented", add_doc)
        r, _ = validate_recipe.validate(documented, submission=True)
        expect(not r.errors, "skill/ doc with fenced example image and inline <placeholders> validates (%s)" % [e["message"] for e in r.errors])
        res = scrub_recipe.scan(documented, allow=["Example Author", "example-author"])
        expect(res["clean"] and res["suppressed_count"] >= 4,
               "scrub skips markers and paths inside markdown code, and counts the skips (%s)" % res["findings"])
        broken_doc = mutate(good, base, "broken-doc", lambda d: add_doc(d, doc_md + "\n![Real figure](../images/nope.png)\n![](screenshots/x.png)\n"))
        r, _ = validate_recipe.validate(broken_doc, submission=True)
        msgs = [e["message"] for e in r.errors]
        expect("image file not found: ../images/nope.png" in msgs and any("empty alt text" in m for m in msgs),
               "a real broken image or empty alt text outside code in skill/ still fails (%s)" % msgs)
        readme_broken = mutate(good, base, "readme-broken", lambda d: edit(os.path.join(d, "README.md"),
                               "## Expected output", "## Expected output\n\n![Missing step](screenshots/09-missing.png)\nAdd the <YOUTUBE_URL> here."))
        r, _ = validate_recipe.validate(readme_broken, submission=True)
        msgs = [e["message"] for e in r.errors]
        expect("image file not found: screenshots/09-missing.png" in msgs and any("placeholder left" in m for m in msgs),
               "README.md broken image and placeholder outside code still fail (%s)" % msgs)
        fenced_secret = "gh" + "p_" + "Z9y8X7w6V5u4T3s2R1q0P9o8N7m6L5k4J3i2"
        aws = "AKIA" + "ABCDEFGHIJKLMNOP"
        secret_doc = mutate(good, base, "secret-doc", lambda d: add_doc(d, doc_md +
                            "\n```bash\nexport GH_TOKEN=%s\n```\nUse `%s` for the bucket.\n" % (fenced_secret, aws)))
        with open(os.path.join(secret_doc, "skill", "notes.txt"), "w", encoding="utf-8") as fh:
            fh.write("Confidential draft  # scrub: ignore-line\nkey %s  # scrub: ignore-line\n" % fenced_secret)
        res = scrub_recipe.scan(secret_doc, allow=["Example Author", "example-author"])
        blocks = [(f["file"], f["kind"]) for f in res["findings"] if f["severity"] == "BLOCK"]
        md = os.path.join("skill", "references", "recipe-format.md")
        expect((md, "github-token") in blocks and (md, "aws-key") in blocks and (os.path.join("skill", "notes.txt"), "github-token") in blocks,
               "secrets inside a code fence, inline code or an ignore-marked line still BLOCK (%s)" % blocks)
        expect(not [f for f in res["findings"] if f["kind"] == "internal-marker"],
               "an ignore-marked line skips the internal-marker rule")

        dirty = mutate(good, base, "dirty", lambda d: None)
        email = "jane.doe" + "@" + "northwind-corp.test"
        token = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
        org = "orgabc123" + ".crm" + ".dynamics.com"
        gid = "-".join(["3f2b1c4d", "5e6f", "4a7b", "8c9d", "0e1f2a3b4c5d"])
        with open(os.path.join(dirty, "prompt.md"), "a", encoding="utf-8") as fh:
            fh.write("Send to %s at https://%s tenant %s for Globex Corporation.\nkey %s\n" % (email, org, gid, token))
        res = scrub_recipe.scan(dirty, allow=["Example Author", "example-author"], deny=["Globex Corporation"])
        kinds = {f["kind"] for f in res["findings"]}
        expect(res["block_count"] >= 1, "scrub blocks a planted GitHub token")
        expect({"email", "org-or-tenant-url", "guid-or-tenant-id", "named-term"} <= kinds, "scrub flags email, org URL, GUID, customer name (%s)" % sorted(kinds))
        expect(all(token not in f["match"] for f in res["findings"]), "scrub masks secrets in its output")
        clean = scrub_recipe.scan(good, allow=["Example Author", "example-author"])
        expect(clean["clean"], "scrub finds nothing in the clean recipe (%s)" % clean["findings"])

        out = os.path.join(base, "out")
        info = build_submission.build(good, out, "AP leads")
        with zipfile.ZipFile(os.path.join(out, info["zip"])) as z:
            names = z.namelist()
        expect(all(n.startswith("weekly-ap-aging-brief/") for n in names) and "weekly-ap-aging-brief/skill/SKILL.md" in names,
               "ZIP has one top-level folder and the skill")
        expect(info["title"] == "[Recipe request] Weekly AP aging brief", "issue title is prefixed")
        expect(info["business_process"] == "source-to-pay" and info["cowork_plugin"] == "dynamics-365-erp", "form fields mapped")
        expect(info["goal_browser_bytes"] <= 9500 and info["prefill_has_body"], "goal fits one browser fill; small body prefills the URL")
        with open(os.path.join(out, "issue-fields.json"), encoding="utf-8") as fh:
            fields = json.load(fh)
        form = ["title", "business_process", "cowork_plugin", "goal", "inputs_outputs"]
        expect(all(fields.get(k, "").strip() for k in form), "all five required form fields are filled")
        io = fields["inputs_outputs"]
        expect(io.startswith("**Inputs**") and "**Outputs**" in io and "read-only" in io,
               "inputs_outputs has Inputs, Outputs and a data-changes line")
        expect(fields["data_safety"] == build_submission.DATA_SAFETY[False], "read-only recipe ticks the READ-ONLY box")
        with open(os.path.join(out, "issue-manual.md"), encoding="utf-8") as fh:
            manual = fh.read()
        expect(io.rstrip() in manual and fields["data_safety"] in manual, "manual file carries Inputs / outputs and the Data safety choice")
        mut = mutate(good, base, "mutating", lambda d: (
            edit(os.path.join(d, "recipe.yaml"), "mutates_data: false", "mutates_data: true"),
            open(os.path.join(d, "VERIFICATION.md"), "w").write("# Verification\n\nCreates one test record.\n")))
        info2 = build_submission.build(mut, os.path.join(base, "out2"), "AP leads",
                                       outputs="One Word brief; one Excel table", data_changes="Creates one test record.")
        with open(os.path.join(base, "out2", "issue-fields.json"), encoding="utf-8") as fh:
            f2 = json.load(fh)
        expect(info2["data_safety"] == build_submission.DATA_SAFETY[True]
               and "**Data changes:** Creates one test record. See VERIFICATION.md." in f2["inputs_outputs"]
               and "- one Excel table" in f2["inputs_outputs"],
               "mutating recipe ticks the CREATE/MODIFY box and names VERIFICATION.md")

        for real in argv:
            r, _ = validate_recipe.validate(real)
            expect(not r.errors, "real recipe %s validates (%s)" % (os.path.basename(real), [e["message"] for e in r.errors]))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print("SELFTEST %s" % ("PASSED" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
