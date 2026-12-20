#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""SRT captions from the phrase timings (not speech recognition), in display form.

Rules: at most 2 lines of 42 characters; a cue starts 0.05 s before speech and ends 0.30 s
after it, clamped to the next cue minus 0.04 s; at least 1.0 s on screen; display forms
("17", "7:45", "example.com"); no line break after an article or preposition, or right
before a number. Cues never cross a turn (beat) boundary. Reports the maximum characters
per second.

  python3 captions.py --project working/<slug>            # -> deliver/<Title> - Captions.srt
  python3 captions.py --project P --out other.srt --max-chars 42
Manual grouping: add "caption_groups": [[0], [1, 2], ...] (phrase indices) to script.json.
"""
import argparse
import json
import os
import sys

WEAK_END = {'a', 'an', 'the', 'to', 'of', 'for', 'with', 'and', 'or', 'but', 'from', 'at', 'in', 'on', 'by',
            'into', 'onto', 'about', 'as', 'is', 'are', 'your', 'our', 'their', 'my', 'this', 'that', 'per', 'via'}


def _is_num(w):
    w = w.strip('.,:;!?()"\'')
    return bool(w) and (w[0].isdigit() or w[0] in '$\u00a3\u20ac')


def two_lines(s, maxc=42):
    """Split into one or two lines of <= maxc characters with good break points."""
    if len(s) <= maxc:
        return [s]
    words = s.split(' ')
    best = None
    for k in range(1, len(words)):
        a, b = ' '.join(words[:k]), ' '.join(words[k:])
        if len(a) > maxc or len(b) > maxc:
            continue
        score = abs(len(a) - len(b))
        if a[-1] in '.,:;!?':
            score -= 16
        last = words[k - 1].lower().strip('.,:;!?')
        if last in WEAK_END:
            score += 14
        if _is_num(words[k - 1]):          # keep a number with what it counts ("17 roles")
            score += 20
        if _is_num(words[k]):              # never break right before a number
            score += 20
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1] if best else None


def auto_groups(phrases, maxc=42, max_dur=6.5):
    groups = []
    cur = []
    for i, p in enumerate(phrases):
        if cur:
            prev = phrases[cur[-1]]
            text = ' '.join(phrases[j]['text'] for j in cur + [i])
            dur = p['end'] - phrases[cur[0]]['start'] + 0.35
            cur_text = ' '.join(phrases[j]['text'] for j in cur)
            sentence_end = cur_text.rstrip()[-1:] in '.?!:;'
            fits = len(text) <= 2 * maxc and two_lines(text, maxc) is not None
            ok = (p['turn'] == prev['turn'] and fits and dur <= max_dur
                  and not (sentence_end and len(cur_text) >= 24))
            if ok:
                cur.append(i)
                continue
            groups.append(cur)
        cur = [i]
    if cur:
        groups.append(cur)
    return groups


def ts(t):
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return '%02d:%02d:%02d,%03d' % (h, m, s, ms)


def build(phrases, duration, groups=None, maxc=42):
    groups = groups or auto_groups(phrases, maxc)
    flat = sorted(i for g in groups for i in g)
    if flat != list(range(len(phrases))):
        raise ValueError('caption_groups must cover every phrase index exactly once, in order')
    cues = []
    for g in groups:
        text = ' '.join(phrases[i]['text'] for i in g)
        lines = two_lines(text, maxc)
        if lines is None:
            raise ValueError('cannot fit in 2 lines of %d: %r (split the phrase in script.json)' % (maxc, text))
        cues.append([phrases[g[0]]['start'] - 0.05, phrases[g[-1]]['end'] + 0.30, lines])
    for k in range(len(cues) - 1):
        nxt = cues[k + 1][0] - 0.04
        cues[k][1] = min(cues[k][1], nxt)
        if cues[k][1] - cues[k][0] < 1.0:
            cues[k][1] = min(cues[k][0] + 1.0, nxt)
    cues[-1][1] = min(max(cues[-1][1] + 0.4, cues[-1][0] + 1.0), duration)
    return cues


def to_srt(cues):
    return '\n'.join('%d\n%s --> %s\n%s\n' % (n, ts(a), ts(b), '\n'.join(lines))
                     for n, (a, b, lines) in enumerate(cues, 1))


def stats(cues):
    return {'cues': len(cues),
            'max_line': max(len(ln) for c in cues for ln in c[2]),
            'max_lines': max(len(c[2]) for c in cues),
            'min_dur': round(min(c[1] - c[0] for c in cues), 2),
            'max_dur': round(max(c[1] - c[0] for c in cues), 2),
            'max_cps': round(max(sum(len(ln) for ln in c[2]) / (c[1] - c[0]) for c in cues), 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', required=True)
    ap.add_argument('--out', default='')
    ap.add_argument('--max-chars', type=int, default=42)
    a = ap.parse_args()
    with open(os.path.join(a.project, 'audio', 'phrases.json'), encoding='utf-8') as f:
        ph = json.load(f)
    groups = None
    sp = os.path.join(a.project, 'script.json')
    if os.path.exists(sp):
        with open(sp, encoding='utf-8') as f:
            groups = json.load(f).get('caption_groups')
    out = a.out
    if not out:
        title = 'captions'
        pj = os.path.join(a.project, 'project.json')
        if os.path.exists(pj):
            with open(pj, encoding='utf-8') as f:
                title = json.load(f).get('title', title)
        out = os.path.join(a.project, 'deliver', '%s - Captions.srt' % title)
    try:
        cues = build(ph['phrases'], ph['duration'], groups, a.max_chars)
    except ValueError as e:
        sys.exit(str(e))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(to_srt(cues))
    st = stats(cues)
    print(json.dumps({'out': out, **st}))
    if st['max_cps'] > 25:
        print('WARNING: a cue runs at %.1f characters per second; lengthen the pause after it or slow the line'
              % st['max_cps'])


if __name__ == '__main__':
    main()
