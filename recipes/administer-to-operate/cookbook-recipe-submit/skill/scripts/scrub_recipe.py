#!/usr/bin/env python3
"""Privacy and safety scan of a recipe folder before it is published.

Scans every text file (and every file and folder name) for e-mail addresses,
phone numbers, GUIDs / tenant IDs, org or tenant URLs, IP addresses, secrets
(keys, tokens, passwords, connection strings), internal-use markers, and any
extra terms you pass with --deny (people, customer or org names you spotted).
Images are listed for a visual check and flagged when they carry EXIF/text
metadata. Nothing is changed; the agent fixes findings and re-runs.

Documentation-only text: in markdown, internal-marker and user-path rules skip
fenced code blocks and inline code spans, and in any file a line carrying
the marker "scrub: ignore-line", or a region opened by a "scrub:" marker ending
in "ignore-begin" and closed by one ending in "ignore-end", is skipped by those
two rules (this is how the scanner's own rule table stays out of its findings). Every skip is counted under
"suppressed" in the result. Secret (BLOCK) rules and all other REVIEW rules
always scan every line, code and marked lines included.

Usage:
  python scrub_recipe.py <folder> [--allow TERM ...] [--deny TERM ...] [--json]

Severities:  BLOCK  = secret or credential; must be removed (never waivable)
             REVIEW = must be removed or explicitly confirmed by the person
Exit code:   0 clean, 1 REVIEW findings only, 2 at least one BLOCK, 3 bad usage.

MIT License (c) 2026 Sean Galliher. See LICENSE.
"""
import json
import os
import re
import sys

TEXT_EXT = (".md", ".markdown", ".yaml", ".yml", ".txt", ".json", ".py", ".js", ".cjs", ".mjs",
            ".ts", ".html", ".htm", ".css", ".mmd", ".svg", ".csv", ".xml", ".ps1", ".sh", ".ini",
            ".toml", ".cfg", ".srt", ".vtt", "")
IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff")

# Public, expected references that are never findings.
DEFAULT_ALLOW = [
    "github.com/seangalliher/coworkcookbook", "coworkcookbook.com", "raw.githubusercontent.com/seangalliher/coworkcookbook",
    "example.com", "example.org", "contoso.com", "fabrikam.com", "learn.microsoft.com",
    "creativecommons.org", "opensource.org", "agentskills.io",
    "00000000-0000-0000-0000-000000000000",
]

