# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""SRT captions from phrase timings, splitting long sentences at clause breaks.

Each sentence-phrase that cannot fit 2 lines x 42 characters is split at commas into chunks that
do; a chunk boundary is placed at the speech pause (in narration_timed.wav) nearest to the
syllable-proportional estimate. Then captions.build() applies the cue rules (2 lines x 42 chars).
Writes P/deliver/<Title> - Captions.srt and P/cues.json (burned-in captions for film.py).

  python3 captions_split.py P
  python3 captions_split.py P --from-srt "P/deliver/<Title> - Captions.srt"   # edited SRT -> P/cues.json
"""
import json, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import audio as A
import captions as C

P = sys.argv[1]
if '--from-srt' in sys.argv:
    txt = open(sys.argv[sys.argv.index('--from-srt') + 1], encoding='utf-8').read().strip()
    out_cues = []
    for block in re.split(r'\n\s*\n', txt):
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        m = re.match(r'(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)', lines[1])
        a0 = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000
        b0 = int(m[5]) * 3600 + int(m[6]) * 60 + int(m[7]) + int(m[8]) / 1000
        out_cues.append({'start': a0, 'end': b0, 'text': '\n'.join(lines[2:])})
    json.dump(out_cues, open(os.path.join(P, 'cues.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(len(out_cues), 'cues ->', os.path.join(P, 'cues.json'))
    sys.exit(0)
doc = json.load(open(os.path.join(P, 'audio', 'phrases.json')))
ph = doc['phrases']
sr, x = A.load_wav(os.path.join(P, 'audio', 'narration_timed.wav'))
db, hop = A.envelope(x, sr)
sil = A.silences(db, hop, -42, 0.12)
pauses = [((a + b) / 2) for a, b in sil]


def chunks(text, maxc=42):
    if C.two_lines(text, maxc) and (len(text) <= 70 or ',' not in text):
        return [text]
    parts = re.split(r'(?<=,)\s+', text)
    best = None
    n = len(parts)
    # try every split into 2..4 consecutive groups; pick balanced groups that fit
    import itertools
    for k in range(1, min(4, n)):  # up to 4 groups
        for cuts in itertools.combinations(range(1, n), k):
            idx = (0,) + cuts + (n,)
            groups = [' '.join(parts[idx[i]:idx[i + 1]]) for i in range(len(idx) - 1)]
            if not all(C.two_lines(g, maxc) for g in groups):
                continue
            score = len(groups) * 100 + max(len(g) for g in groups) - min(len(g) for g in groups)
            if best is None or score < best[0]:
                best = (score, groups)
    if best is None:
        if C.two_lines(text, maxc):
            return [text]
        raise SystemExit('cannot split: ' + text)
    return best[1]


sub = []
for p in ph:
    cs = chunks(p['text'])
    if len(cs) == 1:
        sub.append(dict(p))
        continue
    spk = re.split(r'(?<=,)\s+', p['speak'])
    # syllable shares from the caption chunks (same clause count as the speak form)
    syl = [A.syllables(c) for c in cs]
    tot = sum(syl)
    t0, t1 = p['start'], p['end']
    bounds = [t0]
    acc = 0
    for s in syl[:-1]:
        acc += s
        est = t0 + (t1 - t0) * acc / tot
        near = [q for q in pauses if t0 + 0.3 < q < t1 - 0.3]
        b = min(near, key=lambda q: abs(q - est)) if near and min(abs(q - est) for q in near) < 0.9 else est
        bounds.append(b)
    bounds.append(t1)
    for i, c in enumerate(cs):
        sub.append({'i': p['i'], 'turn': p['turn'], 'text': c, 'start': round(bounds[i] + (0.0 if i == 0 else 0.08), 3),
                    'end': round(bounds[i + 1] - (0.0 if i == len(cs) - 1 else 0.08), 3)})

for k, s_ in enumerate(sub):
    s_.setdefault('caption', s_['text'])
cues = C.build(sub, doc['duration'], groups=[[k] for k in range(len(sub))])
title = json.load(open(os.path.join(P, 'script.json')))['title']
out = os.path.join(P, 'deliver', '%s - Captions.srt' % title)
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w', encoding='utf-8').write(C.to_srt(cues))
json.dump([{'start': round(a, 3), 'end': round(b, 3), 'text': '\n'.join(l)} for a, b, l in cues],
          open(os.path.join(P, 'cues.json'), 'w'), indent=1, ensure_ascii=False)
json.dump(sub, open(os.path.join(P, 'audio', 'subphrases.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps(C.stats(cues)))
print(out)
