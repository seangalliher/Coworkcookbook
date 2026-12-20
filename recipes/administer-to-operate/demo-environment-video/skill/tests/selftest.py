#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Offline end-to-end self-test (no browser, no narration tool): synthetic captures and a synthetic
tone "narration" go through the whole pipeline and every gate. Takes a few minutes.

  python3 $SKILL/tests/selftest.py --out working/dev-selftest [--quick]
--quick skips the full render (stills, sheet, captions, mix, thumbnail and ZIP only).
"""
import argparse
import json
import os
import shutil
import subprocess  # nosec B404 - runs this skill's own scripts and node, no shell
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(SKILL, 'scripts')
PY = sys.executable
RES = []


def run(name, args, ok_codes=(0,)):
    r = subprocess.run(args, capture_output=True, text=True)  # nosec B603
    ok = r.returncode in ok_codes
    RES.append({'step': name, 'status': 'PASS' if ok else 'FAIL', 'tail': (r.stdout + r.stderr)[-400:] if not ok else ''})
    print(('PASS ' if ok else 'FAIL ') + name, flush=True)
    return r


def _font(size):
    for f in ('/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def fake_capture(path, title, rows, hl=None):
    """A plain synthetic app screen (anti-aliased text, like a real browser capture)."""
    im = Image.new('RGB', (1024, 768), (243, 242, 241))
    d = ImageDraw.Draw(im)
    d.font = _font(14)
    d.rectangle((0, 0, 1024, 48), fill=(0, 32, 80))
    d.text((16, 16), 'Contoso CRM', fill=(255, 255, 255))
    d.ellipse((983, 8, 1016, 41), fill=(200, 120, 60))          # "avatar" to be masked
    d.rectangle((0, 48, 40, 768), fill=(230, 229, 228))
    d.text((60, 70), title, fill=(20, 20, 20))
    d.rectangle((330, 58, 380, 80), outline=(0, 90, 158), width=2)
    d.text((338, 62), 'Filter', fill=(0, 90, 158))
    for i, r in enumerate(rows):
        y = 150 + i * 52
        d.rectangle((56, y, 1000, y + 44), fill=(255, 255, 255), outline=(220, 220, 220))
        d.text((70, y + 14), r, fill=(30, 30, 30))
    if hl:
        d.rectangle(hl, outline=(16, 124, 16), width=3)
    im.save(path, quality=95)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='working/dev-selftest')
    ap.add_argument('--quick', action='store_true')
    a = ap.parse_args()
    P = os.path.abspath(a.out)
    if os.path.exists(P):            # never delete: use a fresh folder next to it
        import time
        P = '%s-%d' % (P, int(time.time()))
    run('new_project', [PY, os.path.join(S, 'new_project.py'), P, '--title', 'Contoso CRM - Selftest',
                        '--window-title', 'Contoso CRM  ·  Demo environment'])
    cap = os.path.join(P, 'captures')
    rows = ['Call: Northwind renewal (fictional)', 'Email: Fabrikam pilot recap (fictional)', 'Task: Adatum pricing (fictional)']
    fake_capture(os.path.join(cap, 'c01_full.webp'), 'My work list', rows)
    fake_capture(os.path.join(cap, 'c02_filtered.webp'), 'My work list - Phone calls', rows[:1])
    fake_capture(os.path.join(cap, 'c03_record.webp'), 'Northwind renewal', ['Est. close date 3/31/2027', 'Next step: pricing review'])
    fake_capture(os.path.join(cap, 'c04_prompt.webp'), 'Assistant', ['Which deals closing this quarter are at risk?'])
    fake_capture(os.path.join(cap, 'c05_answer.webp'), 'Assistant', ['Which deals closing this quarter are at risk?', 'Answer: Northwind renewal, no activity in 21 days', 'Source: 3 records'], hl=(320, 330, 980, 560))
    fake_capture(os.path.join(cap, 'c06_saved.webp'), 'Northwind renewal - Saved', ['Est. close date 3/31/2027', 'Next step: send pricing options'])
    # synthetic timed narration: a tone burst per phrase, with the script's pauses
    sc = json.load(open(os.path.join(P, 'script.json')))
    sr, t, phrases, sig = 48000, sc['lead_in'], [], []
    rng = np.random.default_rng(3)
    i = 0
    for turn in sc['turns']:
        for k, ph in enumerate(turn['phrases']):
            dur = 0.9 + 0.035 * len(ph['speak'])
            phrases.append({'i': i, 'turn': turn['id'], 'speak': ph['speak'], 'text': ph.get('caption', ph['speak']),
                            'start': round(t, 3), 'end': round(t + dur, 3)})
            i += 1
            t += dur + ph.get('pause_after', 0.18)
        t += sc['turn_pause']
    total = round(t + sc['tail'], 3)
    x = np.zeros(int(total * sr), np.float32)
    for p in phrases:
        a0, a1 = int(p['start'] * sr), int(p['end'] * sr)
        tt = np.arange(a1 - a0) / sr
        env = np.minimum(1, np.minimum(tt, tt[::-1]) / 0.03) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * tt) ** 2)
        x[a0:a1] = (0.3 * np.sin(2 * np.pi * 190 * tt) + 0.05 * rng.normal(size=len(tt))) * env
    ad = os.path.join(P, 'audio')
    wavfile.write(os.path.join(ad, 'narration_timed.wav'), sr, (x * 32767).astype(np.int16))
    json.dump({'duration': total, 'lead_in': sc['lead_in'], 'tail': sc['tail'], 'phrases': phrases,
               'turns': [tu['id'] for tu in sc['turns']]}, open(os.path.join(ad, 'phrases.json'), 'w'), indent=1)
    run('audio master', [PY, os.path.join(S, 'audio.py'), 'master', '--project', P])
    run('captions_split', [PY, os.path.join(S, 'captions_split.py'), P])
    run('music bed', [PY, os.path.join(S, 'mix.py'), 'music', str(total), os.path.join(ad, 'music_bed.wav')])
    run('mix', [PY, os.path.join(S, 'mix.py'), 'mix', '--project', P])
    F = [PY, os.path.join(S, 'film.py'), '--project', P]
    srt = [f for f in os.listdir(os.path.join(P, 'deliver')) if f.endswith('.srt')]
    run('srt -> cues', [PY, os.path.join(S, 'captions_split.py'), P, '--from-srt', os.path.join(P, 'deliver', srt[0]) if srt else 'missing.srt'])
    run('contact sheet', F + ['--sheet'])
    run('stills', F + ['--stills', '2,8,14'])
    title = sc['title']
    dl = os.path.join(P, 'deliver')
    run('thumbnail', F + ['--thumbnail', os.path.join(dl, title + ' - Thumbnail.jpg'), '--kicker', 'Contoso CRM',
                          '--title', "A seller's morning", '--lines', 'Work list  ·  Assistant',
                          '--card', 'captures/c05_answer.webp:300,300,1000,600:outline=320,330,980,560'])
    if not a.quick:
        run('render', F + ['--render', os.path.join(P, 'render', 'video.mp4'), '--segments', '4'])
        run('ref stills', F + ['--stills', '3,9,15', '--ref', os.path.join(P, 'stills', 'ref')])
        mp4 = os.path.join(dl, title + ' (1440p).mp4')
        run('mux', [PY, os.path.join(S, 'video.py'), 'mux', '--video', os.path.join(P, 'render', 'video.mp4'),
                    '--audio', os.path.join(ad, 'narration_music_mix.wav'), '--out', mp4])
        # a PSNR WARN (not FAIL) can occur on synthetic screens; real captures measure about 40 dB
        run('verify', [PY, os.path.join(S, 'verify.py'), mp4, '--ref', os.path.join(P, 'stills', 'ref'), '--loudness', '-14',
                       '--json', os.path.join(P, 'proof', 'verify.json')])
        z = os.path.join(dl, title + ' - Package.zip')
        files = [mp4] + [os.path.join(dl, f) for f in os.listdir(dl) if f.endswith(('.srt', '.jpg'))]
        run('zip stored', [PY, os.path.join(S, 'package.py'), 'zip', '--out', z] + files)
        run('zip byte-compare', [PY, os.path.join(S, 'package.py'), 'check', z, '--master', mp4])
        r = run('scenes suggest', [PY, os.path.join(S, 'player.py'), 'suggest', '--project', P])
        open(os.path.join(P, 'scenes.json'), 'w').write(r.stdout)
        run('clean render', F + ['--no-captions', '--render', os.path.join(P, 'render', 'clean.mp4'), '--segments', '4'])
        run('player build', [PY, os.path.join(S, 'player.py'), 'build', '--project', P, '--video', os.path.join(P, 'render', 'clean.mp4'),
                             '--scenes', os.path.join(P, 'scenes.json'), '--out', os.path.join(P, 'player'), '--width', '1280'])
        if shutil.which('node'):
            run('player headless check', ['node', os.path.join(S, 'player_check.cjs'), os.path.join(P, 'player')])
    ok = all(x['status'] == 'PASS' for x in RES)
    print(json.dumps({'status': 'PASS' if ok else 'FAIL', 'steps': RES}, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
