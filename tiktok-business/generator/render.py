"""Rendert vertikale TikTok-Videos (1080x1920, 30 fps, ~63 s) mit animiertem Text und eigener Musik.

Nutzung:  python3 render.py [slug ...]      (ohne Argument: alle Videos)
Benötigt: python3, numpy, pillow, ffmpeg
"""
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from scripts import VIDEOS

W, H, FPS = 1080, 1920, 30
TOTAL = 63.0  # Sekunden – über 1 Minute für Creator Rewards
HOOK_T, CTA_T = 4.0, 5.0
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "videos")
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
YELLOW = (255, 221, 0)
HANDLE = "@kopfwissen"  # Kanalname: Wasserzeichen + Abspann
# Sichere Zone: TikTok-UI liegt rechts (Buttons) und unten (Caption)
SAFE_L, SAFE_R, TEXT_CY = 80, 180, 860


def parse(text):
    """'a [b c] d' -> [('a',False),('b',True),('c',True),('d',False)]"""
    words, hl = [], False
    for tok in text.split(" "):
        start = tok.startswith("[")
        if start:
            hl = True
            tok = tok[1:]
        end = "]" in tok
        tok = tok.replace("]", "")
        if tok:
            words.append((tok, hl))
        if end:
            hl = False
        elif start and not hl:
            pass
    return words


def text_layer(text, size, max_w):
    font = ImageFont.truetype(BOLD, size)
    words = parse(text)
    space = font.getlength(" ")
    lines, cur, cur_w = [], [], 0
    for w, hl in words:
        wl = font.getlength(w)
        if cur and cur_w + space + wl > max_w:
            lines.append(cur)
            cur, cur_w = [], 0
        cur_w += (space if cur else 0) + wl
        cur.append((w, hl, wl))
    if cur:
        lines.append(cur)
    lh = int(size * 1.25)
    pad = 30
    img = Image.new("RGBA", (W, lh * len(lines) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        lw = sum(x[2] for x in line) + space * (len(line) - 1)
        x = SAFE_L + (W - SAFE_L - SAFE_R - lw) / 2
        y = pad + i * lh
        for w, hl, wl in line:
            d.text((x, y), w, font=font, fill=YELLOW if hl else (255, 255, 255),
                   stroke_width=max(4, size // 14), stroke_fill=(0, 0, 0))
            x += wl + space
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 150), mask=img.split()[3])
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 8))
    out.alpha_composite(img)
    return out


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def build_timeline(v):
    body = TOTAL - HOOK_T - CTA_T
    weights = [1.5 + len(parse(s)) / 2.6 for s in v["scenes"]]
    k = body / sum(weights)
    tl, t = [("hook", v["hook"], 0.0, HOOK_T)], HOOK_T
    for s, wgt in zip(v["scenes"], weights):
        tl.append(("scene", s, t, t + wgt * k))
        t += wgt * k
    tl.append(("cta", v["cta"], t, TOTAL))
    return tl


def background(theme, t, yy, xx):
    c1 = np.array(theme, dtype=np.float32)
    c2 = np.array([15, 12, 30], dtype=np.float32)
    wave_ = 0.5 + 0.5 * np.sin(yy * 3.0 + xx * 1.5 + t * 0.6)
    mix = np.clip(0.18 + 0.32 * wave_ * (1 - yy * 0.6), 0, 1)[..., None]
    img = c2 + (c1 - c2) * mix
    return img


