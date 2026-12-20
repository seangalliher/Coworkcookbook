#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Narration audio: TTS turns, decode, silences, phrase alignment, pauses, mastering, voice check.

Run from anywhere; --project is the video folder (working/<slug>) holding script.json and audio/.

  python3 audio.py turns  --project P [--chunk-seconds 240]   # host-PodcastGenerate turns + length budget
  python3 audio.py decode narration.mp3 P/audio/narration_src.wav          # -> 48 kHz mono WAV
  python3 audio.py join   a.wav b.wav --gap 0.4 --out P/audio/narration_src.wav   # chunked narration
  python3 audio.py analyze P/audio/narration_src.wav           # silences + F0 summary
  python3 audio.py align  --project P [--thr -42 --min 0.10]   # speech segments must equal phrases
  python3 audio.py pace   --project P                          # longer pauses -> narration_timed.wav + phrases.json
  python3 audio.py master --project P                          # highpass, compressor, 2-pass loudnorm
  python3 audio.py voice  P/audio/narration_src.wav --expect female

The voice is never altered, only the pauses between phrases. Every step writes its result to
disk, so a disconnected session resumes at the next step.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

sys.dont_write_bytecode = True   # keep the skill folder free of __pycache__
import video as V  # noqa: E402

SR = 48000


# ---------------------------------------------------------------- script
def load_script(project):
    with open(os.path.join(project, 'script.json'), encoding='utf-8') as f:
        sc = json.load(f)
    phrases = []
    for turn in sc['turns']:
        n = len(turn['phrases'])
        for k, p in enumerate(turn['phrases']):
            phrases.append({'turn': turn['id'], 'speak': p['speak'].strip(),
                            'caption': (p.get('caption') or p['speak']).strip(),
                            'pause_after': p.get('pause_after'), 'last_in_turn': k == n - 1})
    return sc, phrases


# Timing model measured on a real neural-voice narration (225 words, 40 phrases, 74.4 s finished):
# a phrase lasts about 0.242 s per spoken word - 0.07 s; the voice leaves about 0.36 s between phrases.
SEC_PER_WORD, PHRASE_OFFSET, NATURAL_GAP = 0.242, -0.07, 0.36


def estimate_timing(sc):
    """Phrase timings predicted from script.json (before narration exists), in the phrases.json shape."""
    t = float(sc.get('lead_in', 0.9)) + 0.03
    phrases, turns = [], {}
    flat = [(turn['id'], p, k == len(turn['phrases']) - 1) for turn in sc['turns'] for k, p in enumerate(turn['phrases'])]
    for i, (tid, p, last) in enumerate(flat):
        d = max(0.35, SEC_PER_WORD * len(p['speak'].split()) + PHRASE_OFFSET)
        phrases.append({'i': i, 'turn': tid, 'speak': p['speak'], 'text': p.get('caption', p['speak']),
                        'start': round(t, 3), 'end': round(t + d, 3)})
        extra = p.get('pause_after')
        if extra is None:
            extra = float(sc.get('turn_pause', 0.3)) if last else 0.0
        t += d + NATURAL_GAP + float(extra)
    dur = round(phrases[-1]['end'] + 0.05 + float(sc.get('tail', 2.6)), 3)
    for p in phrases:
        tt = turns.setdefault(p['turn'], {'start': p['start'], 'end': p['end']})
        tt['end'] = p['end']
    return {'duration': dur, 'phrases': phrases, 'turns': turns, 'estimated': True}


def syllables(text):
    n = 0
    for w in re.findall(r"[A-Za-z']+|\d+", text):
        if w.isdigit():
            n += 2 * len(w)
            continue
        groups = re.findall(r'[aeiouy]+', w.lower())
        k = len(groups)
        if w.lower().endswith('e') and k > 1 and not w.lower().endswith(('le', 'ee')):
            k -= 1
        n += max(1, k)
    return max(1, n)


