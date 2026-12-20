#!/usr/bin/env python3
"""Validate a Cowork Cookbook recipe folder before it is submitted.

Stdlib only (no jsonschema, no PyYAML needed). Mirrors the cookbook's
recipe.yaml schema (additionalProperties: false) and the repo's content rules:
folder layout, slugs, screenshots or YouTube link, image alt text,
VERIFICATION.md when mutates_data is true, and Cowork custom-skill limits.

Usage:
  python validate_recipe.py <recipe-folder> [--json] [--submission]

  --submission  also require status: draft (what the cookbook expects from
                contributors) and flag leftover placeholders as errors.

Exit code: 0 = pass (warnings allowed), 1 = errors found, 2 = bad usage.

MIT License (c) 2026 Sean Galliher. See LICENSE.
"""
import datetime
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # the skill folder may be read-only; keep it clean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recipe_yaml import YAMLError, load  # noqa: E402

PROCESS_AREAS = [
    "acquire-to-dispose", "administer-to-operate", "case-to-resolution", "concept-to-market",
    "design-to-retire", "forecast-to-plan", "hire-to-retire", "inventory-to-deliver",
    "order-to-cash", "plan-to-produce", "project-to-profit", "prospect-to-quote",
    "record-to-report", "service-to-deliver", "source-to-pay", "work-management",
]
PLUGINS = ["dynamics-365-erp", "dynamics-365-cs", "dynamics-365-sales", "fabric-iq",
           "monday-com", "miro", "prezi", "none"]
OOTB_SKILLS = ["Word", "Excel", "PowerPoint", "PDF", "Email", "Scheduling", "Calendar Management",
               "Meetings", "Daily Briefing", "Enterprise Search", "Deep Research",
               "Communications", "Adaptive Cards"]
RECIPE_TYPES = ["prompt", "prompt+skill", "prompt+blueprint"]
DIFFICULTIES = ["beginner", "intermediate", "advanced"]
GENERATED_BY = ["copilot", "human"]
STATUSES = ["draft", "verified"]
LICENSES = ["CC-BY-4.0", "CC0-1.0", "MIT"]

REQUIRED = ["id", "title", "summary", "plugin", "process_tags", "recipe_type", "difficulty",
            "mutates_data", "generated_by", "reviewed_by", "status", "license", "uses_skills",
            "authors", "created", "version"]
OPTIONAL = ["business_value", "prerequisites", "youtube", "min_plugin_version", "deprecated",
            "deprecated_reason", "blueprint", "last_verified_on", "verified_against_cowork_build"]
ALLOWED = set(REQUIRED + OPTIONAL)

ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,78}[a-z0-9])?$")
KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TAG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*$")
GH_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
YT_RE = re.compile(r"^https://(?:www\.|m\.)?(?:youtube\.com|youtu\.be|youtube-nocookie\.com)/\S+$")
IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HTML_IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
ALT_ATTR_RE = re.compile(r"\balt\s*=\s*(\"([^\"]*)\"|'([^']*)')", re.I)
PLACEHOLDER_RE = re.compile(r"<(?:YOUTUBE_URL|RECIPE_URL|TODO|TBD|PLACEHOLDER)[^>]*>|\bTODO\b|\bTBD\b|\bLOREM IPSUM\b", re.I)

SKILL_MAX_COMPANIONS = 20
SKILL_MAX_TOTAL = 10 * 1024 * 1024
SKILL_MAX_SKILLMD = 1024 * 1024
SKILL_DESC_MAX = 1024
JUNK = {".DS_Store", "Thumbs.db", "desktop.ini"}


class Report:
    def __init__(self):
        self.errors, self.warnings, self.checks = [], [], 0

    def err(self, where, msg):
        self.errors.append({"where": where, "message": msg})

    def warn(self, where, msg):
        self.warnings.append({"where": where, "message": msg})

    def check(self, cond, where, msg, warn=False):
        self.checks += 1
        if not cond:
            (self.warn if warn else self.err)(where, msg)
        return cond


def _is_date(v):
    if not isinstance(v, str) or not DATE_RE.match(v):
        return False
    try:
        datetime.date.fromisoformat(v)
        return True
    except ValueError:
        return False


def _len_ok(r, data, key, lo, hi, required=True):
    v = data.get(key)
    if v is None:
        if required:
            r.err("recipe.yaml:" + key, "missing")
        return
    if not isinstance(v, str):
        r.err("recipe.yaml:" + key, "must be a string")
        return
    n = len(v.strip())
    r.check(lo <= n <= hi, "recipe.yaml:" + key, "length %d, must be %d-%d characters" % (n, lo, hi))