def render_audio(path, seed):
    sr = 44100
    n = int(sr * TOTAL)
    t = np.arange(n) / sr
    rng = np.random.default_rng(seed)
    bpm = 88
    beat = 60 / bpm
    progs = [
        [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]],
        [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]],
        [[52, 55, 59], [48, 52, 55], [43, 47, 50], [50, 54, 57]],
    ]
    prog = progs[seed % len(progs)]
    out = np.zeros(n, dtype=np.float64)
    bar = beat * 4
    for i in range(int(TOTAL / bar) + 1):
        chord = prog[i % len(prog)]
        s0, s1 = int(i * bar * sr), min(n, int((i + 1) * bar * sr))
        if s0 >= n:
            break
        tt = t[s0:s1] - i * bar
        env = np.minimum(1, tt / 0.4) * np.minimum(1, (bar - tt) / 0.4)
        for m in chord:
            f = 440 * 2 ** ((m - 69) / 12)
            out[s0:s1] += 0.06 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt))
        fb = 440 * 2 ** ((chord[0] - 12 - 69) / 12)
        out[s0:s1] += 0.10 * env * np.sin(2 * np.pi * fb * tt)
    # Drums
    nbeats = int(TOTAL / beat)
    for b in range(nbeats):
        s0 = int(b * beat * sr)
        if b * beat < 1.0:
            continue
        if b % 2 == 0:  # Kick
            L = int(0.25 * sr)
            tt = np.arange(min(L, n - s0)) / sr
            f = 50 + 70 * np.exp(-tt * 30)
            out[s0:s0 + len(tt)] += 0.5 * np.exp(-tt * 12) * np.sin(2 * np.pi * np.cumsum(f) / sr)
        else:  # Snare/Clap
            L = int(0.18 * sr)
            tt = np.arange(min(L, n - s0)) / sr
            out[s0:s0 + len(tt)] += 0.16 * np.exp(-tt * 22) * rng.standard_normal(len(tt))
        for half in (0, 0.5):  # Hi-Hats
            h0 = int((b + half) * beat * sr)
            L = int(0.05 * sr)
            if h0 + L < n:
                hh = rng.standard_normal(L)
                hh = np.diff(hh, prepend=0)
                out[h0:h0 + L] += 0.05 * np.exp(-np.arange(L) / sr * 80) * hh
    fade = np.minimum(1, np.minimum(t / 0.5, (TOTAL - t) / 2.0))
    out *= fade
    out /= max(1e-6, np.abs(out).max()) / 0.8
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def render(v, idx):
    os.makedirs(OUT, exist_ok=True)
    tl = build_timeline(v)
    layers = []
    for kind, text, a, b in tl:
        size = 92 if kind == "hook" else (70 if kind == "cta" else 76)
        layers.append(text_layer(text, size, W - SAFE_L - SAFE_R - 40))
    small = ImageFont.truetype(BOLD, 40)
    # Wasserzeichen (halbtransparent) und großer Handle für den Abspann vorab rendern
    wm = Image.new("RGBA", (W, 80), (0, 0, 0, 0))
    ImageDraw.Draw(wm).text(((W - SAFE_R + SAFE_L) // 2, 40), HANDLE, font=ImageFont.truetype(BOLD, 44),
                            anchor="mm", fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    wm.putalpha(wm.split()[3].point(lambda a_: int(a_ * 0.55)))
    cta_handle = ImageFont.truetype(BOLD, 72)

    gw, gh = W // 8, H // 8
    yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32)
    yy /= gh
    xx /= gw
    rnd = random.Random(idx)
    parts = [(rnd.random() * W, rnd.random() * H, rnd.uniform(2, 7), rnd.uniform(15, 60), rnd.random() * 6.28)
             for _ in range(45)]

    wav = os.path.join(OUT, f".{v['slug']}.wav")
    render_audio(wav, idx)
    mp4 = os.path.join(OUT, f"{v['slug']}.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4,
    ], stdin=subprocess.PIPE)

    nframes = int(TOTAL * FPS)
    n_scenes = len(v["scenes"])
    for f in range(nframes):
        t = f / FPS
        bg = background(v["theme"], t, yy, xx).astype(np.uint8)
        frame = Image.fromarray(bg, "RGB").resize((W, H), Image.BILINEAR).convert("RGBA")
        d = ImageDraw.Draw(frame)
        for (px, py, r, sp, ph) in parts:
            y = (py - sp * t) % H
            x = px + 25 * math.sin(t * 0.5 + ph)
            a = int(60 + 50 * math.sin(t * 1.3 + ph))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
        # Fortschrittsbalken
        d.rectangle((0, 0, W, 12), fill=(255, 255, 255, 50))
        d.rectangle((0, 0, int(W * t / TOTAL), 12), fill=YELLOW + (255,))

        for i, (kind, text, a, b) in enumerate(tl):
            if not (a <= t < b):
                continue
            lt = t - a
            p = ease_out(lt / 0.35)
            outp = ease_out((b - t) / 0.2) if kind != "cta" else 1.0
            layer = layers[i]
            scale = 0.85 + 0.15 * p
            if kind == "hook":
                scale *= 1 + 0.02 * math.sin(t * 6)
            lw, lh = int(layer.width * scale), int(layer.height * scale)
            lay = layer.resize((lw, lh), Image.BILINEAR) if scale != 1 else layer
            alpha = min(p, outp)
            if alpha < 1:
                lay = lay.copy()
                lay.putalpha(lay.split()[3].point(lambda v_, al=alpha: int(v_ * al)))
            y = int(TEXT_CY - lh / 2 + (1 - p) * 60)
            frame.alpha_composite(lay, ((W - lw) // 2, y))
            if kind == "scene":
                label = f"{i}/{n_scenes}"
                d.text((W // 2, 300), label, font=small, anchor="mm", fill=(255, 255, 255, 170),
                       stroke_width=3, stroke_fill=(0, 0, 0))
            if kind == "cta":
                arrow_y = 1250 + int(15 * math.sin(t * 5))
                d.text((W // 2 - 50, arrow_y), "↓  Folge  ↓", font=small, anchor="mm", fill=(255, 255, 255),
                       stroke_width=3, stroke_fill=(0, 0, 0))
                d.text((W // 2 - 50, arrow_y + 90), HANDLE, font=cta_handle, anchor="mm", fill=YELLOW,
                       stroke_width=5, stroke_fill=(0, 0, 0))
        if t < tl[-1][2]:  # Wasserzeichen außer im Abspann
            frame.alpha_composite(wm, (0, 1390))
        ff.stdin.write(frame.convert("RGB").tobytes())
        if f == int(1.0 * FPS):
            frame.convert("RGB").save(os.path.join(OUT, f"{v['slug']}_cover.jpg"), quality=90)
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    print("fertig:", mp4, flush=True)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for i, v in enumerate(VIDEOS):
        if not wanted or v["slug"] in wanted:
            render(v, i)