def cmd_turns(a):
    sc, phrases = load_script(a.project)
    turns = []
    for t in sc['turns']:
        turns.append({'speaker': 'host', 'text': ' '.join(p['speak'].strip() for p in t['phrases'])})
    chars = sum(len(t['text']) for t in turns)
    words = sum(len(t['text'].split()) for t in turns)
    est_video = estimate_timing(sc)['duration']          # same model render.py uses for draft timing
    est_speech = words * SEC_PER_WORD
    chunks = [turns]
    if a.chunk_seconds and est_speech > a.chunk_seconds:
        chunks, cur, cur_w = [], [], 0
        for t in turns:
            w = len(t['text'].split())
            if cur and (cur_w + w) * SEC_PER_WORD > a.chunk_seconds:
                chunks.append(cur)
                cur, cur_w = [], 0
            cur.append(t)
            cur_w += w
        chunks.append(cur)
    stem = sc.get('filename') or re.sub(r'[^a-z0-9]+', '-', sc.get('title', 'narration').lower()).strip('-') + '-narration'
    calls = []
    for i, ch in enumerate(chunks):
        calls.append({'title': sc.get('title', 'Narration') + (' (part %d)' % (i + 1) if len(chunks) > 1 else ''),
                      'format': 'single_host', 'voice_host': sc.get('voice', 'en-US-AvaMultilingualNeural'),
                      'filename': stem + ('-part%d' % (i + 1) if len(chunks) > 1 else ''), 'turns': ch})
    report = {'words': words, 'chars': chars, 'est_video_s': round(est_video, 1), 'est_speech_s': round(est_speech, 1),
              'budget_words_for_est_length': int(round(est_video * 3.0)), 'phrases': len(phrases), 'calls': calls}
    warn = []
    if chars > 17000:
        warn.append('over ~17,000 spoken characters: split into chunks (--chunk-seconds 240)')
    if est_speech > 280 and len(chunks) == 1:
        warn.append('estimated speech over ~280 s: split into chunks (--chunk-seconds 240)')
    if est_video < 25 or est_video > 260:
        warn.append('estimated video %.0f s is outside 30 s - 4 min; the sweet spot is 60-90 s' % est_video)
    report['warnings'] = warn
    print(json.dumps(report, indent=1, ensure_ascii=False))


