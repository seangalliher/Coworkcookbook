#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Start a demo-video project folder with the planning, timeline and resume files.

  python3 new_project.py working/<slug> --title "<Product> - <Story>" --env-url https://<demo-org>/ \\
      --window-title "<Product>  ·  Demo environment" [--voice en-US-EmmaMultilingualNeural]
Creates captures/ audio/ notes/ proof/ deliver/ render/ stills/ and STATE.md, PRESENTER-NOTES.md
(starts with the AI-voice disclosure line), script.json, shots.json, masks.json, theme.json from
assets/templates.json. Never overwrites a file.
"""
import argparse
import json
import os
import re

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:60] or 'demo'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project')
    ap.add_argument('--title', required=True)
    ap.add_argument('--env-url', default='')
    ap.add_argument('--window-title', default='Demo environment')
    ap.add_argument('--voice', default='en-US-EmmaMultilingualNeural')
    a = ap.parse_args()
    P = a.project
    for d in ('captures', 'audio', 'notes', 'proof', 'deliver', 'render', 'stills', 'theme'):
        os.makedirs(os.path.join(P, d), exist_ok=True)
    made = []

    def put(name, text):
        dst = os.path.join(P, name)
        if os.path.exists(dst):
            return
        with open(dst, 'w', encoding='utf-8') as f:
            f.write(text)
        made.append(name)

    T = json.load(open(os.path.join(SKILL, 'assets', 'templates.json'), encoding='utf-8'))
    put('STATE.md', T['STATE.md'].replace('{TITLE}', a.title).replace('{ENV_URL}', a.env_url or '<demo environment URL>'))
    if 'PRESENTER-NOTES.md' in T:
        put('PRESENTER-NOTES.md', T['PRESENTER-NOTES.md'].replace('{TITLE}', a.title))
    sc = dict(T['script.json'])
    sc.update({'title': a.title, 'filename': slug(a.title) + '-narration', 'voice': a.voice})
    put('script.json', json.dumps(sc, indent=1, ensure_ascii=False) + '\n')
    sh = dict(T['shots.json'])
    sh['window_title'] = a.window_title
    put('shots.json', json.dumps(sh, indent=1, ensure_ascii=False) + '\n')
    for n in ('masks.json', 'theme.json'):
        put(n, json.dumps(T[n], indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({'project': P, 'created': made}, indent=1))


if __name__ == '__main__':
    main()
