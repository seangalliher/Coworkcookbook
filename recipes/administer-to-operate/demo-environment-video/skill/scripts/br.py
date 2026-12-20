# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Single-attempt browser step runner for core-RunScript (copy to .aether/scripts/br.py).

Runs a list of steps against the local browser, saves each step's DOM text and screenshot to disk,
resolves node ids by regex, and STOPS AT THE FIRST ERROR, so a bad step costs one failed call
(in observed use the browser tolerates about 20 failed actions per user turn, shared with sub-agents;
not a documented limit). No retries.

args:
{"out": "working/<slug>/notes",                     # where <save>.dom.txt / <save>.webp go
 "title": "Capture the work list", "intent": {"category": "other", "reason": "Capturing demo screens"},
 "vars": {"tab": 123},
 "steps": [
   {"do": [{"action": "get_dom"}], "save": "w00_dom"},
   {"find": {"filter": "aria-label=\"Filter\""}, "required": true},          # regex -> node id var
   {"find": {"row": "Contoso Ltd>>1"}},                       # match line, take the node_id 1 line below
   {"do": [{"action": "dom_click", "node_id": "{filter}"}, {"action": "wait", "seconds": 1},
           {"action": "get_screenshot"}], "save": "w01_filter", "shot_to": "working/<slug>/captures/w01_filter.webp"},
   {"grep": "(?i)saved|error", "max": 10},
   {"sleep": 2}]}
A step with "optional": true does not stop the run on error. navigate_to / create_tab / select_tab
must be the only action in their step. The result lists per-step url, saved files, found ids and errors.
"""
import json, os, re, shutil, time
from aether_tools import args, log, set_result, tools

A = args()
OUT = A.get('out', 'working/demo-video/notes')
os.makedirs(OUT, exist_ok=True)
INTENT = A.get('intent') or {'category': 'other', 'reason': 'Capturing screens in the demo environment'}
TITLE = A.get('title', 'Capture demo screens')
V = dict(A.get('vars', {}))
RES = []
last_dom = ''
last_url = ''


def blocks(r):
    c = getattr(r, 'content', None)
    if c is None:
        p = getattr(r, 'payload', None)
        if isinstance(p, dict):
            c = p.get('content', [])
        elif isinstance(p, str):
            c = [{'text': p}]
    return c or []


def parse(r):
    dom, shot, url, err = None, None, None, None
    if r is None:
        return dom, shot, url, 'no result'
    if getattr(r, 'is_error', False):
        err = (getattr(r, 'text', '') or str(getattr(r, 'payload', '')))[:400]
    for c in blocks(r):
        if not isinstance(c, dict) or 'text' not in c:
            continue
        t = c['text']
        try:
            o = json.loads(t)
        except Exception:
            if 'error' in t.lower() and not err:
                err = t[:400]
            continue
        if isinstance(o, dict):
            if o.get('type') == 'image_file':
                shot = o.get('file_path')
            if isinstance(o.get('dom'), dict):
                dom = o['dom'].get('domText')
                url = o['dom'].get('url')
            if isinstance(o.get('browserState'), dict):
                url = url or o['browserState'].get('url')
    return dom, shot, url, err


def sub(x):
    if isinstance(x, str):
        return re.sub(r'\{(\w+)\}', lambda m: V.get(m.group(1), m.group(0)), x)
    if isinstance(x, list):
        return [sub(i) for i in x]
    if isinstance(x, dict):
        return {k: sub(v) for k, v in x.items()}
    return x


def call(actions):
    """Single attempt: every failed browser call counts toward a per-turn failure budget."""
    try:
        r = tools.simple_browser.browser_actions(actions=actions, intention=INTENT, step_title=TITLE)
        return parse(r)
    except Exception as ex:
        return (None, None, None, str(ex)[:400])


abort = False
for i, st in enumerate(A.get('steps', [])):
    if abort:
        break
    rec = {'i': i}
    if 'do' in st:
        acts = sub(st['do'])
        missing = [a.get('node_id') for a in acts if isinstance(a.get('node_id'), str) and '{' in a.get('node_id')]
        if missing:
            rec['error'] = 'unresolved %s' % missing
            RES.append(rec)
            if st.get('required', True):
                abort = True
            continue
        d, s, u, e = call(acts)
        if d:
            last_dom = d
        if u:
            last_url = u
        rec['url'] = (u or '')[-120:]
        if e:
            rec['error'] = e
            if not st.get('optional'):
                abort = True
        name = st.get('save')
        if name and d:
            open(os.path.join(OUT, name + '.dom.txt'), 'w').write(d)
            rec['dom'] = name
        if name and s and os.path.exists(s):
            dst = os.path.join(OUT, name + '.webp') if not st.get('shot_to') else st['shot_to']
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(s, dst)
            rec['shot'] = dst
    if 'find' in st:
        found = {}
        lines_all = last_dom.splitlines()
        for k, pat in st['find'].items():
            nid = None
            off = 0
            if '>>' in pat:
                pat, off = pat.rsplit('>>', 1)
                off = int(off)
            for li, line in enumerate(lines_all):
                if re.search(pat, line):
                    tgt = lines_all[li + off] if 0 <= li + off < len(lines_all) else ''
                    m = re.search(r'node_id=([0-9a-f]{8})', tgt)
                    if m:
                        nid = m.group(1)
                        break
            if nid:
                V[k] = nid
            found[k] = nid
        rec['found'] = found
        if st.get('required') and not all(found.values()):
            abort = True
    if 'grep' in st:
        pat = st['grep']
        flags = 0
        if pat.startswith('(?i)'):
            pat, flags = pat[4:], re.I
        lines = [l.strip()[:220] for l in last_dom.splitlines() if re.search(pat, l, flags)]
        rec['grep'] = lines[:st.get('max', 15)]
    if 'sleep' in st:
        time.sleep(st['sleep'])
    RES.append(rec)

set_result({'results': RES, 'vars': V, 'last_url': last_url[-150:]})
