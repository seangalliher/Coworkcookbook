#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Encode, join and mux with the proven settings, plus a small MP4 box reader (no ffprobe needed).

Encode: rgb24 frames are piped into x264 (BT.709, TV range, 1-pass ABR 11 Mbps at 1440p, 0.5 s
closed GOP, no B-frames, faststart). Mux: the H.264 stream is copied with the colour primaries,
transfer and matrix written into the bitstream (x264 leaves them out), AAC 48 kHz stereo, no edit
lists, and the audio padded (or trimmed) to the exact video length.

CLI:
  python3 video.py mux --video render/video.mp4 --audio audio/narration_master.wav --out "deliver/<Title> (1440p).mp4"
  python3 video.py concat --out render/video.mp4 render/video.seg00.mp4 render/video.seg01.mp4
  python3 video.py info render/video.mp4
"""
import argparse
import json
import os
import shutil
import struct
import subprocess  # nosec B404 - runs the local ffmpeg binary only, never a shell
import sys

FFMPEG_CANDIDATES = ['/opt/venv/bin/ffmpeg']


def ffmpeg_bin():
    """ffmpeg path: the Cowork venv copy first, then PATH."""
    for p in FFMPEG_CANDIDATES:
        if os.path.exists(p):
            return p
    w = shutil.which('ffmpeg')
    if w:
        return w
    sys.exit('ffmpeg not found (looked in /opt/venv/bin and on PATH)')


def run(args, check=True):
    """Run ffmpeg with an argument list (no shell). Returns CompletedProcess with text output."""
    r = subprocess.run([ffmpeg_bin()] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,  # nosec B603
                       universal_newlines=True, errors='replace')
    if check and r.returncode != 0:
        tail = '\n'.join(r.stderr.strip().splitlines()[-12:])
        raise RuntimeError('ffmpeg failed (rc %d):\n%s' % (r.returncode, tail))
    return r


def run_bytes(args):
    """Run ffmpeg and return raw stdout bytes (for decoded frames)."""
    r = subprocess.run([ffmpeg_bin()] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)  # nosec B603
    return r.stdout


# ---------------------------------------------------------------- encode
def rate_for(w, h):
    """Bitrate ladder scaled from the proven 1440p setting (11M / max 16M / buffer 22M)."""
    k = (w * h) / float(2560 * 1440)
    def m(v):
        return '%dk' % max(600, int(round(v * k * 1000)))
    return m(11), m(16), m(22)


def encoder_args(out, w, h, fps=30, preset='medium'):
    b, mx, buf = rate_for(w, h)
    args = ['-hide_banner', '-loglevel', 'error', '-y',
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(fps), '-i', '-',
            '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
            '-c:v', 'libx264', '-preset', preset, '-b:v', b, '-maxrate', mx, '-bufsize', buf,
            '-profile:v', 'high']
    if w * h >= 2560 * 1440:
        args += ['-level', '5.1']
    args += ['-g', '15', '-keyint_min', '15', '-sc_threshold', '0', '-bf', '0', '-flags', '+cgop',
             '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
             '-movflags', '+faststart', out]
    return args


def open_encoder(out, w, h, fps=30, preset='medium'):
    """Popen whose stdin takes raw rgb24 frames (PIL: im.tobytes())."""
    return subprocess.Popen([ffmpeg_bin()] + encoder_args(out, w, h, fps, preset), stdin=subprocess.PIPE)  # nosec B603


def concat(parts, out):
    """Join same-settings segments without re-encoding."""
    lst = out + '.concat.txt'
    with open(lst, 'w', encoding='utf-8') as f:
        for p in parts:
            f.write("file '%s'\n" % os.path.abspath(p).replace("'", "'\\''"))
    run(['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
         '-c', 'copy', '-movflags', '+faststart', out])
    os.remove(lst)
    return out


# ---------------------------------------------------------------- MP4 boxes
_CONTAINERS = {b'moov', b'trak', b'mdia', b'minf', b'stbl', b'edts', b'udta', b'dinf', b'mvex'}


def _iter_boxes(f, start, end):
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        hdr = f.read(8)
        if len(hdr) < 8:
            return
        size, typ = struct.unpack('>I4s', hdr)
        hs = 8
        if size == 1:
            size = struct.unpack('>Q', f.read(8))[0]
            hs = 16
        elif size == 0:
            size = end - pos
        if size < hs:
            return
        yield typ, pos, size, hs
        pos += size


def top_level_boxes(path):
    with open(path, 'rb') as f:
        end = os.path.getsize(path)
        return [(t.decode('latin-1'), p, s) for t, p, s, _ in _iter_boxes(f, 0, end)]


def _parse_colr(f, stsd_pos, stsd_size, hs):
    """Find the nclx colr box in the first visual sample entry. Returns (prim, trc, matrix, full)."""
    f.seek(stsd_pos + hs + 8)                      # version/flags + entry_count
    entry_hdr = f.read(8)
    if len(entry_hdr) < 8:
        return None
    esize, _ = struct.unpack('>I4s', entry_hdr)
    entry_start = stsd_pos + hs + 8
    child = entry_start + 8 + 8 + 70               # SampleEntry (8) + VisualSampleEntry fields (70)
    for typ, p, s, h in _iter_boxes(f, child, entry_start + esize):
        if typ == b'colr':
            f.seek(p + h)
            body = f.read(11)
            if body[:4] == b'nclx' and len(body) >= 11:
                prim, trc, mat = struct.unpack('>HHH', body[4:10])
                return prim, trc, mat, bool(body[10] & 0x80)
    return None


def mp4_info(path):
    """Tracks (handler, timescale, duration, samples, edit list, colr) read straight from the boxes."""
    info = {'top': [], 'tracks': [], 'has_elst': False}
    with open(path, 'rb') as f:
        end = os.path.getsize(path)
        for typ, pos, size, hs in _iter_boxes(f, 0, end):
            info['top'].append(typ.decode('latin-1'))
            if typ != b'moov':
                continue
            stack = [(pos + hs, pos + size, None)]
            tracks = []
            while stack:
                a, b, trk = stack.pop()
                for t2, p2, s2, h2 in _iter_boxes(f, a, b):
                    if t2 == b'trak':
                        trk2 = {}
                        tracks.append(trk2)
                        stack.append((p2 + h2, p2 + s2, trk2))
                    elif t2 in _CONTAINERS:
                        stack.append((p2 + h2, p2 + s2, trk))
                    elif t2 == b'elst':
                        info['has_elst'] = True
                        if trk is not None:
                            trk['elst'] = True
                    elif trk is not None and t2 == b'mdhd':
                        f.seek(p2 + h2)
                        ver = f.read(1)[0]
                        f.read(3)
                        if ver == 1:
                            f.read(16)
                            ts, dur = struct.unpack('>IQ', f.read(12))
                        else:
                            f.read(8)
                            ts, dur = struct.unpack('>II', f.read(8))
                        trk['timescale'], trk['duration_units'] = ts, dur
                    elif trk is not None and t2 == b'hdlr':
                        f.seek(p2 + h2 + 8)
                        trk['handler'] = f.read(4).decode('latin-1')
                    elif trk is not None and t2 == b'stts':
                        f.seek(p2 + h2 + 4)
                        n_ent = struct.unpack('>I', f.read(4))[0]
                        trk['stts'] = [struct.unpack('>II', f.read(8)) for _ in range(min(n_ent, 20000))]
                    elif trk is not None and t2 == b'stsz':
                        f.seek(p2 + h2 + 4)
                        _, count = struct.unpack('>II', f.read(8))
                        trk['samples'] = count
                    elif trk is not None and t2 == b'stsd':
                        trk['colr'] = _parse_colr(f, p2, s2, h2)
            for trk in tracks:
                if trk.get('timescale'):
                    trk['duration'] = trk['duration_units'] / float(trk['timescale'])
            info['tracks'] = tracks
    return info


def timing(trk):
    """Frame timing from the stts table: (nominal frame duration in s, extra time folded into the first
    sample). Muxing AAC without an edit list adds the encoder priming (1024 samples, ~21 ms) to the
    first video sample; sync is kept, the track is just that much longer."""
    st = trk.get('stts') or []
    ts = float(trk.get('timescale') or 1)
    if not st:
        return None, 0.0
    counts = {}
    for c, d in st:
        counts[d] = counts.get(d, 0) + c
    nominal = max(counts, key=counts.get)
    extra = st[0][1] - nominal if st[0][0] >= 1 and st[0][1] > nominal else 0
    return nominal / ts, extra / ts


def track(info, handler):
    for t in info['tracks']:
        if t.get('handler') == handler:
            return t
    return None


def frame_count(path):
    """Video sample count, or -1 if the file is missing or unreadable (e.g. an interrupted render)."""
    try:
        t = track(mp4_info(path), 'vide')
        return int(t['samples']) if t else -1
    except (OSError, struct.error, IndexError, KeyError, TypeError):
        return -1


# ---------------------------------------------------------------- mux
def fit_audio(wav_in, wav_out, seconds, sr=48000):
    """Pad with silence (or trim with a short fade) to exactly `seconds`. Returns (in_s, out_s)."""
    import numpy as np
    from scipy.io import wavfile
    rate, x = wavfile.read(wav_in)
    if rate != sr:
        raise ValueError('expected %d Hz audio, got %d Hz (run audio.py master first)' % (sr, rate))
    n = int(round(seconds * sr))
    src_s = len(x) / float(sr)
    if len(x) >= n:
        y = x[:n].astype(np.float64)
        fade = min(len(y), int(0.02 * sr))
        if fade and len(x) > n:
            ramp = np.linspace(1, 0, fade)
            y[-fade:] = (y[-fade:].T * ramp).T
        y = y.astype(x.dtype)
    else:
        shape = (n - len(x),) + x.shape[1:]
        y = np.concatenate([x, np.zeros(shape, x.dtype)])
    wavfile.write(wav_out, sr, y)
    return src_s, n / float(sr)


def mux(video, audio, out, fps=30, audio_bitrate='320k'):
    """Final MP4: copy H.264 with BT.709 tags in the bitstream, AAC 48 kHz stereo, no edit lists."""
    vt = track(mp4_info(video), 'vide')
    if not vt:
        raise RuntimeError('no video track in ' + video)
    vdur = vt['samples'] / float(fps)
    tmp = out + '.audio.wav'
    src_s, out_s = fit_audio(audio, tmp, vdur)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    run(['-hide_banner', '-loglevel', 'error', '-y', '-i', video, '-i', tmp,
         '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
         '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1',
         '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
         '-c:a', 'aac', '-b:a', audio_bitrate, '-ar', '48000', '-ac', '2',
         '-movflags', '+faststart', '-use_editlist', '0', out])
    os.remove(tmp)
    note = ''
    if src_s > out_s + 0.1:
        note = 'audio trimmed by %.2f s to match the video' % (src_s - out_s)
    elif out_s > src_s + 0.5:
        note = 'audio padded by %.2f s of silence' % (out_s - src_s)
    return {'out': out, 'video_frames': vt['samples'], 'video_s': round(vdur, 3), 'audio_in_s': round(src_s, 3),
            'note': note}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    m = sub.add_parser('mux')
    m.add_argument('--video', required=True)
    m.add_argument('--audio', required=True, help='48 kHz WAV from audio.py master')
    m.add_argument('--out', required=True)
    m.add_argument('--fps', type=int, default=30)
    m.add_argument('--audio-bitrate', default='320k')
    c = sub.add_parser('concat')
    c.add_argument('--out', required=True)
    c.add_argument('parts', nargs='+')
    i = sub.add_parser('info')
    i.add_argument('file')
    a = ap.parse_args()
    if a.cmd == 'mux':
        print(json.dumps(mux(a.video, a.audio, a.out, a.fps, a.audio_bitrate), indent=1))
    elif a.cmd == 'concat':
        print(concat(a.parts, a.out))
    elif a.cmd == 'info':
        print(json.dumps(mp4_info(a.file), indent=1))


if __name__ == '__main__':
    main()