# ---------------------------------------------------------------- io
def load_wav(path):
    sr, raw = wavfile.read(path)
    x = raw.astype(np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    if np.issubdtype(raw.dtype, np.integer):
        x /= float(np.iinfo(raw.dtype).max + 1)
    return sr, x


def save_wav(path, sr, x):
    wavfile.write(path, sr, np.clip(np.round(x * 32767), -32768, 32767).astype(np.int16))


def cmd_decode(a):
    os.makedirs(os.path.dirname(os.path.abspath(a.dst)), exist_ok=True)
    V.run(['-hide_banner', '-loglevel', 'error', '-y', '-i', a.src, '-ac', '1', '-ar', str(SR),
           '-af', 'aresample=resampler=soxr', '-c:a', 'pcm_s16le', a.dst])
    sr, x = load_wav(a.dst)
    print(json.dumps({'out': a.dst, 'sr': sr, 'seconds': round(len(x) / sr, 3), 'peak': round(float(np.abs(x).max()), 3)}))


def cmd_join(a):
    parts = []
    gap = None
    for p in a.parts:
        sr, x = load_wav(p)
        if sr != SR:
            sys.exit('%s is %d Hz; decode it first' % (p, sr))
        if gap is not None:
            parts.append(gap)
        parts.append(x)
        gap = np.zeros(int(a.gap * SR))
    y = np.concatenate(parts)
    save_wav(a.out, SR, y)
    print(json.dumps({'out': a.out, 'seconds': round(len(y) / SR, 3), 'parts': len(a.parts)}))


# ---------------------------------------------------------------- analysis
def envelope(x, sr, hop=0.005, win=0.02):
    h, w = int(sr * hop), int(sr * win)
    n = max(1, 1 + (len(x) - w) // h)
    idx = np.arange(w)[None, :] + (np.arange(n) * h)[:, None]
    rms = np.sqrt((x[idx] ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-9), hop


def silences(db, hop, thr=-42.0, min_dur=0.10):
    quiet = db < thr
    out, i, n = [], 0, len(quiet)
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * hop >= min_dur:
                out.append((round(i * hop, 3), round(j * hop + 0.02, 3)))
            i = j
        else:
            i += 1
    return out


def speech_segments(x, sr, thr, min_dur):
    db, hop = envelope(x, sr)
    sil = silences(db, hop, thr, min_dur)
    dur = len(x) / sr
    segs, prev = [], 0.0
    for s0, s1 in sil:
        if s0 > prev + 1e-6:
            segs.append((prev, s0))
        prev = s1
    if prev < dur - 1e-3:
        segs.append((prev, dur))
    return [(round(a, 3), round(b, 3)) for a, b in segs if b - a >= 0.04]


def f0_track(x, sr, fmin=70, fmax=420):
    y = resample_poly(x, 1, sr // 8000) if sr % 8000 == 0 else x
    fs = 8000 if sr % 8000 == 0 else sr
    w, h = int(0.04 * fs), int(0.01 * fs)
    lo, hi = int(fs / fmax), int(fs / fmin)
    f0s = []
    win = np.hanning(w)
    for s in range(0, len(y) - w, h):
        fr = y[s:s + w]
        if np.sqrt((fr ** 2).mean()) < 0.02:
            continue
        fr = (fr - fr.mean()) * win
        ac = np.correlate(fr, fr, 'full')[len(fr) - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.45:
            f0s.append(fs / k)
    return np.array(f0s)


def voice_report(path, expect=None):
    sr, x = load_wav(path)
    f0 = f0_track(x, sr)
    if len(f0) < 20:
        return {'file': path, 'status': 'WARN', 'detail': 'too few voiced frames to judge'}
    med = float(np.median(f0))
    rep = {'file': path, 'f0_median': round(med, 1), 'f0_p10': round(float(np.percentile(f0, 10)), 1),
           'f0_p90': round(float(np.percentile(f0, 90)), 1), 'voiced_frames': int(len(f0))}
    ranges = {'female': (150, 300), 'male': (75, 160)}
    if expect in ranges:
        lo, hi = ranges[expect]
        rep['expect'] = expect
        rep['status'] = 'PASS' if lo <= med <= hi else 'FAIL'
        rep['detail'] = 'median %.0f Hz, expected %d-%d Hz for a %s voice' % (med, lo, hi, expect)
    return rep


def cmd_analyze(a):
    sr, x = load_wav(a.wav)
    db, hop = envelope(x, sr)
    sil = silences(db, hop, a.thr, a.min)
    dur = len(x) / sr
    segs = speech_segments(x, sr, a.thr, a.min)
    rep = voice_report(a.wav)
    print('duration %.3f s  sr %d  peak %.3f' % (dur, sr, float(np.abs(x).max())))
    print('silences >= %.2f s below %.0f dB: %d   speech segments: %d' % (a.min, a.thr, len(sil), len(segs)))
    print('F0 median %s Hz (p10 %s, p90 %s)' % (rep.get('f0_median'), rep.get('f0_p10'), rep.get('f0_p90')))
    for s0, s1 in sil:
        print('  silence %7.3f - %7.3f  (%.3f)' % (s0, s1, s1 - s0))


# ---------------------------------------------------------------- alignment
def _corr(segs, phrases):
    d = np.array([b - a for a, b in segs])
    s = np.array([syllables(p['speak']) for p in phrases], float)
    if len(d) < 3 or d.std() < 1e-6 or s.std() < 1e-6:
        return 1.0
    return float(np.corrcoef(d, s)[0, 1])


def _merge_extra(segs, phrases):
    """More segments than phrases (the voice paused inside a phrase): choose which pauses are
    phrase boundaries so group lengths best match the phrases' syllable counts (dynamic programming)."""
    M, N = len(segs), len(phrases)
    w = np.array([syllables(p['speak']) for p in phrases], float)
    speech = sum(b - a for a, b in segs)
    rate = speech / w.sum()
    INF = float('inf')
    cost = np.full((N + 1, M + 1), INF)
    back = np.zeros((N + 1, M + 1), int)
    cost[0, 0] = 0.0
    for j in range(1, N + 1):
        for m in range(j, M - (N - j) + 1):
            best, arg = INF, -1
            for k in range(j - 1, m):
                if cost[j - 1, k] == INF:
                    continue
                dur = sum(b - a for a, b in segs[k:m])
                c = cost[j - 1, k] + (dur - w[j - 1] * rate) ** 2
                if c < best:
                    best, arg = c, k
            cost[j, m], back[j, m] = best, arg
    groups, m = [], M
    for j in range(N, 0, -1):
        k = back[j, m]
        groups.append((segs[k][0], segs[m - 1][1]))
        m = k
    return groups[::-1]


def cmd_align(a):
    sc, phrases = load_script(a.project)
    src = os.path.join(a.project, 'audio', 'narration_src.wav')
    sr, x = load_wav(src)
    N = len(phrases)
    tried = []
    segs = speech_segments(x, sr, a.thr, a.min)
    chosen = (a.thr, a.min, segs) if len(segs) == N else None
    tried.append((a.thr, a.min, len(segs)))
    if chosen is None and not a.no_tune:
        cands = []
        for thr in (-42, -40, -44, -38, -46, -36, -48, -50, -34):
            for md in (0.10, 0.08, 0.12, 0.06, 0.15, 0.20, 0.05, 0.25):
                s2 = speech_segments(x, sr, thr, md)
                tried.append((thr, md, len(s2)))
                if len(s2) == N:
                    cands.append((_corr(s2, phrases), -abs(thr + 42) - 10 * abs(md - 0.10), thr, md, s2))
        if cands:
            cands.sort(key=lambda c: (round(c[0], 2), c[1]), reverse=True)
            corr, _, thr, md, s2 = cands[0]
            chosen = (thr, md, s2)
            print('tuned: threshold %d dB, min silence %.2f s gives %d segments' % (thr, md, N))
    note = ''
    if chosen is None and a.merge_extra:
        base = speech_segments(x, sr, a.thr, a.min)
        if len(base) > N:
            chosen = (a.thr, a.min, _merge_extra(base, phrases))
            note = 'merged %d extra pauses inside phrases (--merge-extra)' % (len(base) - N)
            print('note:', note)
    if chosen is None:
        base = speech_segments(x, sr, a.thr, a.min)
        print('NOT ALIGNED: %d phrases in script.json, %d speech segments at %.0f dB / %.2f s.' % (N, len(base), a.thr, a.min))
        if len(base) > N:
            print('The voice paused inside some phrases. Split those phrases in script.json at the pause, '
                  'or rerun with --merge-extra.')
        else:
            print('The voice ran some phrases together. Merge them in script.json (phrases that end without '
                  'a comma or period are the usual suspects), or rerun with a higher threshold / shorter --min.')
        tot = sum(syllables(p['speak']) for p in phrases)
        t_speech = sum(b - c for c, b in base) or 1.0
        acc = base[0][0] if base else 0.0
        print('\n  expected phrase starts (by syllables) vs detected segment starts:')
        for i, p in enumerate(phrases):
            near = min(base, key=lambda s: abs(s[0] - acc))[0] if base else 0.0
            print('  %2d  exp %6.2f  nearest seg %6.2f  %s' % (i, acc, near, p['speak'][:60]))
            acc += syllables(p['speak']) / tot * t_speech + 0.25
        print('\n  tried (threshold, min, segments):', ', '.join('%d/%.2f/%d' % t for t in tried[:12]), '...')
        sys.exit(2)
    thr, md, segs = chosen
    corr = _corr(segs, phrases)
    out = {'source': 'audio/narration_src.wav', 'threshold_db': thr, 'min_silence_s': md, 'phrases': N,
           'segments': [list(s) for s in segs], 'length_correlation': round(corr, 3), 'note': note}
    with open(os.path.join(a.project, 'audio', 'segments.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    rates = [syllables(p['speak']) / max(0.05, b - c) for p, (c, b) in zip(phrases, segs)]
    med = float(np.median(rates))
    print('ALIGNED: %d phrases = %d segments (threshold %d dB, min silence %.2f s, length correlation %.2f)'
          % (N, len(segs), thr, md, corr))
    for i, (p, (s0, s1), r) in enumerate(zip(phrases, segs, rates)):
        flag = '  <- check' if r > 2.0 * med or r < 0.5 * med else ''
        print('  %2d %-8s %6.2f - %6.2f  %5.2f s  %s%s' % (i, p['turn'], s0, s1, s1 - s0, p['speak'][:58], flag))
    if corr < 0.6:
        print('WARNING: segment lengths track the phrase lengths poorly (r=%.2f). Listen before pacing.' % corr)


# ---------------------------------------------------------------- pacing
def cmd_pace(a):
    sc, phrases = load_script(a.project)
    ad = os.path.join(a.project, 'audio')
    with open(os.path.join(ad, 'segments.json'), encoding='utf-8') as f:
        segs = [tuple(s) for s in json.load(f)['segments']]
    if len(segs) != len(phrases):
        sys.exit('segments.json has %d segments for %d phrases: run align again' % (len(segs), len(phrases)))
    lead = float(sc.get('lead_in', 0.9) if a.lead is None else a.lead)
    tail = float(sc.get('tail', 2.6) if a.tail is None else a.tail)
    turn_pause = float(sc.get('turn_pause', 0.3) if a.turn_pause is None else a.turn_pause)
    sr, x = load_wav(os.path.join(ad, 'narration_src.wav'))
    x = x.copy()
    dur = len(x) / sr
    extra = {}
    for i, p in enumerate(phrases[:-1]):
        e = p['pause_after'] if p['pause_after'] is not None else (turn_pause if p['last_in_turn'] else 0.0)
        if e and e > 0:
            extra[i] = float(e)

    def quietest(s, e, win=0.02):
        lo, hi, w = int((s + 0.02) * sr), int((e - 0.02) * sr), int(win * sr)
        if hi - lo <= w:
            return (s + e) / 2
        seg = x[lo:hi] ** 2
        cs = np.concatenate([[0], np.cumsum(seg)])
        k = int(np.argmin(cs[w:] - cs[:-w]))
        return (lo + k + w // 2) / sr

    fade = int(0.006 * sr)
    out = [np.zeros(int(lead * sr))]
    cursor = max(0.0, segs[0][0] - 0.03)
    shift = lead - cursor
    res = []
    for i, (s0, s1) in enumerate(segs):
        p = phrases[i]
        res.append({'i': i, 'turn': p['turn'], 'speak': p['speak'], 'text': p['caption'],
                    'start': round(s0 + shift, 3), 'end': round(s1 + shift, 3)})
        if i in extra and i + 1 < len(segs):
            c = quietest(s1, segs[i + 1][0])
            chunk = x[int(cursor * sr):int(c * sr)].copy()
            if len(chunk) > fade:
                chunk[-fade:] *= np.linspace(1, 0, fade)
            out += [chunk, np.zeros(int(extra[i] * sr))]
            cursor = c
            shift += int(extra[i] * sr) / sr
            x[int(c * sr):int(c * sr) + fade] *= np.linspace(0, 1, len(x[int(c * sr):int(c * sr) + fade]))
    chunk = x[int(cursor * sr):int(min(segs[-1][1] + 0.05, dur) * sr)].copy()
    if len(chunk) > fade:
        chunk[-fade:] *= np.linspace(1, 0, fade)
    out += [chunk, np.zeros(int(tail * sr))]
    y = np.concatenate(out)
    total = len(y) / sr
    save_wav(os.path.join(ad, 'narration_timed.wav'), sr, y)
    turns = {}
    for p in res:
        t = turns.setdefault(p['turn'], {'start': p['start'], 'end': p['end']})
        t['end'] = p['end']
    doc = {'duration': round(total, 3), 'lead_in': lead, 'tail': tail, 'extra_pauses': {str(k): v for k, v in extra.items()},
           'phrases': res, 'turns': turns}
    with open(os.path.join(ad, 'phrases.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
    words = sum(len(p['speak'].split()) for p in phrases)
    print('timed narration %.2f s (%d words, %.2f words/s, %.0f wpm over the whole video); %d pauses lengthened'
          % (total, words, words / total, words / total * 60, len(extra)))
    for p in res:
        print('  %2d %-8s %6.2f - %6.2f  %s' % (p['i'], p['turn'], p['start'], p['end'], p['text'][:60]))


# ---------------------------------------------------------------- mastering
def _loudnorm_json(stderr):
    m = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', stderr, re.S)
    if not m:
        raise RuntimeError('loudnorm printed no measurement:\n' + stderr[-800:])
    return {k: (v if k == 'normalization_type' else float(v)) for k, v in json.loads(m[-1]).items()}


def _ebur128(path):
    r = V.run(['-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], check=False)
    s = r.stderr[r.stderr.rfind('Summary:'):]
    out = {}
    for key, pat in (('I', r'I:\s+(-?[\d.]+) LUFS'), ('LRA', r'LRA:\s+(-?[\d.]+) LU'),
                     ('TP', r'True peak:\s+Peak:\s+(-?[\d.]+) dBFS')):
        mm = re.search(pat, s)
        if mm:
            out[key] = float(mm.group(1))
    return out


def cmd_master(a):
    ad = os.path.join(a.project, 'audio') if a.project else ''
    src = a.src or os.path.join(ad, 'narration_timed.wav')
    dst = a.out or os.path.join(ad, 'narration_master.wav')
    rep_path = os.path.join(os.path.dirname(os.path.abspath(dst)), 'master_report.json')
    rate, data = wavfile.read(src)
    stereo = 'pan=stereo|c0=c0|c1=c0' if data.ndim == 1 else 'anull'
    # measured as stereo, the way it plays and the way the platforms measure it
    pre = ['highpass=f=70', 'acompressor=threshold=-21dB:ratio=2.5:attack=8:release=150:knee=4', stereo]
    I, TP, LRA = a.target, a.tp, a.lra

    def chain_for(limit_db):
        lim = [] if limit_db is None else ['alimiter=limit=%.4f:attack=5:release=60:level=false' % 10 ** (limit_db / 20.0)]
        return pre + lim

    def measure(chain, lra):
        r = V.run(['-hide_banner', '-nostats', '-i', src, '-af',
                   ','.join(chain + ['loudnorm=I=%s:TP=%s:LRA=%s:print_format=json' % (I, TP, lra)]), '-f', 'null', '-'])
        return _loudnorm_json(r.stderr)

    limit_db, base_tp, attempts = None, None, []
    for attempt in range(5):
        chain = chain_for(limit_db)
        m1 = measure(chain, LRA)
        base_tp = m1['input_tp'] if base_tp is None else base_tp
        offset = I - m1['input_i']
        tp_after = m1['input_tp'] + offset
        attempts.append({'chain': ','.join(chain), 'input_i': m1['input_i'], 'input_tp': m1['input_tp'],
                         'input_lra': m1['input_lra'], 'tp_after_gain': round(tp_after, 2), 'lra_target': LRA})
        ok_tp, ok_lra = tp_after <= TP, m1['input_lra'] <= LRA
        if ok_tp and ok_lra:
            break
        if not ok_lra:   # loudness range wider than the target: raise the target so loudnorm stays linear
            LRA = float(min(20, math.ceil(m1['input_lra'] + 1)))
        if not ok_tp:    # peaks too high for the gain needed: limit them before loudnorm (light pre-compression)
            want = TP - offset - 0.5 - 0.3 * attempt
            limit_db = want if limit_db is None else min(limit_db - 0.3, want)
    if attempts[-1]['chain'] != ','.join(chain_for(limit_db)) or attempts[-1]['lra_target'] != LRA:
        chain = chain_for(limit_db)
        m1 = measure(chain, LRA)
    ln2 = ('loudnorm=I=%s:TP=%s:LRA=%s:measured_I=%.2f:measured_TP=%.2f:measured_LRA=%.2f:measured_thresh=%.2f'
           ':offset=%.2f:linear=true:print_format=json' % (I, TP, LRA, m1['input_i'], m1['input_tp'], m1['input_lra'],
                                                         m1['input_thresh'], m1['target_offset']))
    r2 = V.run(['-hide_banner', '-nostats', '-y', '-i', src, '-af', ','.join(chain + [ln2]),
                '-ar', str(SR), '-c:a', 'pcm_s16le', dst])
    m2 = _loudnorm_json(r2.stderr)
    final = _ebur128(dst)
    peak_cut = round(base_tp - limit_db, 2) if limit_db is not None else 0.0
    status = 'PASS'
    notes = []
    if m2.get('normalization_type') != 'linear':
        status = 'WARN'
        notes.append('loudnorm fell back to dynamic mode: raise --lra or compress more before loudnorm')
    if 'I' in final and abs(final['I'] - I) > 1.0:
        status = 'WARN'
        notes.append('integrated loudness %.1f LUFS is more than 1 LU from the target' % final['I'])
    if 'TP' in final and final['TP'] > TP + 0.3:
        status = 'WARN'
        notes.append('true peak %.1f dBTP is above the %.1f target' % (final['TP'], TP))
    if peak_cut > 6:
        notes.append('peaks limited by %.1f dB to stay linear: if it sounds squashed, use a gentler voice level '
                     'or accept dynamic mode' % peak_cut)
    rep = {'source': src, 'out': dst, 'target': {'I': I, 'TP': TP, 'LRA': LRA}, 'chain': ','.join(chain),
           'peak_limit_dbfs': None if limit_db is None else round(limit_db, 2), 'peak_reduction_db': peak_cut, 'attempts': attempts, 'normalization_type': m2.get('normalization_type'),
           'final': final, 'status': status, 'notes': notes}
    with open(rep_path, 'w', encoding='utf-8') as f:
        json.dump(rep, f, indent=1)
    print('mastered -> %s: %s, I %.1f LUFS, true peak %.1f dBTP, LRA %.1f LU, peaks limited %.1f dB, %s%s'
          % (dst, m2.get('normalization_type'), final.get('I', float('nan')), final.get('TP', float('nan')),
             final.get('LRA', float('nan')), peak_cut, status, ('; ' + '; '.join(notes)) if notes else ''))


def cmd_voice(a):
    rep = voice_report(a.wav, a.expect)
    print(json.dumps(rep, indent=1))
    if rep.get('status') == 'FAIL':
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    t = sub.add_parser('turns')
    t.add_argument('--project', required=True)
    t.add_argument('--chunk-seconds', type=float, default=0)
    d = sub.add_parser('decode')
    d.add_argument('src')
    d.add_argument('dst')
    j = sub.add_parser('join')
    j.add_argument('parts', nargs='+')
    j.add_argument('--gap', type=float, default=0.4)
    j.add_argument('--out', required=True)
    an = sub.add_parser('analyze')
    an.add_argument('wav')
    an.add_argument('--thr', type=float, default=-42.0)
    an.add_argument('--min', type=float, default=0.10)
    al = sub.add_parser('align')
    al.add_argument('--project', required=True)
    al.add_argument('--thr', type=float, default=-42.0)
    al.add_argument('--min', type=float, default=0.10)
    al.add_argument('--no-tune', action='store_true', help='do not search other thresholds')
    al.add_argument('--merge-extra', action='store_true', help='merge pauses inside phrases when there are too many')
    pc = sub.add_parser('pace')
    pc.add_argument('--project', required=True)
    pc.add_argument('--lead', type=float, default=None)
    pc.add_argument('--tail', type=float, default=None)
    pc.add_argument('--turn-pause', type=float, default=None)
    ms = sub.add_parser('master')
    ms.add_argument('--project', default='')
    ms.add_argument('--src', default='')
    ms.add_argument('--out', default='')
    ms.add_argument('--target', type=float, default=-14.0)
    ms.add_argument('--tp', type=float, default=-1.5)
    ms.add_argument('--lra', type=float, default=11.0)
    vo = sub.add_parser('voice')
    vo.add_argument('wav')
    vo.add_argument('--expect', choices=['female', 'male'], default=None)
    a = ap.parse_args()
    {'turns': cmd_turns, 'decode': cmd_decode, 'join': cmd_join, 'analyze': cmd_analyze, 'align': cmd_align,
     'pace': cmd_pace, 'master': cmd_master, 'voice': cmd_voice}[a.cmd](a)


if __name__ == '__main__':
    main()
