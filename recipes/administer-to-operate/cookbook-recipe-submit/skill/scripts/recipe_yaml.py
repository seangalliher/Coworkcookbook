"""Minimal, stdlib-only YAML reader for Cowork Cookbook recipe.yaml files.

Supports the subset recipe files use: nested block mappings and sequences,
"- key: value" list items, block scalars (| |- |+ > >- >+), single- and
double-quoted scalars, flow lists/maps ([a, b], {k: v}), comments, booleans,
null, integers and floats. Dates stay strings (validate them by pattern).
Raises YAMLError with a line number on anything it cannot read.

MIT License (c) 2026 Sean Galliher. See LICENSE.
"""
import json
import re

__all__ = ["YAMLError", "load"]


class YAMLError(ValueError):
    pass


_KEY_RE = re.compile(r"""^("(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^\s'"#\[\]{},&*!|>%@`-][^#]*?|-[^\s#][^#]*?)\s*:(?:\s+|$)(.*)$""")


def _first(s):
    """First character of s, or a NUL sentinel when s is empty."""
    return s[0] if s else "\0"


def _strip_comment(s):
    out, q, i = [], None, 0
    while i < len(s):
        c = s[i]
        if q:
            out.append(c)
            if q == '"' and c == "\\" and i + 1 < len(s):
                out.append(s[i + 1])
                i += 2
                continue
            if c == q:
                q = None
        else:
            if c in "\"'" and (i == 0 or s[i - 1] in " [{,:"):
                q = c
            elif c == "#" and (i == 0 or s[i - 1] in " \t"):
                break
            out.append(c)
        i += 1
    return "".join(out).rstrip()


def _split_top(s, sep=","):
    parts, depth, q, cur, i = [], 0, None, [], 0
    while i < len(s):
        c = s[i]
        if q:
            cur.append(c)
            if q == '"' and c == "\\" and i + 1 < len(s):
                cur.append(s[i + 1])
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
            cur.append(c)
        elif c in "[{":
            depth += 1
            cur.append(c)
        elif c in "]}":
            depth -= 1
            cur.append(c)
        elif c == sep and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    tail = "".join(cur).strip()
    if tail or parts:
        parts.append(tail)
    return [p for p in parts if p != ""]


def _scalar(s, lineno):
    s = s.strip()
    if s == "":
        return None
    if s[0] == '"':
        end, i = None, 1
        while i < len(s):
            if s[i] == "\\":
                i += 2
                continue
            if s[i] == '"':
                end = i
                break
            i += 1
        if end is None:
            raise YAMLError("line %d: unterminated double-quoted string" % lineno)
        if s[end + 1:].strip():
            raise YAMLError("line %d: text after closing quote" % lineno)
        try:
            return json.loads(s[: end + 1])
        except ValueError:
            return s[1:end]
    if s[0] == "'":
        i, buf = 1, []
        while i < len(s):
            if s[i] == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                if s[i + 1:].strip():
                    raise YAMLError("line %d: text after closing quote" % lineno)
                return "".join(buf)
            buf.append(s[i])
            i += 1
        raise YAMLError("line %d: unterminated single-quoted string" % lineno)
    if s[0] == "[":
        if not s.endswith("]"):
            raise YAMLError("line %d: unterminated flow sequence" % lineno)
        return [_scalar(p, lineno) for p in _split_top(s[1:-1])]
    if s[0] == "{":
        if not s.endswith("}"):
            raise YAMLError("line %d: unterminated flow mapping" % lineno)
        out = {}
        for p in _split_top(s[1:-1]):
            m = _KEY_RE.match(p + " ")
            if not m:
                raise YAMLError("line %d: bad flow mapping entry %r" % (lineno, p))
            out[_key(m.group(1), lineno)] = _scalar(m.group(2), lineno)
        return out
    if s[0] in "&*!%@`|>":
        raise YAMLError("line %d: unsupported YAML syntax %r" % (lineno, s[:20]))
    low = s.lower()
    if low in ("true", "yes", "on") and s in ("true", "True", "TRUE"):
        return True
    if low in ("false",) and s in ("false", "False", "FALSE"):
        return False
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"[-+]?\d+", s):
        return int(s)
    if re.fullmatch(r"[-+]?(\d+\.\d*|\.\d+)([eE][-+]?\d+)?", s):
        return float(s)
    return s


def _key(raw, lineno):
    raw = raw.strip()
    if _first(raw) in "\"'":
        return _scalar(raw, lineno)
    return raw


