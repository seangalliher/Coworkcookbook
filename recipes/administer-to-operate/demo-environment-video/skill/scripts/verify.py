#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Verify a finished MP4 without ffprobe.

Checks: moov before mdat (faststart), no edit lists, H.264 High yuv420p at the expected size and
frame rate, BT.709 tags in the stream and the colr box, frame count = duration x fps, AAC 48 kHz
stereo, audio and video lengths match, bitrate, PSNR of sampled decoded frames against direct
renders (--ref), and loudness via ebur128 with true peak (--loudness).

  python3 verify.py "deliver/<Title> (1440p).mp4" --ref stills/ref --loudness -14
  (make the references first:  python3 render.py --stills 5,20,40 --out stills/ref)
"""
import argparse
import glob
import json
import os
import re
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True   # keep the skill folder free of __pycache__
import video as V  # noqa: E402

PASS, WARN, FAIL = 'PASS', 'WARN', 'FAIL'


def probe(path):
    """Parse `ffmpeg -i` (stderr) into a dict."""
    r = V.run(['-hide_banner', '-i', path], check=False)
    txt = r.stderr
    out = {'raw': txt}
    m = re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)', txt)
    if m:
        out['duration'] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    m = re.search(r'bitrate: (\d+) kb/s', txt)
    if m:
        out['bitrate_kbps'] = int(m.group(1))
    vl = re.search(r'Stream #\S+: Video: (.*)', txt)
    if vl:
        v = vl.group(1)
        out['video_line'] = v
        out['vcodec'] = v.split(' ')[0].strip(',')
        pm = re.search(r'\((High|Main|Baseline|Constrained Baseline|High 10)[^)]*\)', v)
        out['profile'] = pm.group(1) if pm else None
        pf = re.search(r', (yuv\w+|rgb\w+)(\(([^)]*)\))?', v)
        out['pix_fmt'] = pf.group(1) if pf else None
        out['color'] = pf.group(3) if pf and pf.group(3) else ''
        sz = re.search(r', (\d{2,5})x(\d{2,5})', v)
        if sz:
            out['size'] = (int(sz.group(1)), int(sz.group(2)))
        fr = re.search(r', ([\d.]+) fps', v)
        out['fps'] = float(fr.group(1)) if fr else None
        vb = re.search(r', (\d+) kb/s', v)
        out['video_kbps'] = int(vb.group(1)) if vb else None
    al = re.search(r'Stream #\S+: Audio: (.*)', txt)
    if al:
        a = al.group(1)
        out['audio_line'] = a
        out['acodec'] = a.split(' ')[0].strip(',')
        sr = re.search(r', (\d+) Hz', a)
        out['sample_rate'] = int(sr.group(1)) if sr else None
        out['channels'] = 'stereo' if 'stereo' in a else 'mono' if 'mono' in a else a
    return out


def decode_frame(path, n, fps, size):
    """Decode frame n as RGB (accurate seek; BT.709 TV range in, full-range RGB out)."""
    t = max(0.0, (n - 0.25) / fps)
    raw = V.run_bytes(['-hide_banner', '-loglevel', 'error', '-ss', '%.4f' % t, '-i', path, '-frames:v', '1',
                       '-vf', 'scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int,format=rgb24',
                       '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
    need = size[0] * size[1] * 3
    if len(raw) < need:
        return None
    return np.frombuffer(raw[:need], np.uint8).reshape(size[1], size[0], 3)


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return 99.0 if mse <= 1e-10 else 10 * np.log10(255.0 ** 2 / mse)


def loudness(path):
    r = V.run(['-hide_banner', '-nostats', '-i', path, '-map', '0:a:0', '-af', 'ebur128=peak=true',
               '-f', 'null', '-'], check=False)
    txt = r.stderr
    summ = txt[txt.rfind('Summary:'):] if 'Summary:' in txt else txt
    out = {}
    m = re.search(r'I:\s+(-?[\d.]+|-inf) LUFS', summ)
    if m:
        out['I'] = float(m.group(1)) if m.group(1) != '-inf' else -99.0
    m = re.search(r'LRA:\s+(-?[\d.]+) LU', summ)
    if m:
        out['LRA'] = float(m.group(1))
    m = re.search(r'True peak:\s+Peak:\s+(-?[\d.]+|-inf) dBFS', summ)
    if m:
        out['TP'] = float(m.group(1)) if m.group(1) != '-inf' else -99.0
    return out


def verify(path, size=(2560, 1440), fps=30, ref=None, target_lufs=None, min_psnr=35.0):
    checks = []

    def add(name, status, detail=''):
        checks.append({'check': name, 'status': status, 'detail': detail})

    if not os.path.exists(path):
        add('file exists', FAIL, path)
        return checks, {}
    info = V.mp4_info(path)
    top = info['top']
    if 'moov' in top and 'mdat' in top:
        add('moov before mdat (faststart)', PASS if top.index('moov') < top.index('mdat') else FAIL,
            ' > '.join(top))
    else:
        add('moov and mdat present', FAIL, ' > '.join(top))
    add('no edit lists (elst)', FAIL if info['has_elst'] else PASS)
    p = probe(path)
    vt, at = V.track(info, 'vide'), V.track(info, 'soun')
    if not vt:
        add('video track', FAIL, 'none')
        return checks, p
    ok_codec = p.get('vcodec') == 'h264' and p.get('profile') == 'High' and p.get('pix_fmt') == 'yuv420p'
    add('H.264 High, yuv420p', PASS if ok_codec else FAIL,
        '%s %s %s' % (p.get('vcodec'), p.get('profile'), p.get('pix_fmt')))
    add('frame size %dx%d' % size, PASS if p.get('size') == tuple(size) else FAIL, str(p.get('size')))
    fdur, extra = V.timing(vt)
    real_fps = (1.0 / fdur) if fdur else p.get('fps')
    add('frame rate %d' % fps, PASS if real_fps and abs(real_fps - fps) < 0.01 else FAIL,
        '%.3f fps from the sample table' % real_fps if real_fps else 'unknown')
    col = p.get('color', '')
    stream_709 = 'bt709' in col and '/' not in col
    add('BT.709 tags in the stream', PASS if stream_709 else FAIL, col or 'untagged')
    colr = vt.get('colr')
    add('colr box nclx 1/1/1 (TV range)', PASS if colr and colr[:3] == (1, 1, 1) and not colr[3] else WARN, str(colr))
    vdur = vt.get('duration', 0.0)
    exp = int(round((vdur - extra) * fps))
    add('frame count = duration x %d' % fps, PASS if vt.get('samples') == exp else FAIL,
        '%s frames, %.3f s%s' % (vt.get('samples'), vdur - extra,
                                 ' (+%.3f s AAC priming on the first frame)' % extra if extra else ''))
    if at:
        a_ok = p.get('acodec') == 'aac' and p.get('sample_rate') == 48000 and p.get('channels') == 'stereo'
        add('AAC 48 kHz stereo', PASS if a_ok else FAIL,
            '%s %s %s' % (p.get('acodec'), p.get('sample_rate'), p.get('channels')))
        diff = abs(at.get('duration', 0) - vdur)
        add('audio length matches video', PASS if diff <= 0.05 else WARN if diff <= 0.5 else FAIL,
            'audio %.3f s, video %.3f s' % (at.get('duration', 0), vdur))
    else:
        add('audio track', FAIL, 'none')
    if tuple(size) == (2560, 1440) and p.get('video_kbps'):
        kb = p['video_kbps']
        add('video bitrate 8-20 Mbps', PASS if 8000 <= kb <= 20000 else WARN, '%d kb/s' % kb)
    res = {'probe': {k: v for k, v in p.items() if k != 'raw'}, 'frames': vt.get('samples'),
           'duration': round(vdur - extra, 3), 'first_frame_extra_s': round(extra, 4)}
    if ref:
        vals = []
        for f in sorted(glob.glob(os.path.join(ref, 'f_*.png'))):
            t = float(os.path.basename(f)[2:-4])
            n = int(round(t * fps))
            img = Image.open(f).convert('RGB')
            if img.size != tuple(size):
                add('PSNR reference size', WARN, '%s is %s' % (os.path.basename(f), img.size))
                continue
            dec = decode_frame(path, n, fps, size)
            if dec is None:
                add('decode frame %d' % n, FAIL, 'no data')
                continue
            vals.append((t, round(psnr(np.asarray(img), dec), 2)))
        if vals:
            lo = min(v for _, v in vals)
            add('PSNR vs direct renders (min %.1f dB)' % lo,
                PASS if lo >= min_psnr else WARN if lo >= 30 else FAIL,
                ', '.join('%.2fs %.1f' % tv for tv in vals))
            res['psnr'] = vals
        else:
            add('PSNR references', WARN, 'no f_<t>.png files in ' + ref)
    if target_lufs is not None and at:
        lo = loudness(path)
        res['loudness'] = lo
        if 'I' in lo:
            short = vdur < 15
            dI = abs(lo['I'] - target_lufs)
            add('integrated loudness %.0f LUFS (+/-1)' % target_lufs,
                PASS if dI <= 1.0 else (WARN if short or dI <= 2.0 else FAIL),
                '%.1f LUFS%s' % (lo['I'], ' (clip under 15 s: indicative only)' if short else ''))
        if 'TP' in lo:
            add('true peak <= -1.0 dBTP', PASS if lo['TP'] <= -1.0 else FAIL, '%.1f dBTP' % lo['TP'])
    return checks, res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('--size', default='2560x1440')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--ref', default='', help='folder of f_<seconds>.png direct renders at the same size')
    ap.add_argument('--loudness', type=float, default=None, help='target LUFS, e.g. -14')
    ap.add_argument('--min-psnr', type=float, default=35.0)
    ap.add_argument('--json', default='', help='also write the results here')
    a = ap.parse_args()
    size = tuple(int(v) for v in a.size.lower().split('x'))
    checks, res = verify(a.file, size, a.fps, a.ref or None, a.loudness, a.min_psnr)
    for c in checks:
        print('%-4s  %-40s %s' % (c['status'], c['check'], c['detail']))
    worst = FAIL if any(c['status'] == FAIL for c in checks) else WARN if any(c['status'] == WARN for c in checks) else PASS
    print('RESULT', worst)
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump({'file': a.file, 'result': worst, 'checks': checks, **res}, f, indent=1)
    sys.exit(1 if worst == FAIL else 0)


if __name__ == '__main__':
    main()
