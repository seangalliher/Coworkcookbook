#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Sean Galliher. MIT; see LICENSE.
"""Demo-environment film renderer (2560x1440, 30 fps), driven by P/shots.json.

Real browser captures (1024x768) are upscaled once into sharp 3x masters, then framed in a window
on a dark stage. A camera moves between the full screen and regions of interest; a cursor glides to
real control positions and clicks with a ring pulse and a target outline. Captions come from the
narration phrase timings. Cards (title, chapters, end) are drawn as vector graphics.
The end card carries a small "Narrated with an AI voice" line by default (shots.json
"ai_voice_disclosure": false turns it off for a silent talk-over render; a string replaces the text).

  python3 film.py --project P --stills 3.0,12.5            # P/stills/t_XXXX.png
  python3 film.py --project P --stills 5,40,90 --ref P/stills/ref   # f_<t>.png PSNR refs for verify.py
  python3 film.py --project P --sheet                       # P/stills/sheet.png contact sheet
  python3 film.py --project P --render P/render/video.mp4 [--segments 8]   # resumable
  python3 film.py --project P --no-captions --render P/render/clean.mp4      # for the scene player
  python3 film.py --project P --thumbnail "P/deliver/<Title> - Thumbnail.jpg" --kicker "PRODUCT" \
      --title "Story" --lines "Beat  ·  Beat" --card captures/c05.webp:300,300,1000,600[:outline=x0,y0,x1,y1] [--card ...]

Project files: shots.json (timeline, see references/production.md), cues.json (burned-in captions),
masks.json (privacy masks, source px), theme.json (optional colours, window title, card background
image), audio/phrases.json (phrase timings for '@turn.k' anchors), captures/ (1024x768 screenshots).
"""
import functools
import json
import math
import os
import subprocess  # nosec B404 - runs the local ffmpeg binary only, never a shell
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as ndi

def _project():
    a = sys.argv
    if '--project' in a:
        return os.path.abspath(a[a.index('--project') + 1])
    return os.path.abspath(os.getcwd())


P = _project()
W, H, FPS = 2560, 1440, 30