def _files(root):
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".git")]
        for f in fn:
            out.append(os.path.join(dp, f))
    return sorted(out)


def check_yaml(r, folder):
    path = os.path.join(folder, "recipe.yaml")
    if not os.path.isfile(path):
        if os.path.isfile(os.path.join(folder, "recipe.yml")):
            r.err("recipe.yml", "rename to recipe.yaml")
        else:
            r.err("recipe.yaml", "missing")
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            data = load(fh.read())
    except (YAMLError, UnicodeDecodeError) as e:
        r.err("recipe.yaml", "cannot parse: %s" % e)
        return None
    if not isinstance(data, dict):
        r.err("recipe.yaml", "top level must be a mapping")
        return None

    for k in data:
        r.check(k in ALLOWED, "recipe.yaml:" + str(k), "unknown key (schema allows no extra properties)")
    for k in REQUIRED:
        r.check(k in data and data[k] is not None, "recipe.yaml:" + k, "required key missing")

    rid = data.get("id")
    if rid is not None:
        r.check(isinstance(rid, str) and bool(ID_RE.match(rid)), "recipe.yaml:id",
                "must be kebab-case, 3-80 chars, matching ^[a-z0-9](?:[a-z0-9-]{1,78}[a-z0-9])?$")
        if isinstance(rid, str):
            r.check("--" not in rid, "recipe.yaml:id", "avoid double hyphens in slugs", warn=True)
    _len_ok(r, data, "title", 3, 120)
    _len_ok(r, data, "summary", 10, 280)
    _len_ok(r, data, "business_value", 10, 500, required=False)

    for key, allowed in (("plugin", PLUGINS), ("recipe_type", RECIPE_TYPES), ("difficulty", DIFFICULTIES),
                         ("generated_by", GENERATED_BY), ("status", STATUSES), ("license", LICENSES)):
        if key in data:
            r.check(data[key] in allowed, "recipe.yaml:" + key, "must be one of %s (got %r)" % (allowed, data[key]))

    tags = data.get("process_tags")
    if tags is not None:
        if r.check(isinstance(tags, list) and len(tags) >= 1, "recipe.yaml:process_tags", "must be a list with at least one tag"):
            r.check(len(set(map(str, tags))) == len(tags), "recipe.yaml:process_tags", "tags must be unique")
            for t in tags:
                if r.check(isinstance(t, str) and bool(TAG_RE.match(t)), "recipe.yaml:process_tags",
                           "bad tag %r (lowercase kebab segments separated by /)" % (t,)):
                    r.check(t.split("/")[0] in PROCESS_AREAS, "recipe.yaml:process_tags",
                            "tag %r must start with one of the 16 process areas" % t)

    for key in ("mutates_data", "deprecated"):
        if key in data:
            r.check(isinstance(data[key], bool), "recipe.yaml:" + key, "must be true or false")
    if data.get("deprecated") is True:
        r.check(isinstance(data.get("deprecated_reason"), str) and data["deprecated_reason"].strip() != "",
                "recipe.yaml:deprecated_reason", "required when deprecated is true")

    if "reviewed_by" in data:
        r.check(isinstance(data["reviewed_by"], str) and bool(GH_RE.match(data["reviewed_by"])),
                "recipe.yaml:reviewed_by", "must be a GitHub handle")
    if "created" in data:
        r.check(_is_date(data["created"]), "recipe.yaml:created", "must be a quoted date \"YYYY-MM-DD\"")
    if "version" in data:
        r.check(isinstance(data["version"], str) and bool(SEMVER_RE.match(data["version"])),
                "recipe.yaml:version", "must be a quoted x.y.z string, e.g. \"1.0.0\"")
    if "min_plugin_version" in data:
        r.check(isinstance(data["min_plugin_version"], str), "recipe.yaml:min_plugin_version", "must be a string")

    if data.get("status") == "verified":
        r.check(_is_date(data.get("last_verified_on")), "recipe.yaml:last_verified_on",
                "required (YYYY-MM-DD) when status is verified")
        r.check(isinstance(data.get("verified_against_cowork_build"), str) and data.get("verified_against_cowork_build", "").strip() != "",
                "recipe.yaml:verified_against_cowork_build", "required when status is verified")

    authors = data.get("authors")
    if authors is not None:
        if r.check(isinstance(authors, list) and len(authors) >= 1, "recipe.yaml:authors", "must be a list with at least one author"):
            for a in authors:
                if not r.check(isinstance(a, dict), "recipe.yaml:authors", "each author must be a mapping {github, name}"):
                    continue
                r.check(set(a) <= {"github", "name"}, "recipe.yaml:authors", "author allows only github and name")
                r.check(isinstance(a.get("github"), str) and bool(GH_RE.match(a.get("github", ""))),
                        "recipe.yaml:authors", "author github handle missing or invalid: %r" % (a.get("github"),))
                if "name" in a:
                    r.check(isinstance(a["name"], str) and a["name"].strip() != "", "recipe.yaml:authors", "name must be a non-empty string")

    us = data.get("uses_skills")
    if us is not None:
        if r.check(isinstance(us, dict), "recipe.yaml:uses_skills", "must be a mapping with ootb, plugin, custom"):
            r.check(set(us) <= {"ootb", "plugin", "custom"}, "recipe.yaml:uses_skills", "only ootb, plugin and custom are allowed")
            for sub in ("ootb", "plugin", "custom"):
                v = us.get(sub, [])
                if not r.check(isinstance(v, list), "recipe.yaml:uses_skills." + sub, "must be a list ([] when empty)"):
                    continue
                for item in v:
                    if sub == "ootb":
                        r.check(item in OOTB_SKILLS, "recipe.yaml:uses_skills.ootb", "%r is not one of %s" % (item, OOTB_SKILLS))
                    elif sub == "plugin":
                        ok = isinstance(item, dict) and set(item) == {"plugin", "action"} and all(isinstance(item[k], str) and item[k] for k in item)
                        r.check(ok, "recipe.yaml:uses_skills.plugin", "each entry needs exactly {plugin, action} strings: %r" % (item,))
                    else:
                        r.check(isinstance(item, str) and bool(KEBAB_RE.match(item)), "recipe.yaml:uses_skills.custom", "custom skill slug must be kebab-case: %r" % (item,))

    for key in ("prerequisites", "youtube"):
        v = data.get(key)
        if v is None:
            continue
        if r.check(isinstance(v, list), "recipe.yaml:" + key, "must be a list"):
            for item in v:
                r.check(isinstance(item, str) and item.strip() != "", "recipe.yaml:" + key, "entries must be non-empty strings")
                if key == "youtube" and isinstance(item, str):
                    r.check(bool(YT_RE.match(item)), "recipe.yaml:youtube", "not an https YouTube URL: %r" % item)

    if data.get("recipe_type") == "prompt+blueprint" or "blueprint" in data:
        bp = data.get("blueprint")
        if r.check(isinstance(bp, dict), "recipe.yaml:blueprint", "required for prompt+blueprint: {mermaid, image, inputs}"):
            r.check(set(bp) <= {"mermaid", "image", "inputs"}, "recipe.yaml:blueprint", "only mermaid, image, inputs allowed")
            mm, im = bp.get("mermaid"), bp.get("image")
            if r.check(isinstance(mm, str) and mm.endswith(".mmd"), "recipe.yaml:blueprint.mermaid", "must be a *.mmd path"):
                r.check(os.path.isfile(os.path.join(folder, mm)), "recipe.yaml:blueprint.mermaid", "file not found: %s" % mm)
            if r.check(isinstance(im, str) and im.lower().endswith((".png", ".svg")), "recipe.yaml:blueprint.image", "must be a *.png or *.svg path"):
                r.check(os.path.isfile(os.path.join(folder, im)), "recipe.yaml:blueprint.image", "file not found: %s" % im)
            inputs = bp.get("inputs")
            if r.check(isinstance(inputs, list), "recipe.yaml:blueprint.inputs", "must be a list of {name, value, description?}"):
                for it in inputs:
                    ok = isinstance(it, dict) and {"name", "value"} <= set(it) <= {"name", "value", "description"}
                    r.check(ok, "recipe.yaml:blueprint.inputs", "bad input entry %r" % (it,))
    return data


FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)")


def mask_code(text):
    """Return the lines of a markdown text with code blanked out.

    Fenced code blocks (``` or ~~~, closed by a fence of the same character and
    at least the same length) become empty lines, and inline code spans become
    spaces, so line numbers and columns stay the same. Examples of image syntax
    or <placeholders> shown as code are documentation, not content.
    """
    out, fence = [], None
    for line in text.splitlines():
        m = FENCE_RE.match(line)
        if fence is None and m:
            fence = m.group(1)
            out.append("")
            continue
        if fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not line.strip()[len(m.group(1)):].strip():
                fence = None
            out.append("")
            continue
        out.append(INLINE_CODE_RE.sub(lambda c: " " * len(c.group(0)), line))
    return out


def check_markdown(r, folder, submission):
    """Image alt text, image paths and placeholders in recipe markdown.

    Code (fenced blocks and inline spans) is skipped everywhere. Every real image
    needs alt text and an existing file. Placeholders are checked in the recipe's
    own documents (README.md, prompt.md, VERIFICATION.md and any other markdown
    outside skill/); a bundled skill's docs legitimately describe placeholders.
    """
    for path in _files(folder):
        if not path.lower().endswith((".md", ".markdown")):
            continue
        rel = os.path.relpath(path, folder)
        in_skill = rel.replace(os.sep, "/").split("/")[0] == "skill"
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except UnicodeDecodeError:
            r.err(rel, "not UTF-8 text")
            continue
        for n, line in enumerate(mask_code(text), 1):
            for m in MD_IMG_RE.finditer(line):
                alt, src = m.group(1).strip(), m.group(2)
                r.check(alt != "", "%s:%d" % (rel, n), "image %s has empty alt text (CI fails on this)" % src)
                if not re.match(r"^(https?:|data:|#)", src):
                    target = os.path.normpath(os.path.join(os.path.dirname(path), src))
                    r.check(os.path.isfile(target), "%s:%d" % (rel, n), "image file not found: %s" % src)
            for tag in HTML_IMG_RE.findall(line):
                am = ALT_ATTR_RE.search(tag)
                alt = (am.group(2) or am.group(3) or "").strip() if am else ""
                r.check(alt != "", "%s:%d" % (rel, n), "<img> tag without non-empty alt text")
            if in_skill:
                continue
            for pm in PLACEHOLDER_RE.finditer(line):
                r.check(False, "%s:%d" % (rel, n), "placeholder left in text: %s" % pm.group(0), warn=not submission)


