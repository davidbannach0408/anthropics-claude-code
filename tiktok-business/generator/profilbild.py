"""Erzeugt Profilbilder (1080x1080) im Kanal-Look. Nutzung: python3 profilbild.py"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 1080
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profilbild")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
INTER = "/usr/share/fonts/truetype/inter/Inter-Black.ttf" if os.path.exists("/usr/share/fonts/truetype/inter/Inter-Black.ttf") else None
YELLOW = (255, 221, 0)

def find_font(name):
    import subprocess
    p = subprocess.run(["fc-match", "-f", "%{file}", name], capture_output=True, text=True).stdout
    return p

BLACK = find_font("Inter:style=Black")

def bg(c1, c2):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    m = np.clip((xx * 0.4 + yy * 0.6), 0, 1)[..., None]
    img = np.array(c1, np.float32) * (1 - m) + np.array(c2, np.float32) * m
    # weicher Lichtfleck oben links
    d = np.sqrt((xx - 0.3) ** 2 + (yy - 0.25) ** 2)
    img += (np.clip(1 - d * 1.6, 0, 1) ** 2 * 60)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

def emoji(ch, size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox())
    return im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)

def glow(base, layer, pos, color=(0, 0, 0, 160), r=25, off=(0, 18)):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    m = Image.new("L", base.size, 0)
    m.paste(layer.split()[3], pos)
    sh.paste(color, mask=m)
    sh = sh.filter(ImageFilter.GaussianBlur(r))
    base.alpha_composite(sh, off)
    base.alpha_composite(layer, pos)

def ring(img, w=36):
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, S - 1, S - 1), outline=YELLOW, width=w)

def center(img, layer, dy=0):
    return ((S - layer.width) // 2, (S - layer.height) // 2 + dy)

os.makedirs(OUT, exist_ok=True)

# A: Gehirn-Emoji, dunkelblau, gelber Ring
a = bg((40, 60, 140), (15, 12, 30))
e = emoji("🧠", 640)
glow(a, e, center(a, e))
ring(a)
a.convert("RGB").save(os.path.join(OUT, "A_gehirn.png"))

# B: Monogramm "K" (für @kopfwissen), gelb auf lila
b = bg((150, 80, 240), (20, 12, 40))
f = ImageFont.truetype(BLACK, 760)
t = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(t).text((S // 2, S // 2 + 20), "K", font=f, fill=YELLOW, anchor="mm")
t = t.crop(t.getbbox())
glow(b, t, center(b, t, 10))
e = emoji("💡", 230)
glow(b, e, (S - e.width - 170, 150), r=15, off=(0, 10))
b.convert("RGB").save(os.path.join(OUT, "B_monogramm_K.png"))

# C: Gehirn + "60s"-Badge, orange
c = bg((255, 110, 60), (60, 15, 30))
e = emoji("🧠", 560)
glow(c, e, center(c, e, -70))
f = ImageFont.truetype(BLACK, 150)
badge = Image.new("RGBA", (420, 190), (0, 0, 0, 0))
bd = ImageDraw.Draw(badge)
bd.rounded_rectangle((0, 0, 419, 189), radius=95, fill=YELLOW)
bd.text((210, 98), "60s", font=f, fill=(20, 12, 30), anchor="mm")
glow(c, badge, ((S - 420) // 2, 690), r=18, off=(0, 12))
c.convert("RGB").save(os.path.join(OUT, "C_gehirn_60s.png"))

# Vorschau: alle drei rund zugeschnitten, wie TikTok sie zeigt
prev = Image.new("RGB", (3 * 400 + 4 * 40, 480), (245, 245, 245))
mask = Image.new("L", (400, 400), 0)
ImageDraw.Draw(mask).ellipse((0, 0, 399, 399), fill=255)
for i, n in enumerate(["A_gehirn", "B_monogramm_K", "C_gehirn_60s"]):
    im = Image.open(os.path.join(OUT, n + ".png")).resize((400, 400), Image.LANCZOS)
    x = 40 + i * 440
    prev.paste(im, (x, 40), mask)
    ImageDraw.Draw(prev).text((x + 200, 455), n.split("_")[0], font=ImageFont.truetype(BLACK, 36), fill=(40, 40, 40), anchor="mm")
prev.save(os.path.join(OUT, "vorschau.png"))
print("ok")