class _Parser:
    def __init__(self, text):
        if "\t" in text.replace("\t\n", "\n"):
            for n, ln in enumerate(text.splitlines(), 1):
                if ln[: len(ln) - len(ln.lstrip())].find("\t") >= 0:
                    raise YAMLError("line %d: tab used for indentation" % n)
        self.lines = text.splitlines()
        self.i = 0

    def skip(self):
        while self.i < len(self.lines):
            s = self.lines[self.i].strip()
            if s == "" or s.startswith("#") or (s in ("---", "...") and self.lines[self.i].startswith(s)):
                self.i += 1
                continue
            break

    @staticmethod
    def indent(line):
        return len(line) - len(line.lstrip(" "))

    @staticmethod
    def is_item(s):
        return s == "-" or s.startswith("- ")

    def parse(self):
        self.skip()
        if self.i >= len(self.lines):
            return None
        first = self.lines[self.i]
        if self.indent(first):
            raise YAMLError("line %d: document must start at column 0" % (self.i + 1))
        val = self.block(0)
        self.skip()
        if self.i < len(self.lines):
            raise YAMLError("line %d: unexpected content (check indentation)" % (self.i + 1))
        return val

    def block(self, ind):
        self.skip()
        s = self.lines[self.i].strip()
        if self.is_item(s):
            return self.seq(ind)
        if _KEY_RE.match(s + " "):
            return self.mapping(ind)
        val = self.plain(s, ind)
        return val

    def plain(self, s, ind):
        lineno = self.i + 1
        self.i += 1
        if _first(s) in "|>":
            return self.block_scalar(s, ind, lineno)
        val = _scalar(_strip_comment(s), lineno)
        return self.continuation(val, ind, s)

    def continuation(self, val, ind, raw):
        if not isinstance(val, str) or _first(raw.strip()) in "\"'[{":
            return val
        parts = [val]
        while True:
            self.skip()
            if self.i >= len(self.lines) or self.indent(self.lines[self.i]) <= ind:
                break
            nxt = self.lines[self.i].strip()
            if _KEY_RE.match(nxt + " ") or self.is_item(nxt):
                raise YAMLError("line %d: unexpected indentation" % (self.i + 1))
            parts.append(_strip_comment(nxt))
            self.i += 1
        return " ".join(parts)

    def mapping(self, ind):
        out = {}
        while True:
            self.skip()
            if self.i >= len(self.lines):
                break
            line = self.lines[self.i]
            cur = self.indent(line)
            if cur < ind:
                break
            if cur > ind:
                raise YAMLError("line %d: unexpected indentation" % (self.i + 1))
            s = line.strip()
            if self.is_item(s):
                break
            m = _KEY_RE.match(s + " ")
            if not m:
                raise YAMLError("line %d: expected 'key: value'" % (self.i + 1))
            lineno = self.i + 1
            key = _key(m.group(1), lineno)
            if key in out:
                raise YAMLError("line %d: duplicate key %r" % (lineno, key))
            self.i += 1
            out[key] = self.value(m.group(2).rstrip(), ind, lineno)
        return out

    def value(self, rest, ind, lineno):
        rest = rest.strip()
        if _first(rest) in "|>":
            return self.block_scalar(rest, ind, lineno)
        rest_nc = _strip_comment(rest)
        if rest_nc == "":
            self.skip()
            if self.i < len(self.lines):
                nl = self.lines[self.i]
                ni = self.indent(nl)
                if ni > ind or (ni == ind and self.is_item(nl.strip())):
                    return self.block(ni)
            return None
        val = _scalar(rest_nc, lineno)
        return self.continuation(val, ind, rest_nc)

    def seq(self, ind):
        out = []
        while True:
            self.skip()
            if self.i >= len(self.lines):
                break
            line = self.lines[self.i]
            cur = self.indent(line)
            s = line.strip()
            if cur != ind or not self.is_item(s):
                if cur > ind:
                    raise YAMLError("line %d: unexpected indentation" % (self.i + 1))
                break
            item = s[1:].lstrip()
            lineno = self.i + 1
            if item == "" or item.startswith("#"):
                self.i += 1
                self.skip()
                if self.i < len(self.lines) and self.indent(self.lines[self.i]) > ind:
                    out.append(self.block(self.indent(self.lines[self.i])))
                else:
                    out.append(None)
            elif _KEY_RE.match(item + " ") and _first(item) not in "[{":
                col = cur + (len(s) - len(item))
                self.lines[self.i] = " " * col + item
                out.append(self.mapping(col))
            elif self.is_item(item):
                col = cur + (len(s) - len(item))
                self.lines[self.i] = " " * col + item
                out.append(self.seq(col))
            else:
                self.i += 1
                if _first(item) in "|>":
                    out.append(self.block_scalar(item, cur, lineno))
                else:
                    nc = _strip_comment(item)
                    out.append(self.continuation(_scalar(nc, lineno), cur, nc))
        return out

    def block_scalar(self, header, ind, lineno):
        header = _strip_comment(header)
        m = re.fullmatch(r"([|>])([-+]?)(\d?)([-+]?)", header)
        if not m:
            raise YAMLError("line %d: bad block scalar header %r" % (lineno, header))
        style, chomp = m.group(1), (m.group(2) or m.group(4))
        raw = []
        block_ind = int(m.group(3)) + ind if m.group(3) else None
        while self.i < len(self.lines):
            ln = self.lines[self.i]
            if ln.strip() == "":
                raw.append("")
                self.i += 1
                continue
            li = self.indent(ln)
            if block_ind is None:
                if li <= ind:
                    break
                block_ind = li
            if li < block_ind:
                break
            raw.append(ln[block_ind:])
            self.i += 1
        # trailing blank lines belong to chomping
        trail = 0
        while raw and raw[-1] == "":
            raw.pop()
            trail += 1
        if style == "|":
            body = "\n".join(raw)
        else:
            paras, cur = [], []
            for r in raw:
                if r == "":
                    paras.append(" ".join(cur))
                    cur = []
                elif r.startswith(" "):
                    if cur:
                        paras.append(" ".join(cur))
                        cur = []
                    paras.append(r)
                else:
                    cur.append(r)
            paras.append(" ".join(cur))
            body = "\n".join(p for p in paras) if len(paras) > 1 else paras[0]
        if chomp == "-" or not raw:
            return body
        if chomp == "+":
            return body + "\n" * (trail + 1)
        return body + "\n"


def load(text):
    """Parse recipe-style YAML text into Python objects (dict/list/str/int/float/bool/None)."""
    if text.startswith("\ufeff"):
        text = text[1:]
    return _Parser(text).parse()


if __name__ == "__main__":
    import sys

    with open(sys.argv[1], encoding="utf-8") as fh:
        print(json.dumps(load(fh.read()), indent=2, ensure_ascii=False))