BLOCK_RULES = [
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("aws-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("openai-style-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("jwt-or-bearer", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}|\bBearer\s+[A-Za-z0-9._~+/-]{20,}=*")),
    ("azure-storage-or-sas", re.compile(r"AccountKey=[A-Za-z0-9+/=]{20,}|SharedAccessSignature=[^;\s]{20,}|[?&]sig=[A-Za-z0-9%+/=]{20,}", re.I)),
    ("connection-string", re.compile(r"(?:Server|Data Source|Host)\s*=\s*[^;\s]+;[^\n]*(?:Password|Pwd|User ID|Uid)\s*=", re.I)),
    ("password-or-secret-assignment", re.compile(
        r"(?:password|passwd|pwd|client[_-]?secret|api[_-]?key|access[_-]?token|secret[_-]?key|auth[_-]?token)\s*[:=]\s*[\"']?(?!\s*(?:<|\$\{|\{\{|your|xxx|\*\*\*|example|redacted|none|null|\"\"|''))[^\s\"'<>]{8,}", re.I)),
]

REVIEW_RULES = [  # scrub: ignore-begin (the rule patterns below name the markers they look for)
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone", re.compile(r"(?<![\w.-])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{3})[\s.-]\d{3}[\s.-]\d{3,4}(?![\w.-])")),
    ("guid-or-tenant-id", re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")),
    ("org-or-tenant-url", re.compile(
        r"\b[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?:crm\d*\.dynamics\.com|operations\.dynamics\.com|dynamics\.com|sharepoint\.com|"
        r"onmicrosoft\.com|powerapps\.com|powerautomate\.com|powerbi\.com|azurewebsites\.net|blob\.core\.windows\.net|"
        r"database\.windows\.net|vault\.azure\.net|visualstudio\.com|my\.salesforce\.com|service-now\.com|"
        r"atlassian\.net|slack\.com|zendesk\.com|okta\.com)\b", re.I)),
    ("tenant-link", re.compile(r"https?://(?:dev\.azure\.com/[^/\s]+|teams\.microsoft\.com/l/\S+|1drv\.ms/\S+|"
                               r"[A-Za-z0-9-]+-my\.sharepoint\.com\S*|make\.powerapps\.com/environments/\S+|"
                               r"portal\.azure\.com/#@[^/\s]+|admin\.powerplatform\.microsoft\.com/environments/\S+)", re.I)),
    ("ip-address", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")),
    ("internal-marker", re.compile(
        r"\b(?:Microsoft (?:Highly )?Confidential|Highly Confidential|Confidential|Internal[ -]only|Internal use only|"
        r"Do not (?:distribute|share|forward)|Under NDA|NDA[- ]only|Not for (?:external|public) (?:use|distribution)|"
        r"Proprietary and confidential|Pre-?release|Embargoed)\b", re.I)),
    ("windows-user-path", re.compile(r"[A-Za-z]:\\Users\\[^\\\s]+|/Users/[^/\s]+/|/home/[^/\s]+/", re.I)),
]  # scrub: ignore-end

# Rules that documentation-only text (markdown code, ignore markers) may skip.
# Secrets are never in this set.
DOC_SKIPPABLE = {"internal-marker", "windows-user-path"}
IGNORE_LINE = "scrub: ignore-" + "line"  # split so these definitions are not markers themselves
IGNORE_BEGIN = "scrub: ignore-" + "begin"
IGNORE_END = "scrub: ignore-" + "end"
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)")


def doc_view(text, markdown):
    """Per line, the text the DOC_SKIPPABLE rules see (code and marked lines blanked)."""
    out, fence, ignoring = [], None, False
    for line in text.splitlines():
        if IGNORE_BEGIN in line:
            ignoring = True
        if ignoring or IGNORE_LINE in line:
            out.append("")
            if IGNORE_END in line:
                ignoring = False
            continue
        if markdown:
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
            line = INLINE_CODE_RE.sub(lambda c: " " * len(c.group(0)), line)
        out.append(line)
    return out


def _mask(s):
    s = s.strip()
    return s[:4] + "…" + s[-2:] if len(s) > 8 else "****"


def _allowed(match, allow):
    low = match.lower()
    return any(a and (a in low or low in a) for a in allow)


def _image_metadata(path):
    try:
        with open(path, "rb") as fh:
            head = fh.read(256 * 1024)
    except OSError:
        return []
    notes = []
    if b"Exif\x00\x00" in head or b"eXIf" in head:
        notes.append("EXIF metadata (may hold camera, GPS, author or device details)")
    if b"GPS" in head and b"Exif" in head:
        notes.append("possible GPS location data")
    for chunk in (b"tEXt", b"iTXt", b"zTXt"):
        if chunk in head and head.startswith(b"\x89PNG"):
            notes.append("PNG text chunk (%s) - may hold author or software details" % chunk.decode())
            break
    if b"<x:xmpmeta" in head:
        notes.append("XMP metadata block")
    return notes


def scan(folder, allow=(), deny=()):
    allow = [a.lower() for a in list(DEFAULT_ALLOW) + list(allow) if a]
    deny = [d for d in deny if d and d.strip()]
    findings, images, scanned = [], [], 0
    suppressed = []

    def add(sev, kind, rel, line, text, raw):
        findings.append({"severity": sev, "kind": kind, "file": rel, "line": line,
                         "match": _mask(raw) if sev == "BLOCK" else raw.strip()[:120],
                         "context": ("" if sev == "BLOCK" else text.strip()[:200])})

    def scan_text(rel, text, line_offset=0, markdown=False):
        lines = text.splitlines()
        docs = doc_view(text, markdown)
        for n, (line, doc) in enumerate(zip(lines, docs), 1 + line_offset):
            for kind, rx in BLOCK_RULES:
                for m in rx.finditer(line):
                    add("BLOCK", kind, rel, n, line, m.group(0))
            for kind, rx in REVIEW_RULES:
                if kind in DOC_SKIPPABLE:
                    hits = {m.group(0) for m in rx.finditer(line)} - {m.group(0) for m in rx.finditer(doc)}
                    for h in sorted(hits):
                        if not _allowed(h, allow):
                            suppressed.append({"kind": kind, "file": rel, "line": n, "match": h.strip()[:120]})
                for m in rx.finditer(doc if kind in DOC_SKIPPABLE else line):
                    raw = m.group(0)
                    if _allowed(raw, allow):
                        continue
                    if kind == "ip-address" and re.match(r"^\d+\.\d+\.\d+\.\d+$", raw) and line.strip().startswith(("version", "min_plugin_version")):
                        continue
                    add("REVIEW", kind, rel, n, line, raw)
            for term in deny:
                if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", line, re.I) and not _allowed(term, allow):
                    add("REVIEW", "named-term", rel, n, line, term)

    root = os.path.abspath(folder)
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d != ".git"]
        for name in dn + fn:
            rel = os.path.relpath(os.path.join(dp, name), root)
            scan_text("(name) " + rel, name)
        for f in fn:
            path = os.path.join(dp, f)
            rel = os.path.relpath(path, root)
            ext = os.path.splitext(f)[1].lower()
            if ext in IMG_EXT:
                images.append(rel)
                for note in _image_metadata(path):
                    findings.append({"severity": "REVIEW", "kind": "image-metadata", "file": rel, "line": 0,
                                     "match": note, "context": "strip metadata (re-save the image) before submitting"})
                continue
            if ext in TEXT_EXT or os.path.getsize(path) < 512 * 1024:
                try:
                    with open(path, encoding="utf-8") as fh:
                        text = fh.read()
                except (UnicodeDecodeError, OSError):
                    if ext not in TEXT_EXT:
                        findings.append({"severity": "REVIEW", "kind": "binary-file", "file": rel, "line": 0,
                                         "match": f, "context": "binary file cannot be scanned; check it or remove it"})
                    continue
                scanned += 1
                scan_text(rel, text, markdown=ext in (".md", ".markdown"))
            else:
                findings.append({"severity": "REVIEW", "kind": "binary-file", "file": rel, "line": 0,
                                 "match": f, "context": "binary file cannot be scanned; check it or remove it"})
    blocks = sum(1 for x in findings if x["severity"] == "BLOCK")
    reviews = len(findings) - blocks
    return {
        "folder": root,
        "text_files_scanned": scanned,
        "images_to_view": images,
        "block_count": blocks,
        "review_count": reviews,
        "clean": not findings,
        "findings": findings,
        "suppressed_count": len(suppressed),
        "suppressed": suppressed,
        "reminder": "Every image must be opened and looked at for visible names, e-mails, avatars, tenant or org "
                    "URLs, customer data and notifications. Text scanning cannot see inside pictures.",
    }


def _collect(argv, flag):
    out, take = [], False
    for a in argv:
        if a.startswith("--"):
            take = a == flag
            continue
        if take:
            out.append(a)
    return out


def main(argv):
    pos = []
    for a in argv:
        if a.startswith("--"):
            break
        pos.append(a)
    if len(pos) != 1 or not os.path.isdir(pos[0]):
        print(__doc__)
        return 3
    res = scan(pos[0], allow=_collect(argv, "--allow"), deny=_collect(argv, "--deny"))
    if "--json" in argv:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        status = "CLEAN" if res["clean"] else ("BLOCKED" if res["block_count"] else "NEEDS REVIEW")
        print("%s: %d BLOCK, %d REVIEW, %d text files scanned" % (status, res["block_count"], res["review_count"], res["text_files_scanned"]))
        for f in res["findings"]:
            print("  %-6s %-26s %s:%s  %s" % (f["severity"], f["kind"], f["file"], f["line"], f["match"]))
        if res["suppressed_count"]:
            print("Skipped as documentation (code or scrub-ignore markers; secrets are never skipped): %d" % res["suppressed_count"])
        print("Images to view: %s" % (", ".join(res["images_to_view"]) or "none"))
    return 2 if res["block_count"] else (1 if res["review_count"] else 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
