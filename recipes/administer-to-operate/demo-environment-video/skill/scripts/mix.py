#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Original music bed (synthesized in code: no samples, no third-party material) and the mix.

  python3 mix.py music <seconds> P/audio/music_bed.wav      # soft pad chords, 48 kHz stereo, -18 dBFS peak
  python3 mix.py mix --project P [--under 20] [--lift 5]
`mix` reads P/audio/narration_master.wav and P/audio/music_bed.wav (from `mix.py music`); writes
P/audio/narration_music_mix.wav. The bed sits about --under LU below the voice and lifts by up
to --lift dB in longer pauses. Prints the measured loudness and true peak of the mix; it should
stay at -14 LUFS (+/-0.5) and <= -1.5 dBTP. If not, lower the bed (raise --under) and rerun.
"""
import argparse
import json
import os
import shutil
import subprocess  # nosec B404 - local ffmpeg only, no shell

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, sosfilt

FF = next((f for f in ('/opt/venv/bin/ffmpeg', '/opt/ffmpeg/bin/ffmpeg') if os.path.exists(f)), shutil.which('ffmpeg') or 'ffmpeg')


SR = 48000


def note(f, dur, amp, rng):
    t = np.arange(int(dur * SR)) / SR
    det = [1.0, 1.0035, 0.9968]
    sig = np.zeros_like(t)
    for d in det:
        ph = rng.uniform(0, 2 * np.pi)
        sig += np.sin(2 * np.pi * f * d * t + ph) + 0.18 * np.sin(2 * np.pi * 2 * f * d * t + ph) + 0.06 * np.sin(2 * np.pi * 3 * f * d * t)
    att, rel = 1.6, 2.2
    env = np.minimum(1, t / att) * np.minimum(1, np.maximum(0, (dur - t) / rel))
    return sig * env * amp / len(det)


def music(seconds, out):
    rng = np.random.default_rng(11)
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],   # Cmaj9
        [110.00, 164.81, 196.00, 246.94, 261.63],   # Am9
        [87.31, 174.61, 220.00, 261.63, 246.94],    # Fmaj7#11-ish
        [98.00, 146.83, 196.00, 220.00, 293.66],    # Gsus2
    ]
    bar = 8.0
    n = int((seconds + 4) * SR)
    left = np.zeros(n)
    right = np.zeros(n)
    i = 0
    t0 = 0.0
    while t0 < seconds + 2:
        ch = chords[i % len(chords)]
        for j, f in enumerate(ch):
            seg = note(f, bar + 2.0, 0.22 if j == 0 else 0.14, rng)
            a = int(t0 * SR)
            b = min(n, a + len(seg))
            pan = 0.5 + 0.35 * np.sin(j * 1.7 + i)
            left[a:b] += seg[:b - a] * (1 - pan)
            right[a:b] += seg[:b - a] * pan
        t0 += bar
        i += 1
    sos = butter(2, 1800, 'low', fs=SR, output='sos')
    left, right = sosfilt(sos, left), sosfilt(sos, right)
    ir_t = np.arange(int(2.8 * SR)) / SR
    ir = rng.normal(0, 1, len(ir_t)) * np.exp(-ir_t / 0.9)
    ir /= np.sqrt((ir ** 2).sum())
    wl = fftconvolve(left, ir)[:n]
    wr = fftconvolve(right, ir[::-1].copy())[:n]
    left, right = 0.7 * left + 0.5 * wl, 0.7 * right + 0.5 * wr
    st = np.stack([left, right], 1)[: int(seconds * SR)]
    fade = int(3.0 * SR)
    st[:fade] *= np.linspace(0, 1, fade)[:, None]
    st[-fade:] *= np.linspace(1, 0, fade)[:, None]
    st *= 10 ** (-18 / 20) / np.abs(st).max()
    wavfile.write(out, SR, st.astype(np.float32))
    print(out, seconds)


def read(path):
    sr, x = wavfile.read(path)
    x = x.astype(np.float32)
    if np.abs(x).max() > 2:
        x = x / 32768.0
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    return sr, x


def lufs(path):
    r = subprocess.run([FF, '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)  # nosec B603
    t = r.stderr
    i = t.rfind('Integrated loudness:')
    integ = float(t[i:].split('I:')[1].split('LUFS')[0])
    j = t.rfind('True peak:')
    tp = float(t[j:].split('Peak:')[1].split('dBFS')[0])
    return integ, tp


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    mu = sub.add_parser('music')
    mu.add_argument('seconds', type=float)
    mu.add_argument('out')
    mx = sub.add_parser('mix')
    mx.add_argument('--project', required=True)
    mx.add_argument('--under', type=float, default=20.0)
    mx.add_argument('--lift', type=float, default=5.0)
    a = ap.parse_args()
    if a.cmd == 'music':
        music(a.seconds, a.out)
        return
    ad = os.path.join(a.project, 'audio')
    sr, v = read(os.path.join(ad, 'narration_master.wav'))
    _, m = read(os.path.join(ad, 'music_bed.wav'))
    n = len(v)
    m = m[:n] if len(m) >= n else np.pad(m, ((0, n - len(m)), (0, 0)))
    tmp = os.path.join(ad, '_music_tmp.wav')
    wavfile.write(tmp, sr, (np.clip(m, -1, 1) * 32767).astype(np.int16))
    m_i, _ = lufs(tmp)
    os.remove(tmp)
    v_i, v_tp = lufs(os.path.join(ad, 'narration_master.wav'))
    base_db = (v_i - a.under) - m_i
    mono = np.abs(v).mean(axis=1)
    hop = sr // 100
    env = np.sqrt(np.maximum(uniform_filter1d(mono[: len(mono) // hop * hop].reshape(-1, hop).mean(axis=1) ** 2, 30), 0))
    active = maximum_filter1d((env > 0.01).astype(np.float32), 120)   # hold 1.2 s after speech
    lift = 1.0 - uniform_filter1d(active, 80)                         # 0.8 s glide
    lift_db = np.repeat(lift * a.lift, hop)
    lift_db = np.pad(lift_db, (0, max(0, n - len(lift_db))), mode='edge')[:n]
    g = 10 ** ((base_db + lift_db) / 20.0)
    g = g * np.minimum(1, np.arange(n) / (1.5 * sr)) * np.minimum(1, (n - np.arange(n)) / (3.0 * sr))
    mix = v + m * g[:, None]
    out = os.path.join(ad, 'narration_music_mix.wav')
    wavfile.write(out, sr, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    i, tp = lufs(out)
    ok = abs(i - v_i) <= 0.5 and tp <= -1.5
    print(json.dumps({'voice': [v_i, v_tp], 'music_gain_db': round(base_db, 2), 'mix': [i, tp], 'ok': ok}))
    print(out)


if __name__ == '__main__':
    main()