def _json(name, default):
    p = os.path.join(P, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default


THEME = _json('theme.json', {})
_SH = _json('shots.json', {})
SRC_W, SRC_H = _SH.get('source_size', [1024, 768])
M = 3                                    # master upscale factor
S0 = 1.55                                # full-view scale
TB = 46                                  # title bar height at full view (canvas px)
OX = W - 88 - round(SRC_W * S0)          # content origin at full view
OY = 34 + TB
STAGE_H = 1268                           # stage height used to fit zoom regions (captions below)
SMAX = 3.0
FFMPEG = next((f for f in ('/opt/venv/bin/ffmpeg', '/opt/ffmpeg/bin/ffmpeg') if os.path.exists(f)), 'ffmpeg')


def _font(names):
    for n in names:
        if n and os.path.exists(n):
            return n
    return None


FR = _font([THEME.get('font_regular'), '/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'])
FB = _font([THEME.get('font_bold'), '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc',
            '/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']) or FR

BG_TOP = (8, 16, 38)
BG_BOT = (12, 28, 64)
GLOW1 = (34, 98, 230)
GLOW2 = (18, 160, 170)
WHITE = (255, 255, 255)
SOFT = (210, 222, 245)
MUTED = (150, 168, 205)
KICK = (110, 186, 255)
ACCENT = (52, 132, 255)
AMBER = (255, 168, 28)
CHROME = (30, 41, 66)
CHROME_TXT = (176, 190, 220)
WINDOW_TITLE = 'Demo environment'
# theme.json overrides: {"accent": [52,132,255], "bg_top": [...], "window_title": "...", "card_background": "theme/slide.png"}
for _k, _v in THEME.items():
    if _k.upper() in globals() and isinstance(_v, (list, str)) and _k not in ('font_regular', 'font_bold'):
        globals()[_k.upper()] = tuple(_v) if isinstance(_v, list) else _v
WINDOW_TITLE = _SH.get('window_title', WINDOW_TITLE)


@functools.lru_cache(None)
def F(size, bold=False):
    path = FB if bold else FR
    if not path:
        return ImageFont.load_default(size)
    return ImageFont.truetype(path, size, index=0) if path.endswith('.ttc') else ImageFont.truetype(path, size)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease5(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (x * 6 - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ masters
def shock_upscale(im, s=M, strength=0.45, iters=2):
    up = np.asarray(im.resize((im.width * s, im.height * s), Image.BICUBIC)).astype(np.float32)
    out = up
    for _ in range(iters):
        lum = out.mean(axis=2)
        lap = ndi.laplace(ndi.gaussian_filter(lum, 1.0))
        mx = np.stack([ndi.maximum_filter(out[..., c], size=3) for c in range(3)], -1)
        mn = np.stack([ndi.minimum_filter(out[..., c], size=3) for c in range(3)], -1)
        tgt = np.where((lap < 0)[..., None], mx, mn)
        w = (np.clip(np.abs(lap) / 6.0, 0, 1) * strength)[..., None]
        out = out * (1 - w) + tgt * w
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    return img.filter(ImageFilter.UnsharpMask(radius=1.0, percent=40, threshold=1))


def load_masks():
    p = os.path.join(P, 'masks.json')
    return json.load(open(p)) if os.path.exists(p) else {}


MASKS = load_masks()


def privacy_mask(im, name):
    """Cover the signed-in account avatar (top right) and any listed boxes, in source pixels."""
    d = ImageDraw.Draw(im)
    rules = MASKS.get('_all', []) + MASKS.get(name, [])
    for r in rules:
        kind = r.get('kind', 'fill')
        x0, y0, x1, y1 = r['box']
        if kind == 'avatar':
            bg = im.getpixel((x0 - 3, (y0 + y1) // 2))
            d.rectangle((x0, y0, x1, y1), fill=bg)
            cx, cy, rr = (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0) / 2 - 1
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(205, 214, 230), width=2)
            d.ellipse((cx - rr * .32, cy - rr * .62, cx + rr * .32, cy - rr * .02), fill=(205, 214, 230))
            d.pieslice((cx - rr * .62, cy + rr * .08, cx + rr * .62, cy + rr * 1.1), 180, 360, fill=(205, 214, 230))
        elif kind == 'blur':
            reg = im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(r.get('radius', 5)))
            im.paste(reg, (x0, y0))
        else:
            color = tuple(r.get('color') or im.getpixel((x0 - 2, y0 - 2 if y0 > 2 else y1 + 2)))
            d.rectangle((x0, y0, x1, y1), fill=color)
    return im


@functools.lru_cache(maxsize=8)
def master(path):
    cache = os.path.join(P, 'cache', 'm_' + os.path.basename(path).rsplit('.', 1)[0] + '.png')
    src_m = max(os.path.getmtime(path), os.path.getmtime(os.path.join(P, 'masks.json')) if os.path.exists(os.path.join(P, 'masks.json')) else 0)
    if os.path.exists(cache) and os.path.getmtime(cache) >= src_m:
        return Image.open(cache).convert('RGB')
    im = Image.open(path).convert('RGB')
    if im.size != (SRC_W, SRC_H):
        im = im.resize((SRC_W, SRC_H), Image.LANCZOS)
    im = privacy_mask(im, os.path.basename(path))
    m = shock_upscale(im)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    m.save(cache, compress_level=1)
    return m


# ------------------------------------------------------------------ static art
@functools.lru_cache(None)
def background():
    bgp = THEME.get('background_image')
    if bgp and os.path.exists(os.path.join(P, bgp)):
        return _cover(os.path.join(P, bgp))
    y = np.linspace(0, 1, H)[:, None, None]
    img = np.array(BG_TOP, np.float32) * (1 - y) + np.array(BG_BOT, np.float32) * y
    img = np.repeat(img, W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for (cx, cy, r, col, a) in [(300, 200, 900, GLOW1, 0.28), (2300, 1350, 1100, GLOW2, 0.16), (1400, 700, 1300, GLOW1, 0.08)]:
        g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))[..., None] * a
        img = img * (1 - g) + np.array(col, np.float32) * g
    rng = np.random.default_rng(7)
    img += rng.normal(0, 1.6, (H, W, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def _cover(path):
    im = Image.open(path).convert('RGB')
    s = max(W / im.width, H / im.height)
    im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


@functools.lru_cache(None)
def card_background():
    """Title/chapter/end cards: the user's deck slide (theme.json card_background), dimmed for text, else the stage."""
    p = THEME.get('card_background')
    if p and os.path.exists(os.path.join(P, p)):
        im = _cover(os.path.join(P, p))
        dim = float(THEME.get('card_dim', 0.0))
        return Image.blend(im, Image.new('RGB', (W, H), (0, 0, 0)), dim) if dim > 0 else im
    return background()


@functools.lru_cache(None)
def cursor_sprite(h=58):
    s = 4
    pts = [(0, 0), (0, 17), (4.2, 13.2), (7.1, 19.6), (9.6, 18.5), (6.8, 12.3), (12.4, 12.3)]
    sc = h * s / 20.0
    pad = 10 * s
    size = (int(13 * sc) + 2 * pad, int(20.5 * sc) + 2 * pad)
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    poly = [(pad + x * sc, pad + y * sc) for x, y in pts]
    sh = Image.new('L', size, 0)
    ImageDraw.Draw(sh).polygon([(x + 2.5 * s, y + 3.5 * s) for x, y in poly], fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(3 * s))
    im.paste((0, 0, 0, 255), (0, 0), sh)
    d.polygon(poly, fill=(20, 20, 24, 255))
    inner = [(pad + x * sc, pad + y * sc) for x, y in [(1.3, 3.1), (1.3, 14.0), (4.5, 11.0), (7.5, 17.6), (8.3, 17.2), (5.4, 10.9), (9.6, 10.9)]]
    d.polygon(inner, fill=(255, 255, 255, 255))
    im = im.resize((size[0] // s, size[1] // s), Image.LANCZOS)
    return im, pad // s


def ring_sprite(r, width, color, alpha):
    s = 3
    R = int(r + width + 4)
    im = Image.new('RGBA', (2 * R * s, 2 * R * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = R * s
    d.ellipse((c - r * s, c - r * s, c + r * s, c + r * s), outline=color + (int(255 * alpha),), width=int(width * s))
    return im.resize((2 * R, 2 * R), Image.LANCZOS), R


def dot_sprite(r, color, alpha):
    s = 3
    R = int(r + 2)
    im = Image.new('RGBA', (2 * R * s, 2 * R * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((R * s - r * s, R * s - r * s, R * s + r * s, R * s + r * s), fill=color + (int(255 * alpha),))
    return im.resize((2 * R, 2 * R), Image.LANCZOS), R


def text_img(text, size, bold=False, color=WHITE, max_w=None, lh=1.18, tracking=0):
    f = F(size, bold)
    lines = []
    for para in text.split('\n'):
        if not max_w:
            lines.append(para)
            continue
        cur = ''
        for w_ in para.split(' '):
            t = (cur + ' ' + w_).strip()
            if cur and f.getlength(t) > max_w:
                lines.append(cur)
                cur = w_
            else:
                cur = t
        lines.append(cur)
    asc, desc = f.getmetrics()
    lh_px = int(size * lh)
    wmax = max([f.getlength(l) + tracking * max(0, len(l) - 1) for l in lines] + [1])
    im = Image.new('RGBA', (int(wmax) + 8, lh_px * (len(lines) - 1) + asc + desc + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        if tracking:
            x = 2
            for ch in l:
                d.text((x, 2 + i * lh_px), ch, font=f, fill=color + (255,))
                x += f.getlength(ch) + tracking
        else:
            d.text((2, 2 + i * lh_px), l, font=f, fill=color + (255,))
    return im


def paste_a(frame, im, x, y, op=1.0):
    if op <= 0.003:
        return
    if op < 0.999:
        a = im.getchannel('A').point(lambda v: int(v * op))
        im = im.copy()
        im.putalpha(a)
    frame.paste(im, (int(round(x)), int(round(y))), im)


# ------------------------------------------------------------------ timing
def load_phrases():
    p = os.path.join(P, 'audio', 'phrases.json')
    if os.path.exists(p):
        return json.load(open(p))
    return None


PHR = load_phrases()


def anchor(v, base=0.0):
    """Number = seconds relative to base; '@turn.k[.e][+/-off]' = phrase start/end (absolute)."""
    if isinstance(v, (int, float)):
        return base + float(v)
    s = str(v)
    off = 0.0
    for sign in ('+', '-'):
        if sign in s[1:]:
            i = s.rfind(sign)
            off = float(s[i:])
            s = s[:i]
            break
    if s.startswith('@'):
        parts = s[1:].split('.')
        turn, k = parts[0], int(parts[1]) if len(parts) > 1 else 0
        end = len(parts) > 2 and parts[2] == 'e'
        ph = [p for p in PHR['phrases'] if p['turn'] == turn]
        p = ph[k]
        return (p['end'] if end else p['start']) + off
    return base + float(s) + off


# ------------------------------------------------------------------ camera
def full_view():
    return (S0, float(OX), float(OY))


def roi_view(r, cy=None):
    x0, y0, x1, y1 = r
    s = min(W / (x1 - x0), STAGE_H / (y1 - y0), SMAX)
    s = max(s, W / SRC_W)                # a zoom always fills the frame width (no stage gaps)
    ox = W / 2 - s * (x0 + x1) / 2
    oy = (cy if cy is not None else STAGE_H / 2) - s * (y0 + y1) / 2
    # keep the screen filling the frame when it is wider than the canvas
    cw, ch = SRC_W * s, SRC_H * s
    if cw >= W:
        ox = min(0, max(W - cw, ox))
    if ch >= H:
        oy = min(0, max(H - ch, oy))
    return (s, ox, oy)


def view_of(v):
    if v == 'full' or v is None:
        return full_view()
    if isinstance(v, dict):
        return roi_view(v['r'], v.get('cy'))
    return roi_view(v)


def interp_view(a, b, t):
    sa, oxa, oya = a
    sb, oxb, oyb = b
    t = ease5(t)
    s = math.exp(lerp(math.log(sa), math.log(sb), t))
    ca = ((W / 2 - oxa) / sa, (H / 2 - oya) / sa)
    cb = ((W / 2 - oxb) / sb, (H / 2 - oyb) / sb)
    # pull the path so the zoom feels like a camera, not a slide
    cx = lerp(ca[0], cb[0], t)
    cy = lerp(ca[1], cb[1], t)
    return (s, W / 2 - s * cx, H / 2 - s * cy)


def zoomness(v):
    s = v[0]
    return min(1.0, max(0.0, (s - S0) / (2.2 - S0)))


# ------------------------------------------------------------------ window compositing
def window_layer(img_path, view, frame):
    s, ox, oy = view
    k = s / S0
    tb = TB * k
    rad = 16 * k
    x0, y0 = ox, oy - tb
    x1, y1 = ox + SRC_W * s, oy + SRC_H * s
    # shadow
    if zoomness(view) < 0.95:
        sh = Image.new('L', (W // 4, H // 4), 0)
        ImageDraw.Draw(sh).rounded_rectangle((x0 / 4 + 2, y0 / 4 + 6, x1 / 4 + 2, y1 / 4 + 10), radius=rad / 4, fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)
        frame.paste((0, 0, 0), (0, 0), sh)
    layer = Image.new('RGB', (W, H), CHROME)
    # content
    dx0, dy0 = max(0, math.floor(ox)), max(0, math.floor(oy))
    dx1, dy1 = min(W, math.ceil(x1)), min(H, math.ceil(y1))
    if dx1 > dx0 and dy1 > dy0:
        m = master(img_path)
        box = (max(0.0, (dx0 - ox) / s * M), max(0.0, (dy0 - oy) / s * M),
               min(float(m.width), (dx1 - ox) / s * M), min(float(m.height), (dy1 - oy) / s * M))
        content = m.resize((dx1 - dx0, dy1 - dy0), Image.LANCZOS, box=box)
        layer.paste(content, (dx0, dy0))
    d = ImageDraw.Draw(layer)
    if y0 > -tb:
        # title bar: three dots and a neutral title (no URL)
        cy = y0 + tb / 2
        for i, col in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
            cx = x0 + (26 + i * 26) * k
            r = 7 * k
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
        f = F(max(8, int(20 * k)), True)
        title = WINDOW_TITLE
        tw = f.getlength(title)
        d.text(((x0 + x1) / 2 - tw / 2, cy - 13 * k), title, font=f, fill=CHROME_TXT)
    d.rounded_rectangle((x0, y0, x1, y1), radius=rad, outline=(70, 84, 112), width=2)
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.6))
    frame.paste(layer, (0, 0), mask)


def to_canvas(view, x, y):
    s, ox, oy = view
    return ox + s * x, oy + s * y


# ------------------------------------------------------------------ shots
def load_shots():
    return json.load(open(os.path.join(P, 'shots.json')))


class Shot:
    def __init__(self, d, prev_end):
        self.d = d
        self.kind = d.get('kind', 'screen')
        self.t0 = anchor(d['start'], 0.0) if 'start' in d else prev_end
        self.t1 = anchor(d['end'], 0.0)
        b = self.t0
        self.states = [(anchor(s.get('t', 0), b), s['img']) for s in d.get('states', [])]
        self.cam = []
        for c in d.get('camera', [{'t': 0, 'view': 'full'}]):
            self.cam.append((anchor(c.get('t', 0), b), view_of(c.get('view')), float(c.get('dur', 1.1))))
        self.cursor = [(anchor(c['t'], b), c['x'], c['y']) for c in d.get('cursor', [])]
        self.clicks = [(anchor(c['t'], b), c['x'], c['y'], c.get('box')) for c in d.get('clicks', [])]
        self.labels = [(anchor(c['t'], b), c['text']) for c in d.get('labels', [])]
        self.hl = [(anchor(c['t0'], b), anchor(c['t1'], b), c['box']) for c in d.get('highlights', [])]

    def state_at(self, t):
        cur = self.states[0]
        nxt = None
        for i, st in enumerate(self.states):
            if st[0] <= t:
                cur = st
                nxt = self.states[i + 1] if i + 1 < len(self.states) else None
        return cur, nxt

    def view_at(self, t):
        v = self.cam[0][1]
        for i in range(1, len(self.cam)):
            ts, vb, dur = self.cam[i]
            if t < ts:
                break
            if t < ts + dur:
                return interp_view(v, vb, (t - ts) / dur)
            v = vb
        return v

    def cursor_at(self, t):
        if not self.cursor:
            return None
        pts = self.cursor
        if t <= pts[0][0]:
            return pts[0][1], pts[0][2]
        for i in range(1, len(pts)):
            ta, xa, ya = pts[i - 1]
            tb_, xb, yb = pts[i]
            if t < tb_:
                # glide during the last 0.9 s before reaching the point
                move = min(0.9, tb_ - ta)
                u = ease((t - (tb_ - move)) / move) if move > 0 else 1
                if t < tb_ - move:
                    return xa, ya
                # slight arc
                mx, my = (xa + xb) / 2, (ya + yb) / 2 - 0.08 * math.hypot(xb - xa, yb - ya)
                x = (1 - u) ** 2 * xa + 2 * (1 - u) * u * mx + u * u * xb
                y = (1 - u) ** 2 * ya + 2 * (1 - u) * u * my + u * u * yb
                return x, y
        return pts[-1][1], pts[-1][2]


def draw_highlight(frame, view, box, a):
    if a <= 0:
        return
    x0, y0 = to_canvas(view, box[0], box[1])
    x1, y1 = to_canvas(view, box[2], box[3])
    pad, m = 8, 28
    bx0, by0 = int(x0 - pad - m), int(y0 - pad - m)
    bw, bh = int(x1 - x0 + 2 * (pad + m)), int(y1 - y0 + 2 * (pad + m))
    ov = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle((m, m, bw - m, bh - m), radius=12, outline=AMBER + (int(255 * a),), width=6)
    glow = ov.filter(ImageFilter.GaussianBlur(8))
    frame.paste(glow, (bx0, by0), glow)
    frame.paste(ov, (bx0, by0), ov)


def draw_cursor_and_clicks(frame, shot, view, t):
    for (tc, x, y, box) in shot.clicks:
        dt = t - tc
        cx, cy = to_canvas(view, x, y)
        if -0.05 <= dt <= 0.75:
            u = max(0.0, dt) / 0.75
            r = 16 + 64 * ease(u)
            ring, R = ring_sprite(r, 7 * (1 - 0.5 * u), AMBER, 0.95 * (1 - u))
            frame.paste(ring, (int(cx - R), int(cy - R)), ring)
        if 0 <= dt <= 0.35:
            dot, R = dot_sprite(20, AMBER, 0.55 * (1 - dt / 0.35))
            frame.paste(dot, (int(cx - R), int(cy - R)), dot)
    pos = shot.cursor_at(t)
    if pos:
        cx, cy = to_canvas(view, *pos)
        press = 1.0
        for (tc, *_r) in shot.clicks:
            if 0 <= t - tc <= 0.16:
                press = 0.86
        spr, pad = cursor_sprite()
        if press != 1.0:
            spr = spr.resize((int(spr.width * press), int(spr.height * press)), Image.LANCZOS)
            pad = int(pad * press)
        frame.paste(spr, (int(cx - pad), int(cy - pad)), spr)


@functools.lru_cache(maxsize=64)
def panel_imgs(num, kicker, headline, body):
    k = text_img((num + '   ' if num else '') + kicker.upper(), 30, True, KICK, tracking=3)
    h = text_img(headline, 70, True, WHITE, max_w=700, lh=1.12)
    b = text_img(body, 36, False, SOFT, max_w=690, lh=1.38) if body else None
    return k, h, b


@functools.lru_cache(maxsize=64)
def chip_img(text):
    f = F(32, True)
    tw = f.getlength(text)
    im = Image.new('RGBA', (int(tw) + 96, 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, 69), radius=35, fill=(255, 255, 255, 28), outline=(255, 255, 255, 60), width=2)
    d.ellipse((24, 23, 48, 47), fill=AMBER + (255,))
    d.text((64, 12), text, font=f, fill=WHITE + (255,))
    return im


def draw_panel(frame, shot, view, t):
    ch = shot.d.get('chapter')
    if not ch:
        return
    op = 1.0 - zoomness(view)
    fade_in = ease((t - shot.t0) / 0.6)
    op *= fade_in
    if op <= 0.01:
        return
    k, h, b = panel_imgs(ch.get('num', ''), ch.get('kicker', ''), ch.get('headline', ''), ch.get('body', ''))
    x = 96
    y = 150
    paste_a(frame, k, x, y, op)
    y += k.height + 26
    paste_a(frame, h, x, y, op)
    y += h.height + 34
    if b:
        paste_a(frame, b, x, y, op * 0.95)
        y += b.height + 40
    cur = None
    for (tl, txt) in shot.labels:
        if t >= tl:
            cur = (tl, txt)
    if cur:
        c = chip_img(cur[1])
        a = ease((t - cur[0]) / 0.35)
        paste_a(frame, c, x, max(y, 900) + 12 * (1 - a), op * a)


_BASE = {}


def window_base(img, view):
    key = (img, round(view[0], 4), round(view[1], 2), round(view[2], 2))
    b = _BASE.get(key)
    if b is None:
        b = background().copy()
        window_layer(os.path.join(P, img), view, b)
        if len(_BASE) > 6:
            _BASE.pop(next(iter(_BASE)))
        _BASE[key] = b
    return b


def render_screen(shot, t, frame):
    view = shot.view_at(t)
    (ts, img), nxt = shot.state_at(t)
    frame.paste(window_base(img, view))
    # quick 4-frame dissolve into a new state
    prev = None
    for i, st in enumerate(shot.states):
        if st[0] == ts and i > 0:
            prev = shot.states[i - 1]
    if prev and t - ts < 0.13:
        tmp = window_base(prev[1], view)
        a = (t - ts) / 0.13
        frame.paste(Image.blend(tmp, frame, a))
    for (h0, h1, box) in shot.hl:
        if h0 - 0.3 <= t <= h1 + 0.3:
            a = min(ease((t - (h0 - 0.3)) / 0.3), ease((h1 + 0.3 - t) / 0.3))
            draw_highlight(frame, view, box, a)
    draw_cursor_and_clicks(frame, shot, view, t)
    draw_panel(frame, shot, view, t)


# ------------------------------------------------------------------ cards
@functools.lru_cache(maxsize=16)
def card_layers(kind, a, b, c):
    """Static text layers for a card."""
    if kind == 'title':
        return [text_img(a, 34, True, KICK, tracking=4), text_img(b, 132, True, WHITE, max_w=2000, lh=1.05),
                text_img(c, 44, False, SOFT, max_w=1900, lh=1.4)]
    if kind == 'chapter':
        return [text_img(a, 200, True, ACCENT), text_img(b, 110, True, WHITE, max_w=1900, lh=1.08),
                text_img(c, 44, False, SOFT, max_w=1700, lh=1.4)]
    return [text_img(a, 34, True, KICK, tracking=4), text_img(b, 96, True, WHITE, max_w=2000, lh=1.12),
            text_img(c, 36, False, MUTED, max_w=2000, lh=1.5)]


def render_card(shot, t, frame):
    d = shot.d
    kind = d['kind']
    u = t - shot.t0
    layers = card_layers(kind, d.get('a', ''), d.get('b', ''), d.get('c', ''))
    drift = 18 * (1 - ease(u / 0.9))
    if kind == 'chapter':
        x = 200
        y0 = 430
        paste_a(frame, layers[0], x - 6, y0 - 40 + drift, ease(u / 0.5))
        bar = Image.new('RGBA', (10, 260), ACCENT + (255,))
        paste_a(frame, bar, x + layers[0].width + 60, y0 + 30, ease((u - 0.15) / 0.5))
        xx = x + layers[0].width + 120
        paste_a(frame, layers[1], xx, y0 + 10 + drift, ease((u - 0.1) / 0.5))
        paste_a(frame, layers[2], xx + 4, y0 + 30 + layers[1].height + drift, ease((u - 0.35) / 0.6))
    else:
        tot = sum(l.height for l in layers) + 60
        y = (H - tot) / 2 - 40
        for i, l in enumerate(layers):
            paste_a(frame, l, (W - l.width) / 2, y + drift, ease((u - 0.15 * i) / 0.6))
            y += l.height + 30
        if kind == 'title':
            line = Image.new('RGBA', (int(420 * ease((u - 0.3) / 0.8)) + 1, 6), ACCENT + (255,))
            paste_a(frame, line, (W - line.width) / 2, y + 10, 1.0)
    if kind == 'end':
        note = ai_voice_note(d)
        if note:
            im = ai_voice_img(note)
            paste_a(frame, im, W - 80 - im.width, H - 60 - im.height, ease((u - 0.6) / 0.6))


AI_VOICE_DEFAULT = 'Narrated with an AI voice'


@functools.lru_cache(maxsize=4)
def ai_voice_img(note):
    return text_img(note, 30, False, MUTED)


@functools.lru_cache(maxsize=1)
def _shots_disclosure():
    try:
        return load_shots().get('ai_voice_disclosure', True)
    except (OSError, ValueError):
        return True


def ai_voice_note(d):
    """End-card disclosure of the synthetic narration. On by default. shots.json (top level) or the end
    card itself may set "ai_voice_disclosure": false (silent talk-over render only) or a custom string."""
    v = d.get('ai_voice_disclosure', _shots_disclosure())
    if v is False or v is None or v == '':
        return ''
    return v if isinstance(v, str) else AI_VOICE_DEFAULT


# ------------------------------------------------------------------ captions
def load_cues():
    p = os.path.join(P, 'cues.json')
    return json.load(open(p)) if os.path.exists(p) else []


CUES = [] if '--no-captions' in sys.argv else load_cues()   # clean render for the click-through player


@functools.lru_cache(maxsize=256)
def caption_img(text):
    f = F(46, False)
    lines = text.split('\n')
    lh = 62
    wmax = max(f.getlength(l) for l in lines)
    pw, ph = int(wmax) + 76, lh * len(lines) + 30
    im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=18, fill=(6, 12, 30, 236))
    for i, l in enumerate(lines):
        lw = f.getlength(l)
        d.text(((pw - lw) / 2, 10 + i * lh), l, font=f, fill=(255, 255, 255, 255))
    return im


def draw_captions(frame, t):
    for c in CUES:
        if c['start'] <= t < c['end']:
            im = caption_img(c['text'])
            a = min(1.0, (t - c['start']) / 0.12, (c['end'] - t) / 0.12)
            paste_a(frame, im, (W - im.width) / 2, H - 34 - im.height, a)
            return


# ------------------------------------------------------------------ timeline
def build():
    data = load_shots()
    shots = []
    prev = 0.0
    for d in data['shots']:
        s = Shot(d, prev)
        shots.append(s)
        prev = s.t1
    total = anchor(data['end'], 0.0)
    return shots, total


SHOTS, TOTAL = (None, None)


def frame_at(t):
    global SHOTS, TOTAL
    if SHOTS is None:
        SHOTS, TOTAL = build()
    frame = None
    cur = None
    for s in SHOTS:
        if s.t0 <= t < s.t1:
            cur = s
    if cur is None:
        cur = SHOTS[-1] if t >= SHOTS[-1].t0 else SHOTS[0]
    if cur.kind == 'screen':
        frame = background().copy()
        render_screen(cur, t, frame)
    else:
        frame = card_background().copy()
        render_card(cur, t, frame)
    # dip to background at shot boundaries
    dip = 0.28
    a = 0.0
    if t - cur.t0 < dip and cur is not SHOTS[0]:
        a = 1 - ease((t - cur.t0) / dip)
    if cur.t1 - t < dip and cur is not SHOTS[-1]:
        a = max(a, 1 - ease((cur.t1 - t) / dip))
    if a > 0:
        frame = Image.blend(frame, background(), a)
    draw_captions(frame, t)
    # fades at the very start and end
    if t < 0.4:
        frame = Image.blend(Image.new('RGB', (W, H)), frame, ease(t / 0.4))
    if TOTAL - t < 0.8:
        frame = Image.blend(Image.new('RGB', (W, H)), frame, ease((TOTAL - t) / 0.8))
    return frame


def stills(times, out, ref=False):
    os.makedirs(out, exist_ok=True)
    for t in times:
        fr = frame_at(t)
        fr.save(os.path.join(out, ('f_%g.png' % t) if ref else ('t_%07.2f.png' % t)))
        print('still', t)


def sheet(out):
    global SHOTS, TOTAL
    SHOTS, TOTAL = build()
    ts = []
    for s in SHOTS:
        ts += [s.t0 + 0.6, (s.t0 + s.t1) / 2, s.t1 - 0.5]
    thumbs = [frame_at(t).resize((640, 360), Image.LANCZOS) for t in ts]
    cols = 6
    rows = math.ceil(len(thumbs) / cols)
    sh = Image.new('RGB', (cols * 650, rows * 400), (30, 30, 30))
    d = ImageDraw.Draw(sh)
    for i, (t, im) in enumerate(zip(ts, thumbs)):
        x, y = (i % cols) * 650, (i // cols) * 400
        sh.paste(im, (x + 5, y + 5))
        d.text((x + 10, y + 368), '%.2f s' % t, font=F(22), fill=(230, 230, 230))
    sh.save(out)
    print(out, len(ts))


@functools.lru_cache(None)
def encoder():
    """libx264 when this ffmpeg has it, else libopenh264 with a QP cap (a plain -b:v undershoots and blurs UI text)."""
    r = subprocess.run([FFMPEG, '-hide_banner', '-encoders'], capture_output=True, text=True)  # nosec B603
    if ' libx264 ' in r.stdout:
        return ['-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-maxrate', '20M', '-bufsize', '40M',
                '-profile:v', 'high', '-level', '5.1', '-g', '15', '-keyint_min', '15', '-sc_threshold', '0', '-bf', '0', '-flags', '+cgop']
    return ['-c:v', 'libopenh264', '-b:v', '20M', '-qmin', '4', '-qmax', '10', '-profile:v', 'high', '-level', '5.1',
            '-g', '10', '-keyint_min', '10', '-bf', '0', '-flags', '+cgop']


def render(out, segments=8, start_seg=0):
    global SHOTS, TOTAL
    SHOTS, TOTAL = build()
    n = int(round(TOTAL * FPS))
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    seg_len = math.ceil(n / segments)
    parts = []
    for si in range(segments):
        a, b = si * seg_len, min(n, (si + 1) * seg_len)
        part = out.replace('.mp4', '.seg%02d.mp4' % si)
        parts.append(part)
        if a >= b or os.path.exists(part) or si < start_seg:
            continue
        tmp = part + '.part.mp4'
        cmd = [FFMPEG, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p'] + encoder() + [
               '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', tmp]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)  # nosec B603
        for fi in range(a, b):
            fr = frame_at(fi / FPS)
            pr.stdin.write(fr.tobytes())
            if fi % 150 == 0:
                print('seg', si, 'frame', fi, '/', n, flush=True)
        pr.stdin.close()
        pr.wait()
        os.replace(tmp, part)
    lst = out + '.txt'
    with open(lst, 'w') as f:
        for p in parts:
            if os.path.exists(p):
                f.write("file '%s'\n" % os.path.abspath(p))
    subprocess.check_call([FFMPEG, '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', out])  # nosec B603
    print('rendered', out, n, 'frames')


def thumbnail(argv):
    """Thumbnail (1280x720 JPG): title on the left, one or two real (masked, sharpened) screens on the right.
    --card <capture relative to P>:<x0,y0,x1,y1 source px>[:outline=x0,y0,x1,y1]."""
    import argparse
    ap = argparse.ArgumentParser(prog='film.py --thumbnail')
    ap.add_argument('--project', required=True)
    ap.add_argument('--kicker', default='')
    ap.add_argument('--title', required=True)
    ap.add_argument('--lines', default='')
    ap.add_argument('--card', action='append', default=[])
    ap.add_argument('--thumbnail', dest='out', required=True)
    a, _ = ap.parse_known_args(argv)
    bg = card_background().copy()
    slots = [(1240, 170, 2.0), (1150, 900, 1.5)] if len(a.card) > 1 else [(1220, 300, 2.3)]
    for spec, (x, y, scale) in zip(a.card[:2], slots):
        parts = spec.split(':')
        path, box = parts[0], [int(v) for v in parts[1].split(',')]
        outline = None
        if len(parts) > 2 and parts[2].startswith('outline='):
            outline = [int(v) for v in parts[2][8:].split(',')]
        m = master(os.path.join(P, path))
        c = m.crop(tuple(v * M for v in box))
        c = c.resize((int(c.width * scale / M), int(c.height * scale / M)), Image.LANCZOS)
        if x + c.width > W - 40:
            k = (W - 40 - x) / c.width
            c = c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS)
            scale *= k
        if y + c.height > H - 40:
            k = (H - 40 - y) / c.height
            c = c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS)
            scale *= k
        mask = Image.new('L', c.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, c.width - 1, c.height - 1), radius=26, fill=255)
        sh = Image.new('L', (W, H), 0)
        ImageDraw.Draw(sh).rounded_rectangle((x + 10, y + 26, x + c.width + 10, y + c.height + 26), radius=30, fill=170)
        bg.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(28)))
        bg.paste(c, (x, y), mask)
        d = ImageDraw.Draw(bg)
        d.rounded_rectangle((x, y, x + c.width, y + c.height), radius=26, outline=(90, 110, 150), width=3)
        if outline:
            ox0, oy0 = x + (outline[0] - box[0]) * scale, y + (outline[1] - box[1]) * scale
            ox1, oy1 = x + (outline[2] - box[0]) * scale, y + (outline[3] - box[1]) * scale
            d.rounded_rectangle((ox0 - 6, oy0 - 6, ox1 + 6, oy1 + 6), radius=14, outline=AMBER, width=8)
    y = 300
    if a.kicker:
        k = text_img(a.kicker.upper(), 46, True, KICK, tracking=5)
        paste_a(bg, k, 120, y)
        y += k.height + 30
    h = text_img(a.title, 140, True, WHITE, max_w=1050, lh=1.02)
    paste_a(bg, h, 112, y)
    y += h.height + 14
    paste_a(bg, Image.new('RGBA', (260, 12), ACCENT + (255,)), 124, y)
    if a.lines:
        b = text_img(a.lines.replace('\\n', '\n'), 60, False, SOFT, max_w=1100, lh=1.3)
        paste_a(bg, b, 120, y + 40)
    thumb = bg.resize((1280, 720), Image.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    thumb.save(a.out, quality=92, optimize=True, progressive=True)
    print(a.out, thumb.size, os.path.getsize(a.out), 'bytes')


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--thumbnail' in a:
        thumbnail(a)
    elif '--stills' in a:
        ts = [float(x) for x in a[a.index('--stills') + 1].split(',')]
        if '--ref' in a:
            stills(ts, a[a.index('--ref') + 1], ref=True)
        else:
            out = a[a.index('--out') + 1] if '--out' in a else os.path.join(P, 'stills')
            stills(ts, out)
    elif '--sheet' in a:
        sheet(os.path.join(P, 'stills', 'sheet.png'))
    elif '--render' in a:
        out = a[a.index('--render') + 1]
        seg = int(a[a.index('--segments') + 1]) if '--segments' in a else 8
        render(out, seg)
    else:
        print(__doc__)