def check_skill(r, folder, data):
    sdir = os.path.join(folder, "skill")
    rtype = (data or {}).get("recipe_type")
    if not os.path.isdir(sdir):
        if rtype == "prompt+skill":
            r.err("skill/", "recipe_type prompt+skill needs a skill/ folder with SKILL.md")
        return
    if rtype != "prompt+skill":
        r.warn("skill/", "a skill/ folder is present but recipe_type is %r (use prompt+skill)" % rtype)
    names = os.listdir(sdir)
    skillmd = os.path.join(sdir, "SKILL.md")
    if "SKILL.md" not in names:
        wrong = [n for n in names if n.lower() == "skill.md"]
        r.err("skill/SKILL.md", "missing" + (" (found %s; the name must be uppercase SKILL.md)" % wrong[0] if wrong else ""))
        return
    files = _files(sdir)
    companions = [f for f in files if os.path.abspath(f) != os.path.abspath(skillmd)]
    r.check(len(companions) <= SKILL_MAX_COMPANIONS, "skill/", "%d companion files, max %d" % (len(companions), SKILL_MAX_COMPANIONS))
    total = sum(os.path.getsize(f) for f in files)
    r.check(total <= SKILL_MAX_TOTAL, "skill/", "total size %d bytes, max 10 MB" % total)
    r.check(os.path.getsize(skillmd) <= SKILL_MAX_SKILLMD, "skill/SKILL.md", "larger than 1 MB")
    for f in files:
        base = os.path.basename(f)
        r.check(base not in JUNK, os.path.relpath(f, folder), "remove OS junk file", warn=True)
    with open(skillmd, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    m = re.match(r"^\ufeff?---\r?\n(.*?)\r?\n---\s*(\r?\n|$)", text, re.S)
    if not r.check(bool(m), "skill/SKILL.md", "must start with YAML frontmatter between --- lines"):
        return
    try:
        fm = load(m.group(1))
    except YAMLError as e:
        r.err("skill/SKILL.md", "frontmatter does not parse: %s" % e)
        return
    if not r.check(isinstance(fm, dict), "skill/SKILL.md", "frontmatter must be a mapping"):
        return
    name, desc = fm.get("name"), fm.get("description")
    if r.check(isinstance(name, str) and bool(KEBAB_RE.match(name or "")) and len(name or "") <= 64,
               "skill/SKILL.md:name", "frontmatter name must be lowercase kebab-case, max 64 chars"):
        custom = ((data or {}).get("uses_skills") or {}).get("custom") or []
        r.check(name in custom, "recipe.yaml:uses_skills.custom", "list the bundled skill %r under uses_skills.custom" % name, warn=True)
    if r.check(isinstance(desc, str) and desc.strip() != "", "skill/SKILL.md:description", "frontmatter description required"):
        n = len(desc.encode("utf-16-le")) // 2
        r.check(n <= SKILL_DESC_MAX, "skill/SKILL.md:description", "%d characters; over 1024 the skill never loads" % n)
    extra = set(fm) - {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    r.check(not extra, "skill/SKILL.md", "frontmatter keys outside the Agent Skills spec: %s" % sorted(extra), warn=True)


def validate(folder, submission=False):
    r = Report()
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        r.err(folder, "not a folder")
        return r, None
    slug = os.path.basename(folder)
    r.check(bool(ID_RE.match(slug)), "folder", "folder name %r must be a kebab-case slug" % slug)
    data = check_yaml(r, folder)
    if data and isinstance(data.get("id"), str):
        r.check(data["id"] == slug, "folder", "folder name %r must equal recipe id %r" % (slug, data["id"]))
    parent = os.path.basename(os.path.dirname(folder))
    tags = (data or {}).get("process_tags") or []
    first_area = tags[0].split("/")[0] if tags and isinstance(tags[0], str) else None
    if parent in PROCESS_AREAS:
        r.check(first_area == parent, "folder", "recipe sits under %s/ but its first process tag is %r" % (parent, first_area))
    elif first_area:
        r.warn("folder", "in the repo this folder goes at recipes/%s/%s/" % (first_area, slug))

    for req in ("prompt.md", "README.md"):
        p = os.path.join(folder, req)
        if r.check(os.path.isfile(p), req, "missing"):
            r.check(os.path.getsize(p) > 20, req, "is empty or nearly empty")
    shots_dir = os.path.join(folder, "screenshots")
    shots = [f for f in _files(shots_dir) if f.lower().endswith(IMG_EXT)] if os.path.isdir(shots_dir) else []
    yt = [y for y in ((data or {}).get("youtube") or []) if isinstance(y, str) and y.strip()]
    r.check(bool(shots) or bool(yt), "screenshots/", "add at least one screenshot in screenshots/ or a YouTube link in recipe.yaml")
    for s in shots:
        b = os.path.basename(s)
        r.check(bool(re.match(r"^[a-z0-9][a-z0-9._-]*$", b)), os.path.relpath(s, folder),
                "use lowercase names without spaces for screenshots", warn=True)
        r.check(os.path.getsize(s) <= 10 * 1024 * 1024, os.path.relpath(s, folder), "image over 10 MB (GitHub attachment limit)")

    if data and data.get("mutates_data") is True:
        p = os.path.join(folder, "VERIFICATION.md")
        if r.check(os.path.isfile(p), "VERIFICATION.md", "required because mutates_data is true"):
            r.check(os.path.getsize(p) > 50, "VERIFICATION.md", "too short to describe safeguards")
    if data and submission:
        r.check(data.get("status") == "draft", "recipe.yaml:status", "submissions use status: draft; maintainers verify")
    elif data:
        r.check(data.get("status") == "draft", "recipe.yaml:status", "contributors normally submit status: draft", warn=True)

    for f in _files(folder):
        rel = os.path.relpath(f, folder)
        r.check(os.path.basename(f) not in JUNK, rel, "remove OS junk file", warn=True)
        r.check(not re.search(r"[\\\s]$|^\s", os.path.basename(f)), rel, "file name starts/ends with whitespace")
    check_markdown(r, folder, submission)
    check_skill(r, folder, data)
    return r, data


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    r, data = validate(args[0], submission="--submission" in argv)
    result = {
        "recipe": os.path.abspath(args[0]),
        "id": (data or {}).get("id"),
        "passed": not r.errors,
        "checks": r.checks,
        "errors": r.errors,
        "warnings": r.warnings,
    }
    if "--json" in argv:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("%s: %s (%d checks, %d errors, %d warnings)" % (
            result["id"] or os.path.basename(os.path.abspath(args[0])),
            "PASS" if result["passed"] else "FAIL", r.checks, len(r.errors), len(r.warnings)))
        for e in r.errors:
            print("  ERROR   %s: %s" % (e["where"], e["message"]))
        for w in r.warnings:
            print("  WARN    %s: %s" % (w["where"], w["message"]))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
