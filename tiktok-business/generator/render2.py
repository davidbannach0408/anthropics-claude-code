"""Viral-Stil-Renderer: schnelle Schnitte, Ken-Burns-Zoom, Clips, Wort-für-Wort-Text, Emoji-Pops, SFX.

Nutzung:  python3 render2.py [slug ...]   (vorher: python3 fetch_all.py)
"""
import json
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from fetch import CACHE
from scripts_v2 import V

W, H, FPS = 1080, 1920, 30
TOTAL = 63.0
HANDLE = "@kopfwissen"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "videos_monat1")
FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
YELLOW = (255, 221, 0)
SAFE_L, SAFE_R = 70, 150
TEXT_CY = 1020
SR = 44100


# ---------------------------------------------------------------- Text
def parse(text):
    words, hl = [], False
    for tok in text.split(" "):
        if tok.startswith("["):
            hl, tok = True, tok[1:]
        end = "]" in tok
        tok = tok.replace("]", "")
        if tok:
            words.append((tok, hl))
        if end:
            hl = False
    return words


def word_sprite(word, hl, size):
    font = ImageFont.truetype(FONT, size)
    sw = max(5, size // 11)
    l, t, r, b = font.getbbox(word, stroke_width=sw)
    im = Image.new("RGBA", (r - l + 24, b - t + 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((12 - l, 12 - t), word, font=font, fill=YELLOW if hl else (255, 255, 255), stroke_width=sw,
           stroke_fill=(0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 170), mask=im.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 6))
    out.alpha_composite(im)
    return out, font.getlength(word), (12 - l, 12 - t)


def layout(text, size):
    words = parse(text)
    font = ImageFont.truetype(FONT, size)
    space = font.getlength(" ")
    max_w = W - SAFE_L - SAFE_R
    sprites = [word_sprite(w, hl, size) for w, hl in words]
    lines, cur, cw = [], [], 0
    for i, (_, adv, _) in enumerate(sprites):
        if cur and cw + space + adv > max_w:
            lines.append(cur)
            cur, cw = [], 0
        cw += (space if cur else 0) + adv
        cur.append(i)
    if cur:
        lines.append(cur)
    lh = int(size * 1.18)
    top = TEXT_CY - lh * len(lines) / 2
    placed = [None] * len(sprites)
    for li, line in enumerate(lines):
        lw = sum(sprites[i][1] for i in line) + space * (len(line) - 1)
        x = SAFE_L + (max_w - lw) / 2
        for i in line:
            spr, adv, (ox, oy) = sprites[i]
            placed[i] = (spr, int(x - ox), int(top + li * lh - oy + 10))
            x += adv + space
    return placed, top


def emoji_img(ch, size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    try:
        ImageDraw.Draw(im).text((110, 110), ch, font=f, embedded_color=True, anchor="mm")
    except Exception:
        return None
    bb = im.getbbox()
    if not bb:
        return None
    im = im.crop(bb)
    return im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)


# ---------------------------------------------------------------- Bild/Video
class ImageSource:
    def __init__(self, path, rnd):
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        z = 1.22
        scale = max(W * z / im.width, H * z / im.height)
        self.im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1), Image.LANCZOS)
        self.zin = rnd.random() < 0.6
        self.pan = (rnd.uniform(-1, 1), rnd.uniform(-1, 1))

    def frame(self, p):
        z0, z1 = (1.05, 1.2) if self.zin else (1.2, 1.05)
        z = z0 + (z1 - z0) * p
        base = min(self.im.width / W, self.im.height / H)  # Quellpixel pro Ausgabepixel bei voller Abdeckung
        cw, ch = W * base / z, H * base / z
        cx = self.im.width / 2 + self.pan[0] * (self.im.width - cw) / 2 * (0.3 + 0.7 * p)
        cy = self.im.height / 2 + self.pan[1] * (self.im.height - ch) / 2 * (0.3 + 0.7 * p)
        box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
        return self.im.resize((W, H), Image.BILINEAR, box=box)

    def close(self):
        pass


