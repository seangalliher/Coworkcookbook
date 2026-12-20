#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Offline click-through scene player: per-scene silent clips + one index.html (no network, no sign-in).

The presenter talks over it live: each scene plays once and stops; Next/Prev (or the arrow keys)
change scenes, CC toggles captions, Notes shows presenter cues, F (or the button) plays the clip
full screen, Esc returns.

  # 1. a caption-free render (captions are an overlay in the player)
  python3 film.py --project P --no-captions --render P/render/clean.mp4
  # 2. scene list: suggest from the chapter cards in shots.json, then edit say/look notes
  python3 player.py suggest --project P > P/scenes.json
  # 3. build P/player/ (index.html, media/, posters/, START HERE.txt)
  python3 player.py build --project P --video P/render/clean.mp4 --scenes P/scenes.json --out P/player
  # 4. test offline in headless Chromium, then zip (stored) with package.py zip --dir P/player
  node player_check.cjs P/player

scenes.json: {"title": "...", "subtitle": "...", "label": "...",
              "scenes": [{"title": "...", "app": "...", "start": 0.0, "end": 12.3,
                          "say": "presenter talking point", "look": "what to point at"}]}
"""
import argparse
import html
import json
import os
import shutil
import subprocess  # nosec B404 - local ffmpeg only, no shell
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
FF = next((f for f in ('/opt/venv/bin/ffmpeg', '/opt/ffmpeg/bin/ffmpeg') if os.path.exists(f)), shutil.which('ffmpeg') or 'ffmpeg')


def ff(args):
    r = subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y'] + args, capture_output=True, text=True)  # nosec B603
    if r.returncode:
        raise SystemExit('ffmpeg failed: ' + r.stderr[-800:])


def suggest(project):
    sys.argv += ['--project', project]
    sys.path.insert(0, HERE)
    import film
    shots, total = film.build()
    scenes, cur = [], None
    for s in shots:
        if s.kind in ('title', 'chapter', 'end') or cur is None:
            if cur:
                cur['end'] = round(s.t0, 3)
            cur = {'title': s.d.get('b') or (s.d.get('chapter') or {}).get('headline', 'Scene'),
                   'app': s.d.get('a', '') if s.kind != 'chapter' else '', 'start': round(s.t0, 3),
                   'say': s.d.get('c', ''), 'look': ''}
            scenes.append(cur)
        if s.kind == 'screen' and s.d.get('chapter'):
            cur['app'] = cur['app'] or s.d['chapter'].get('kicker', '')
            cur['look'] = cur['look'] or s.d['chapter'].get('body', '')
    cur['end'] = round(total, 3)
    title = next((s.d.get('b') for s in shots if s.kind == 'title'), 'Demo')
    print(json.dumps({'title': title, 'subtitle': '', 'label': 'Demo walkthrough', 'scenes': scenes}, indent=1, ensure_ascii=False))


def cues_for(project, t0, t1):
    p = os.path.join(project, 'cues.json')
    if not os.path.exists(p):
        return []
    out = []
    for c in json.load(open(p, encoding='utf-8')):
        if c['end'] > t0 and c['start'] < t1:
            out.append([round(max(0, c['start'] - t0), 3), round(min(t1, c['end']) - t0, 3), c['text']])
    return out


def build(a):
    sys.argv += ['--project', a.project]
    sys.path.insert(0, HERE)
    import film
    enc = film.encoder()
    doc = json.load(open(a.scenes, encoding='utf-8'))
    for d in ('media', 'posters'):
        os.makedirs(os.path.join(a.out, d), exist_ok=True)
    chapters = []
    for i, sc in enumerate(doc['scenes']):
        n = '%02d' % (i + 1)
        clip, poster = 'media/%s.mp4' % n, 'posters/%s.jpg' % n
        dur = sc['end'] - sc['start']
        ff(['-ss', '%.3f' % sc['start'], '-i', a.video, '-t', '%.3f' % dur, '-an',
            '-vf', 'scale=%d:%d:flags=lanczos,format=yuv420p' % (a.width, a.width * 9 // 16)] + enc +
           ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart',
            os.path.join(a.out, clip)])
        ff(['-ss', '%.3f' % min(sc['start'] + 1.0, sc['end'] - 0.1), '-i', a.video, '-frames:v', '1',
            '-vf', 'scale=1280:720:flags=lanczos', '-q:v', '3', os.path.join(a.out, poster)])
        chapters.append({'title': sc['title'], 'app': sc.get('app', ''), 'say': sc.get('say', ''),
                         'look': sc.get('look', ''), 'clip': clip, 'poster': poster,
                         'cc': cues_for(a.project, sc['start'], sc['end'])})
        print('scene', n, sc['title'], '%.1f s' % dur, flush=True)
    tpl = open(os.path.join(os.path.dirname(HERE), 'assets', 'player-template.html'), encoding='utf-8').read()
    page = (tpl.replace('{{TITLE}}', html.escape(doc.get('title', 'Demo')))
               .replace('{{SUBTITLE}}', html.escape(doc.get('subtitle', '')))
               .replace('{{LABEL}}', html.escape(doc.get('label', 'Demo walkthrough')))
               .replace('/*{{CHAPTERS}}*/[]', json.dumps(chapters, ensure_ascii=False).replace('</', '<\\/')))
    open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8').write(page)
    open(os.path.join(a.out, 'START HERE.txt'), 'w', encoding='utf-8').write(
        '%s - OFFLINE CLICK-THROUGH PLAYER\n\n'
        'Extract the whole ZIP into one folder, then open index.html in a current desktop browser\n'
        '(Edge or Chrome). Keep media/ and posters/ next to index.html. No network or sign-in is needed.\n'
        'The clips are silent so you can talk over them.\n\n'
        'Start presentation plays scene 1. Each scene stops at its end and waits for you.\n'
        'Next / Previous or the Right / Left arrow keys change scenes; Home returns to the cover.\n'
        'Space plays or pauses. CC toggles captions. Notes shows presenter talking points.\n'
        'F or "Full-screen video" fills the screen with the clip; F or Esc returns.\n' % doc.get('title', 'Demo').upper())
    print(json.dumps({'out': a.out, 'scenes': len(chapters)}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('suggest')
    s.add_argument('--project', required=True)
    b = sub.add_parser('build')
    b.add_argument('--project', required=True)
    b.add_argument('--video', required=True)
    b.add_argument('--scenes', required=True)
    b.add_argument('--out', required=True)
    b.add_argument('--width', type=int, default=1920)
    a = ap.parse_args()
    if a.cmd == 'suggest':
        suggest(a.project)
    else:
        build(a)


if __name__ == '__main__':
    main()