class VideoSource:
    def __init__(self, path, dur):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                           capture_output=True, text=True)
        try:
            total = float(r.stdout.strip())
        except ValueError:
            total = 0
        start = max(0.0, min(total * 0.25, total - dur - 0.5)) if total > dur + 1 else 0
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-ss", f"{start:.2f}", "-i",
                                   path, "-t", f"{dur + 0.5:.2f}", "-an", "-vf", vf, "-pix_fmt", "rgb24", "-f",
                                   "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.last = Image.new("RGB", (W, H))

    def frame(self, p):
        buf = self.p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            self.last = Image.frombytes("RGB", (W, H), buf)
        return self.last

    def close(self):
        self.p.stdout.close()
        self.p.kill()
        self.p.wait()


def fallback_source(theme):
    class G:
        def frame(self, p):
            yy = np.linspace(0, 1, H // 8)[:, None, None]
            c1, c2 = np.array(theme, np.float32), np.array([15, 12, 30], np.float32)
            img = np.broadcast_to(c2 + (c1 - c2) * (0.5 - 0.4 * yy), (H // 8, W // 8, 3)).astype(np.uint8)
            return Image.fromarray(img).resize((W, H))

        def close(self):
            pass
    return G()


# ---------------------------------------------------------------- Audio
def synth_audio(path, seed, cuts, pops):
    n = int(SR * TOTAL)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    bpm = [118, 124, 112, 128, 120][seed % 5]
    beat = 60 / bpm
    progs = [[57, 53, 48, 55], [50, 46, 53, 48], [52, 48, 43, 50], [45, 53, 48, 55], [55, 52, 48, 50]]
    prog = progs[seed % len(progs)]
    minor = seed % 2 == 0
    out = np.zeros(n)
    bar = beat * 4
    for i in range(int(TOTAL / bar) + 1):
        root = prog[i % 4]
        chord = [root, root + (3 if minor else 4), root + 7, root + 12]
        s0, s1 = int(i * bar * SR), min(n, int((i + 1) * bar * SR))
        if s0 >= n:
            break
        tt = t[s0:s1] - i * bar
        env = np.minimum(1, tt / 0.05) * np.exp(-tt * 0.6)
        for m in chord:  # Pad (Sägezahn-ähnlich, weich)
            f = 440 * 2 ** ((m - 69) / 12)
            out[s0:s1] += 0.035 * env * (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(4 * np.pi * f * tt + 0.3) +
                                         0.2 * np.sin(6 * np.pi * f * tt))
        # Bass: Achtel
        fb = 440 * 2 ** ((root - 24 - 69) / 12)
        for k in range(8):
            b0 = s0 + int(k * beat / 2 * SR)
            L = min(int(beat / 2 * SR * 0.9), n - b0)
            if L <= 0:
                continue
            tb = np.arange(L) / SR
            out[b0:b0 + L] += 0.16 * np.exp(-tb * 6) * np.tanh(3 * np.sin(2 * np.pi * fb * tb))
        # Arpeggio (Pluck) ab Takt 2
        if i >= 1:
            for k in range(8):
                m = chord[[0, 2, 1, 3, 2, 1, 3, 2][k]] + 12
                f = 440 * 2 ** ((m - 69) / 12)
                a0 = s0 + int(k * beat / 2 * SR)
                L = min(int(0.3 * SR), n - a0)
                if L <= 0:
                    continue
                ta = np.arange(L) / SR
                out[a0:a0 + L] += 0.045 * np.exp(-ta * 14) * np.sin(2 * np.pi * f * ta)
    for b in range(int(TOTAL / beat)):
        s0 = int(b * beat * SR)
        if b < 2:
            continue
        L = min(int(0.3 * SR), n - s0)
        tt = np.arange(L) / SR
        f = 45 + 90 * np.exp(-tt * 35)
        out[s0:s0 + L] += 0.55 * np.exp(-tt * 10) * np.sin(2 * np.pi * np.cumsum(f) / SR)  # Kick jede Zählzeit
        if b % 2 == 1:
            L2 = min(int(0.2 * SR), n - s0)
            out[s0:s0 + L2] += 0.18 * np.exp(-np.arange(L2) / SR * 18) * rng.standard_normal(L2)  # Clap
        for half in (0.5,):
            h0 = int((b + half) * beat * SR)
            L3 = int(0.04 * SR)
            if h0 + L3 < n:
                hh = np.diff(rng.standard_normal(L3 + 1))
                out[h0:h0 + L3] += 0.06 * np.exp(-np.arange(L3) / SR * 90) * hh
    # Sidechain-Ducking-Gefühl
    phase = (t % beat) / beat
    out *= 0.6 + 0.4 * np.minimum(1, phase * 4)
    # Whoosh bei jedem Schnitt
    for c in cuts:
        L = int(0.45 * SR)
        s0 = int((c - 0.3) * SR)
        if s0 < 0 or s0 + L > n:
            continue
        noise = rng.standard_normal(L)
        k = np.linspace(0, 1, L)
        env = np.sin(np.pi * k) ** 2
        sm = np.convolve(noise, np.ones(8) / 8, mode="same")
        out[s0:s0 + L] += 0.35 * env * (noise - sm) * (0.3 + k)
    # Pop beim Emoji
    for pt in pops:
        s0 = int(pt * SR)
        L = int(0.08 * SR)
        if s0 + L < n:
            tp = np.arange(L) / SR
            out[s0:s0 + L] += 0.35 * np.exp(-tp * 60) * np.sin(2 * np.pi * (900 - 4000 * tp) * tp)
    out *= np.minimum(1, np.minimum(t / 0.05, (TOTAL - t) / 1.5))
    out = np.tanh(out * 1.2)
    out /= np.abs(out).max() / 0.85
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((out * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- Timeline
def timeline(v):
    beats = v["beats"]
    weights = []
    for i, (txt, _, _) in enumerate(beats):
        n = len(parse(txt))
        weights.append(1.6 + n * 0.36 + (0.6 if i == len(beats) - 1 else 0))
    weights[0] = max(weights[0], 3.2)
    k = TOTAL / sum(weights)
    t, tl = 0.0, []
    for w in weights:
        tl.append((t, t + w * k))
        t += w * k
    tl[-1] = (tl[-1][0], TOTAL)
    return tl


def ease_out_back(x):
    x = min(max(x, 0), 1)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def render(v, idx):
    os.makedirs(OUT, exist_ok=True)
    media = json.load(open(os.path.join(CACHE, f"media_{v['slug']}.json")))
    tl = timeline(v)
    rnd = random.Random(idx * 7 + 1)
    beats = v["beats"]
    n_b = len(beats)

    layouts = []
    emojis = []
    for i, (txt, _, emo) in enumerate(beats):
        size = 112 if i == 0 else (96 if i < n_b - 1 else 86)
        nwords = len(parse(txt))
        if nwords > 9:
            size -= 10
        if nwords > 13:
            size -= 8
        fnt_max = W - SAFE_L - SAFE_R - 10
        while size > 50 and max(ImageFont.truetype(FONT, size).getlength(w) for w, _ in parse(txt)) > fnt_max:
            size -= 4  # sehr lange Wörter müssen in eine Zeile passen
        layouts.append(layout(txt, size))
        emojis.append(emoji_img(emo, 190) if emo else None)

    # Overlay: Abdunkeln für Lesbarkeit (Mitte stärker), Vignette
    yy = np.linspace(-1, 1, H)[:, None]
    xx = np.linspace(-1, 1, W)[None, :]
    a = 0.28 + 0.25 * np.exp(-((yy - 0.06) ** 2) / 0.12) + 0.25 * (xx ** 2 * 0.5 + yy ** 2 * 0.5) ** 1.5
    overlay = Image.fromarray((np.clip(a, 0, 0.8) * 255).astype(np.uint8), "L")
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dark.putalpha(overlay)

    wm = Image.new("RGBA", (W, 80), (0, 0, 0, 0))
    ImageDraw.Draw(wm).text(((W - SAFE_R + SAFE_L) // 2, 40), HANDLE, font=ImageFont.truetype(FONT, 42),
                            anchor="mm", fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    wm.putalpha(wm.split()[3].point(lambda q: int(q * 0.6)))
    cta_font = ImageFont.truetype(FONT, 70)

    cuts = [a_ for a_, _ in tl[1:]]
    pops = [tl[i][0] + 0.25 for i in range(n_b) if emojis[i] is not None]
    wav = os.path.join(OUT, f".{v['slug']}.wav")
    synth_audio(wav, idx, cuts, pops)
    final = os.path.join(OUT, f"{v['slug']}.mp4")
    mp4 = os.path.join(OUT, f".{v['slug']}.part.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "4M", "-bufsize", "8M",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", mp4,
    ], stdin=subprocess.PIPE)

    frame_no = 0
    nframes = int(TOTAL * FPS)
    for bi, (b0, b1) in enumerate(tl):
        m = media[bi]
        dur = b1 - b0
        if m and m["video"]:
            src = VideoSource(m["path"], dur)
        elif m:
            try:
                src = ImageSource(m["path"], rnd)
            except Exception:
                src = fallback_source(v["theme"])
        else:
            src = fallback_source(v["theme"])
        placed, top = layouts[bi]
        nw = len(placed)
        step = min(0.13, 0.5 * dur / max(nw, 1))
        lead = 0.45 if bi == 0 else 0.0  # Hook ist ab Bild 1 sichtbar
        if bi == 0:
            step = 0.03
        emo = emojis[bi]
        is_last = bi == n_b - 1
        while frame_no < nframes and frame_no / FPS < b1:
            t = frame_no / FPS
            lt = t - b0
            p = lt / dur
            frame = src.frame(p).convert("RGBA")
            # Schnitt-Punch: kurzer Zoom
            if lt < 0.2 and bi > 0:
                zz = 1 + 0.08 * (1 - lt / 0.2)
                cw, chh = W / zz, H / zz
                frame = frame.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - chh) / 2, (W + cw) / 2, (H + chh) / 2))
            frame.alpha_composite(dark)
            # Wörter
            for wi, (spr, x, y) in enumerate(placed):
                wt = lt + lead - wi * step
                if wt < 0:
                    break
                s = ease_out_back(wt / 0.18)
                if bi == 0:
                    s *= 1 + 0.025 * math.sin(t * 9)
                if abs(s - 1) > 0.01:
                    sw_, sh_ = max(1, int(spr.width * s)), max(1, int(spr.height * s))
                    sp = spr.resize((sw_, sh_), Image.BILINEAR)
                    frame.alpha_composite(sp, (int(x - (sw_ - spr.width) / 2), int(y - (sh_ - spr.height) / 2)))
                else:
                    frame.alpha_composite(spr, (x, y))
            # Emoji
            if emo is not None and lt > 0.25:
                s = ease_out_back((lt - 0.25) / 0.3)
                bob = 10 * math.sin(t * 4)
                ew, eh = max(1, int(emo.width * s)), max(1, int(emo.height * s))
                e = emo.resize((ew, eh), Image.BILINEAR)
                frame.alpha_composite(e, (int((W - SAFE_R + SAFE_L) / 2 - ew / 2), int(top - 90 - eh / 2 + bob)))
            d = ImageDraw.Draw(frame)
            d.rectangle((0, 0, W, 10), fill=(255, 255, 255, 60))
            d.rectangle((0, 0, int(W * t / TOTAL), 10), fill=YELLOW + (255,))
            if not is_last:
                frame.alpha_composite(wm, (0, 1440))
            else:
                yb = 1420 + int(12 * math.sin(t * 5))
                bw = 560
                x0 = (W - SAFE_R + SAFE_L) // 2 - bw // 2
                d.rounded_rectangle((x0, yb - 60, x0 + bw, yb + 60), radius=60, fill=YELLOW + (255,))
                d.text((x0 + bw // 2, yb), "+ " + HANDLE, font=cta_font, anchor="mm", fill=(15, 12, 30))
            # Weißer Blitz beim Schnitt
            if lt < 0.1 and bi > 0:
                fl = Image.new("RGBA", (W, H), (255, 255, 255, int(150 * (1 - lt / 0.1))))
                frame.alpha_composite(fl)
            rgb = frame.convert("RGB")
            ff.stdin.write(rgb.tobytes())
            if frame_no == int(1.2 * FPS):
                rgb.save(os.path.join(OUT, f"{v['slug']}_cover.jpg"), quality=88)
            frame_no += 1
        src.close()
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    if ff.returncode == 0:
        os.replace(mp4, final)
    print("fertig:", v["slug"], flush=True)


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for i, v in enumerate(V):
        if not wanted or v["slug"] in wanted:
            render(v, i)
