import math, random, subprocess, wave, json, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
from tts import speak, SR

W, H, FPS = 720, 1280, 30
BLACK = (20, 20, 20, 255)
HEAD = (246, 231, 203, 255)
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-BoldItalic.ttf"
FONT_B = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
VDIR = "/home/claude/voices_mom"
OUT = "/home/claude/out/Amma_Interview_Script10.mp4"

# ---------------------------------------------------------------- script
ESPEAK = {"OFFICER": ("en-gb+m6", 140, 22, 40), "AMMA": ("en-us+f3", 190, 70, 60), "ARJUN": ("en-us+m3", 160, 50, 50)}
LINES = [
    ("OFFICER", "Good morning. Name?", 0.3),
    ("AMMA",    "Arjun Kumar.", 0.25),
    ("OFFICER", "Madam, I asked the student.", 0.3),
    ("AMMA",    "He is shy. I am his spokesperson.", 0.35),
    ("OFFICER", "Which course?", 0.2),
    ("AMMA",    "Computer Science. Master's. Best course. Sharma ji's son also did it.", 0.45),
    ("OFFICER", "Arjun, why this course?", 0.3),
    ("ARJUN",   "Because...", 0.12),
    ("AMMA",    "Because he loves computers! Since age five! He fixed our mixer!", 0.5),
    ("OFFICER", "Who is sponsoring?", 0.25),
    ("AMMA",    "I am. His father also. His grandmother also. And my bangle.", 0.55),
    ("OFFICER", "Madam, a bangle is not a financial document.", 0.75),
    ("AMMA",    "Sir, it is a very good bangle.", 0.35),
    ("OFFICER", "Please wait outside.", 0.3),
    ("AMMA",    "Okay. I will listen from outside also.", 0.6),
    ("OFFICER", "Arjun. Do you want to say something yourself?", 0.45),
    ("ARJUN",   "Sir... which course did she say?", 0.4),
    ("AMMA",    "COMPUTER SCIENCE!", 0.5),
    ("OFFICER", "Next.", 0.5),
]
EMPH = {"SPOKESPERSON", "BANGLE", "FINANCIAL", "COMPUTER", "SCIENCE", "MIXER", "NEXT", "SHY"}
MUFFLE = {17}
STAMP_AFTER = {11, 18}

HAVE_EDGE = os.path.exists(VDIR + "/voices.json")
def load_mp3(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def fit_words(text, words, lead, dur):
    ws = [(max(0.0, w[0] - lead), w[1].strip(".,!?")) for w in words if w[1].strip(".,!?")]
    if ws: return ws
    toks = text.replace("...", " ").split(); wts = [len(x) + 2 for x in toks]; tot = sum(wts); out = []; c = 0
    for tk, wt in zip(toks, wts): out.append((c / tot * dur, tk.strip(".,!?"))); c += wt
    return out
if HAVE_EDGE:
    META = json.load(open(VDIR + "/voices.json"))
    LINES = [(m["who"], m["text"], p[2]) for m, p in zip(META["lines"], LINES)]
t = 0.35
tl = []; audio_parts = []
for i, (spk, text, pause) in enumerate(LINES):
    if HAVE_EDGE:
        a = load_mp3(VDIR + "/" + META["lines"][i]["file"])
        nz = np.nonzero(np.abs(a) > 0.01)[0]
        lead = max(0.0, nz[0] / SR - 0.03) if len(nz) else 0.0
        a = a[int(lead * SR): (nz[-1] + int(0.06 * SR)) if len(nz) else None]
        if i in MUFFLE: a = np.convolve(a, np.ones(7) / 7, mode="same") * 1.25
        dur = len(a) / SR
        words = fit_words(text, META["lines"][i]["words"], lead, dur)
    else:
        v, r, p, g = ESPEAK[spk]
        a, words = speak(text, v, r, p, g)
        nz = np.nonzero(np.abs(a) > 0.01)[0]
        if len(nz): a = a[: nz[-1] + int(0.05 * SR)]
        dur = len(a) / SR
    tl.append(dict(i=i, spk=spk, text=text, t0=t, t1=t + dur, words=[(t + w[0], w[1]) for w in words]))
    audio_parts.append((t, a))
    t += dur + pause
T_LAUGH = tl[-1]["t1"] + 0.35
LAUGH_LEN = 3.2
TOTAL = T_LAUGH + LAUGH_LEN + 0.4

N = int(TOTAL * SR)
mix = np.zeros(N, np.float32)
def put(start, a, gain=1.0):
    s = int(start * SR); e = min(N, s + len(a))
    if s < N: mix[s:e] += a[: e - s] * gain
for st, a in audio_parts: put(st, a, 0.9)
rng = np.random.default_rng(3)
def thump():
    n = int(0.35 * SR); tt = np.arange(n) / SR
    noise = np.convolve(rng.standard_normal(n) * np.exp(-tt * 55), np.ones(12) / 12, mode="same")
    return (noise * 0.8 + np.sin(2 * np.pi * 95 * tt) * np.exp(-tt * 22) * 0.9 + np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 90) * 0.5).astype(np.float32)
STAMP_T = {i: tl[i]["t1"] + 0.12 for i in STAMP_AFTER}
for i, th in STAMP_T.items(): put(th, thump(), 1.0)
n = int(0.4 * SR); tt = np.arange(n) / SR
put(0.0, (np.convolve(rng.standard_normal(n) * np.sin(np.pi * tt / 0.4) ** 2, np.ones(40) / 40, mode="same") * 0.25).astype(np.float32))
# "ding" when the bangle is mentioned
def ding():
    n = int(0.7 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1760 * tt) * np.exp(-tt * 6) * 0.35 + np.sin(2 * np.pi * 2637 * tt) * np.exp(-tt * 8) * 0.2).astype(np.float32)
BANGLE_T = []
for i in (10, 12):
    for ws, w in tl[i]["words"]:
        if w.lower().startswith("bangle"): BANGLE_T.append(ws); put(ws, ding(), 0.8)
if HAVE_EDGE:
    for k, off in enumerate([0.0, 0.18, 0.33]):
        a = load_mp3(f"{VDIR}/laugh_{k}.mp3")
        nz = np.nonzero(np.abs(a) > 0.01)[0]
        if len(nz): a = a[max(0, nz[0] - int(0.03 * SR)): nz[-1]]
        a = a[: int((LAUGH_LEN - off) * SR)].copy()
        fl = min(len(a), int(0.5 * SR)); a[-fl:] *= np.linspace(1, 0, fl)
        put(T_LAUGH + off, a, 0.8)
else:
    for k, (voice, pitch, off) in enumerate([("en-us+m3", 85, 0.0), ("en-us+m1", 70, 0.18), ("en-us+f3", 95, 0.33)]):
        a, _ = speak("ha ha ha ha ha ha ha ha", voice, 210, pitch, 70)
        put(T_LAUGH + off, a[: int((LAUGH_LEN - off) * SR)], 0.55)
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
with wave.open("/home/claude/build/audio4.wav", "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix * 32767).astype(np.int16).tobytes())
json.dump(dict(total=TOTAL, lines=tl, laugh=T_LAUGH, edge=HAVE_EDGE), open("/home/claude/out/timings4.json", "w"), indent=1)

# ---------------------------------------------------------------- scene
def vgrad(w, h, top, bot):
    a = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a).astype(np.uint8)
    return Image.fromarray(np.repeat(arr, w, axis=1), "RGB").convert("RGBA")

OFF_X, OFF_HEAD_Y, BENCH_TOP = 150, 560, 700
ARJUN_X, AMMA_X0, FEET_Y = 450, 590, 905
OSC, DSC = 0.95, 0.85

def make_bg():
    im = Image.new("RGBA", (W, H), (200, 196, 186, 255)); im.paste(vgrad(W, 800, (206, 222, 214), (226, 236, 228)), (0, 0))
    d = ImageDraw.Draw(im)
    cone = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cone)
    cd.polygon([(300, 0), (420, 0), (660, 800), (60, 800)], fill=(255, 252, 232, 55)); cone = cone.filter(ImageFilter.GaussianBlur(25))
    im = Image.alpha_composite(im, cone); d = ImageDraw.Draw(im)
    # LED "now serving" panel
    d.rounded_rectangle([40, 60, 250, 150], radius=10, fill=(22, 24, 28, 255), outline=BLACK, width=4)
    d.text((145, 84), "NOW SERVING", font=ImageFont.truetype(FONT_B, 17), fill=(200, 200, 200, 255), anchor="mm")
    d.text((145, 122), "47", font=ImageFont.truetype(FONT_B, 40), fill=(255, 70, 50, 255), anchor="mm")
    # clock
    d.ellipse([280, 70, 360, 150], fill=(250, 248, 238, 255), outline=BLACK, width=5)
    d.line([320, 110, 320, 82], fill=BLACK, width=4); d.line([320, 110, 342, 120], fill=BLACK, width=4)
    for k in range(12):
        a = k * math.pi / 6; d.line([320 + 33 * math.sin(a), 110 - 33 * math.cos(a), 320 + 37 * math.sin(a), 110 - 37 * math.cos(a)], fill=BLACK, width=2)
    # window sign + poster
    d.rectangle([40, 200, 260, 262], fill=(60, 90, 140, 255), outline=BLACK, width=4)
    d.text((150, 231), "WINDOW 3", font=ImageFont.truetype(FONT_B, 28), fill=(255, 255, 255, 255), anchor="mm")
    d.rectangle([566, 215, 690, 340], fill=(250, 244, 220, 255), outline=(120, 84, 48, 255), width=6)
    pf = ImageFont.truetype(FONT_B, 17)
    for k, tx in enumerate(["KNOW", "YOUR", "COURSE", "(PLEASE)"]): d.text((628, 240 + k * 26), tx, font=pf, fill=(150, 40, 40, 255) if k != 3 else (90, 90, 90, 255), anchor="mm")
    d.rectangle([0, 640, W, 790], fill=(122, 142, 160, 255))               # wainscot
    for x in range(40, W, 120): d.rectangle([x, 668, x + 90, 764], outline=(96, 116, 136, 255), width=3)
    d.line([0, 640, W, 640], fill=(80, 100, 118, 255), width=5)
    d.rectangle([0, 790, W, H], fill=(206, 202, 192, 255))                 # tiled floor
    d.line([0, 790, W, 790], fill=(80, 100, 118, 255), width=5)
    for i in range(0, W + 120, 120):
        d.line([i, 790, i - 140, H], fill=(190, 186, 176, 255), width=2)
    for j in range(14): d.line([0, 830 + j * 38, W, 830 + j * 38], fill=(190, 186, 176, 255), width=2)
    # queue line stripe on the floor
    d.rectangle([300, 950, 720, 962], fill=(236, 190, 50, 255))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for cx2 in (ARJUN_X, AMMA_X0): sd.ellipse([cx2 - 50, 888, cx2 + 50, 916], fill=(40, 40, 30, 80))
    sd.ellipse([0, 990, 340, 1040], fill=(40, 40, 30, 70))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(5)))
    g = (np.random.default_rng(5).standard_normal((H, W)) * 5).astype(np.int16)
    arr = np.array(im).astype(np.int16); arr[..., :3] = np.clip(arr[..., :3] + g[..., None], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.5) / (H * 0.7)) ** 2)
    v = np.zeros((H, W, 4), np.uint8); v[..., 3] = np.clip((r - 0.55) * 140, 0, 90).astype(np.uint8); v[..., :3] = (30, 30, 24)
    return Image.fromarray(v, "RGBA")

def make_bench():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, BENCH_TOP, 300, 1010], fill=(150, 160, 170, 255), outline=BLACK, width=5)
    d.rectangle([0, BENCH_TOP, 306, BENCH_TOP + 34], fill=(196, 206, 214, 255), outline=BLACK, width=5)
    for x in (20, 120, 220): d.rectangle([x, BENCH_TOP + 70, x + 85, 960], outline=(120, 130, 142, 255), width=4)
    d.rectangle([40, 790, 270, 842], fill=(40, 50, 70, 255), outline=BLACK, width=3)
    d.text((155, 816), "VISA INTERVIEW", font=ImageFont.truetype(FONT, 22), fill=(236, 240, 246, 255), anchor="mm")
    d.rectangle([205, BENCH_TOP - 16, 250, BENCH_TOP], fill=(60, 70, 100, 255), outline=BLACK, width=3)   # stamp pad
    d.rectangle([20, BENCH_TOP - 10, 110, BENCH_TOP + 2], fill=(250, 250, 244, 255), outline=BLACK, width=3)
    d.rectangle([32, BENCH_TOP - 18, 100, BENCH_TOP - 8], fill=(240, 240, 232, 255), outline=BLACK, width=3)
    return im

# ---------------------------------------------------------------- sprites
S = 3; SW, SH = 300, 520; CXS = 130
_cache = {}
HAIR = (104, 66, 38, 255)
def sprite(kind, shirt, eyes, look, mouth, pose, sweat, scale):
    key = (kind, shirt, eyes, look, mouth, pose, sweat, scale)
    if key in _cache: return _cache[key]
    im = Image.new("RGBA", (SW * S, SH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda x, y: (x * S, y * S)
    def stroke(pts, w, col=BLACK):
        d.line([P(*p) for p in pts], fill=col, width=int(w * S), joint="curve")
        for p in (pts[0], pts[-1]): d.ellipse([P(p[0] - w / 2, p[1] - w / 2), P(p[0] + w / 2, p[1] + w / 2)], fill=col)
    def circ(c, r, fill, outline=None, w=0):
        d.ellipse([P(c[0] - r, c[1] - r), P(c[0] + r, c[1] + r)], fill=fill, outline=outline, width=int(w * S))
    officer = kind == "OFFICER"; amma = kind == "AMMA"; arjun = kind == "ARJUN"
    if officer: body = [(80, 212), (180, 400)]
    else:
        body = [(96, 212), (164, 340)]
        if amma:
            d.polygon([P(96, 330), P(164, 330), P(182, 395), P(78, 395)], fill=(52, 56, 98, 255), outline=BLACK)
            for sx in (-1, 1):
                stroke([(130 + sx * 16, 395), (130 + sx * 19, 490)], 7)
                d.ellipse([P(130 + sx * 22 - 20, 490), P(130 + sx * 22 + 20, 508)], fill=BLACK)
        else:
            for sx in (-1, 1):
                stroke([(130 + sx * 15, 330), (130 + sx * 19, 488)], 26)
                stroke([(130 + sx * 15, 330), (130 + sx * 19, 488)], 18, (74, 90, 126, 255))
                d.ellipse([P(130 + sx * 22 - 20, 490), P(130 + sx * 22 + 20, 508)], fill=BLACK)
    if amma:   # hair behind head and shoulders
        d.rounded_rectangle([P(66, 120), P(194, 226)], radius=40 * S, fill=HAIR, outline=BLACK, width=3 * S)
    d.rounded_rectangle([P(*body[0]), P(*body[1])], radius=18 * S, fill=shirt, outline=BLACK, width=4 * S)
    if officer:
        d.polygon([P(112, 214), P(148, 214), P(130, 270)], fill=(240, 244, 250, 255), outline=BLACK)
        d.polygon([P(125, 226), P(135, 226), P(138, 300), P(130, 310), P(122, 300)], fill=(150, 30, 40, 255), outline=BLACK)
        d.line([P(130, 270), P(100, 340)], fill=BLACK, width=3 * S); d.line([P(130, 270), P(160, 340)], fill=BLACK, width=3 * S)
    elif arjun:
        d.arc([P(96, 196), P(164, 250)], 20, 160, fill=BLACK, width=4 * S)          # hood opening
        d.line([P(112, 226), P(110, 262)], fill=(250, 250, 240, 255), width=3 * S); d.line([P(148, 226), P(150, 262)], fill=(250, 250, 240, 255), width=3 * S)
        d.line([P(104, 214), P(100, 330)], fill=(40, 40, 46, 255), width=5 * S); d.line([P(156, 214), P(160, 330)], fill=(40, 40, 46, 255), width=5 * S)  # backpack straps
    elif amma:
        d.line([P(100, 300), P(160, 300)], fill=(52, 56, 98, 255), width=5 * S)
    L0, R0 = (98, 228), (162, 228)
    arms = {
        "down": ([L0, (88, 285), (86, 328)], [R0, (172, 285), (174, 328)]),
        "gesture": ([L0, (88, 285), (86, 328)], [R0, (196, 252), (214, 212)]),
        "gesture2": ([L0, (70, 262), (52, 214)], [R0, (172, 285), (174, 328)]),
        "point_left": ([L0, (50, 236), (0, 242)], [R0, (172, 285), (174, 328)]),
        "shock": ([L0, (66, 262), (88, 198)], [R0, (194, 262), (172, 198)]),
        "shrug": ([L0, (66, 270), (46, 238)], [R0, (194, 270), (214, 238)]),
        "cover": ([L0, (88, 285), (86, 328)], [R0, (182, 238), (140, 192)]),
        "judge_rest": ([L0, (70, 300), (110, 340)], [R0, (190, 300), (150, 340)]),
        "judge_point": ([L0, (70, 300), (110, 340)], [R0, (215, 238), (276, 252)]),
        "stamp_up": ([L0, (70, 300), (110, 340)], [R0, (205, 215), (222, 120)]),
        "stamp_down": ([L0, (70, 300), (110, 340)], [R0, (208, 280), (226, 330)]),
    }[pose]
    for pts in arms:
        stroke(pts, 7); circ(pts[-1], 9, BLACK)
    if amma: circ(arms[1][-1], 12, None, (236, 190, 50, 255), 3.5); circ(arms[0][-1], 12, None, (236, 190, 50, 255), 3.5)   # bangles
    if pose == "stamp_up": d.rectangle([P(196, 92), P(250, 112)], fill=(60, 70, 100, 255), outline=BLACK, width=3 * S)
    if pose == "stamp_down": d.rectangle([P(198, 318), P(252, 338)], fill=(60, 70, 100, 255), outline=BLACK, width=3 * S)
    if officer:
        for sx in (-1, 1): d.ellipse([P(130 + sx * 56 - 13, 118), P(130 + sx * 56 + 13, 170)], fill=(190, 190, 190, 255), outline=BLACK, width=3 * S)
    circ((130, 150), 58, HEAD, BLACK, 4.5)
    if amma:
        d.chord([P(72, 92), P(188, 208)], 200, 340, fill=HAIR, outline=BLACK, width=3 * S)     # fringe
        circ((130, 139), 4.5, (200, 40, 50, 255))                                                # bindi
    d.arc([P(78, 98), P(182, 202)], 210, 250, fill=(255, 250, 238, 255), width=int(5 * S))
    if eyes == "nervous":
        for sx in (-1, 1): d.ellipse([P(130 + sx * 36 - 11, 168), P(130 + sx * 36 + 11, 180)], fill=(240, 150, 150, 140))
    for sx in (-1, 1):
        ex, ey = 130 + sx * 21, 148
        if eyes in ("laugh", "blink"):
            if eyes == "laugh": d.arc([P(ex - 15, ey - 8), P(ex + 15, ey + 16)], 200, 340, fill=BLACK, width=4 * S)
            else: stroke([(ex - 14, ey + 2), (ex + 14, ey + 2)], 4)
            continue
        r = 19 if eyes == "shock" else 16
        circ((ex, ey), r, (255, 255, 255, 255), BLACK, 3.5)
        pr = 3.5 if eyes == "shock" else 6
        dy = 5 if eyes == "nervous" else 2
        circ((ex + look * 6, ey + dy), pr, BLACK); circ((ex + look * 6 - 2, ey + dy - 2), 1.6, (255, 255, 255, 255))
        if eyes == "deadpan":
            d.rectangle([P(ex - 17, ey - 19), P(ex + 17, ey - 1)], fill=HEAD if not amma else HEAD)
            stroke([(ex - 16, ey - 1), (ex + 16, ey - 1)], 3.5)
        if officer: circ((ex, ey), 23, None, BLACK, 3)
        if amma:
            for k in (-1, 0, 1): stroke([(ex + sx * 14, ey - 8 + k * 6), (ex + sx * (21 + (1 if k else 0) * 0), ey - 12 + k * 8)], 2.5)
        if not officer:
            if eyes == "shock": d.arc([P(ex - 16, ey - 38), P(ex + 16, ey - 14)], 205, 335, fill=BLACK, width=4 * S)
            elif eyes == "nervous": stroke([(ex - 13, ey - 26 + (4 if sx > 0 else -2)), (ex + 13, ey - 26 + (-2 if sx > 0 else 4))], 3.5)
            elif eyes == "deadpan": stroke([(ex - 14, ey - 21), (ex + 14, ey - 21)], 3.5)
    if officer:
        stroke([(126, 146), (134, 146)], 3)
        for sx in (-1, 1): stroke([(130 + sx * 21 - 15, 118), (130 + sx * 21 + 15, 114 + (4 if sx < 0 else 0))], 6, (150, 150, 150, 255))
    mx, my = 130, 188
    lip = (190, 70, 90, 255) if amma else BLACK
    if mouth == "closed": stroke([(mx - 9, my), (mx + 9, my)], 3.5, lip)
    elif mouth == "small": d.ellipse([P(mx - 7, my - 6), P(mx + 7, my + 6)], fill=BLACK)
    elif mouth == "wide": d.ellipse([P(mx - 13, my - 8), P(mx + 13, my + 12)], fill=BLACK); d.ellipse([P(mx - 7, my + 3), P(mx + 7, my + 11)], fill=(200, 80, 80, 255))
    elif mouth == "o": circ((mx, my), 8, BLACK)
    elif mouth == "wobble": d.arc([P(mx - 12, my - 2), P(mx + 12, my + 14)], 200, 340, fill=BLACK, width=4 * S)
    elif mouth == "grin":
        d.chord([P(mx - 22, my - 14), P(mx + 22, my + 22)], 0, 180, fill=BLACK)
        d.chord([P(mx - 13, my - 2), P(mx + 13, my + 14)], 0, 180, fill=(200, 80, 80, 255))
        d.rectangle([P(mx - 18, my - 14), P(mx + 18, my - 8)], fill=(255, 255, 255, 255))
    if sweat:
        d.polygon([P(190, 92), P(180, 114), P(200, 114)], fill=(110, 198, 255, 255), outline=BLACK)
        circ((190, 116), 10, (110, 198, 255, 255), BLACK, 2)
    out = im.resize((int(SW * scale), int(SH * scale)), Image.LANCZOS)
    _cache[key] = out
    return out

# ---------------------------------------------------------------- state logic
def line_at(t):
    for L in tl:
        if L["t0"] - 0.02 <= t <= L["t1"] + 0.04: return L
    return None
def speaking(L, t):
    if not L: return False
    for k, (ws, _) in enumerate(L["words"]):
        we = L["words"][k + 1][0] if k + 1 < len(L["words"]) else L["t1"]
        if ws <= t <= we - 0.04: return True
    return False
def mouth_for(t, L):
    if not speaking(L, t): return "closed"
    return ["small", "wide", "wide", "small"][int(t * 13) % 4]
PHASE = {"OFFICER": 0.0, "ARJUN": 2.1, "AMMA": 3.3}
def blinking(name, t): return ((t * 0.8 + PHASE[name]) % 3.3) < 0.13
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

XOFF, XPEEK = 940, 700
def amma_x(t):
    e0 = tl[14]["t0"] + 0.9; e1 = e0 + 0.9
    p0 = tl[17]["t0"] - 0.2; p1 = p0 + 0.2; q0 = tl[17]["t1"] + 0.25; q1 = q0 + 0.25
    if t < e0: return AMMA_X0
    if t < e1: return AMMA_X0 + (XOFF - AMMA_X0) * ease((t - e0) / 0.9)
    if t < p0: return XOFF
    if t < p1: return XOFF + (XPEEK - XOFF) * ease((t - p0) / 0.2)
    if t < q0: return XPEEK
    if t < q1: return XPEEK + (XOFF - XPEEK) * ease((t - q0) / 0.25)
    if t < T_LAUGH: return XOFF
    if t < T_LAUGH + 0.25: return XOFF + (XPEEK - XOFF) * ease((t - T_LAUGH) / 0.25)
    return XPEEK
AMMA_POSE = {1: "gesture", 3: "gesture2", 5: "gesture", 8: "point_left", 10: "gesture2", 12: "shock", 14: "gesture", 17: "shock"}
OFF_POINT = {2, 13}

def char_state(name, t, L):
    spk = L["spk"] if L else None
    laugh = t >= T_LAUGH - 0.05
    st = dict(eyes="open", look=-1, mouth="closed", pose="down", sweat=False, dy=int(2.5 * math.sin(t * 2.3 + PHASE[name])))
    if name == "OFFICER":
        st.update(eyes="deadpan", look=1, pose="judge_rest")
        if spk == "OFFICER":
            st["mouth"] = mouth_for(t, L)
            if L["i"] in OFF_POINT and t > L["t0"] + 0.3: st["pose"] = "judge_point"
        for i, th in STAMP_T.items():
            if th - 0.4 <= t < th: st["pose"] = "stamp_up"
            elif th <= t < th + 0.22: st["pose"] = "stamp_down"
        if blinking(name, t): st["eyes"] = "blink"
        return st
    if name == "ARJUN":
        st.update(eyes="nervous", look=1)
        if spk == "AMMA": st.update(eyes="deadpan", look=1)
        if spk == "ARJUN":
            st["mouth"] = mouth_for(t, L); st["eyes"] = "nervous"; st["look"] = -1
            if L["i"] == 16: st["pose"] = "shrug"
        if t >= tl[15]["t0"]: st["sweat"] = True
        if tl[14]["t0"] + 2.0 < t < tl[17]["t0"] - 0.3 and spk != "ARJUN": st.update(eyes="nervous", look=-1)
        if t >= tl[17]["t0"]: st.update(eyes="deadpan", look=1, sweat=True)
        if laugh: st.update(eyes="deadpan", look=1, mouth="wobble", sweat=True)
        if st["eyes"] in ("open", "deadpan") and blinking(name, t): st["eyes"] = "blink"
        return st
    # AMMA
    st.update(look=-1)
    if spk == "AMMA":
        st["mouth"] = mouth_for(t, L)
        st["pose"] = AMMA_POSE.get(L["i"], "gesture" if int(t * 1.8) % 2 == 0 else "gesture2")
        st["eyes"] = "shock" if L["i"] in (8, 17) and speaking(L, t) else "open"
    if spk == "OFFICER" and L["i"] == 11: st["eyes"] = "deadpan"
    if tl[14]["t0"] + 0.9 < t < tl[14]["t0"] + 1.8: st["dy"] = int(8 * abs(math.sin((t - tl[14]["t0"]) * 9)))
    if laugh: st.update(eyes="laugh", mouth="grin", pose="cover", look=0, dy=int(8 * abs(math.sin((t - T_LAUGH) * 15))))
    if st["eyes"] in ("open", "deadpan") and blinking(name, t): st["eyes"] = "blink"
    return st

def words_by(spk, t):
    c = 0
    for L in tl:
        if L["spk"] == spk:
            c += sum(1 for ws, w in L["words"] if ws <= t)
    return c

# ---------------------------------------------------------------- overlays
font_cache = {}
def font(sz, path=FONT):
    k = (sz, path)
    if k not in font_cache: font_cache[k] = ImageFont.truetype(path, sz)
    return font_cache[k]
def caption_at(t):
    if t >= T_LAUGH + 0.1 and t < T_LAUGH + LAUGH_LEN - 0.2:
        k = int((t - T_LAUGH) / 0.55); return ("HA HA HA" if k % 2 == 0 else "HAHAHA"), T_LAUGH + k * 0.55
    for L in tl:
        if L["t0"] - 0.02 <= t <= L["t1"] + 0.15:
            cur = None; st = L["t0"]
            for ws, w in L["words"]:
                if ws <= t + 0.01: cur, st = w, ws
            return (cur, st) if cur else None
    return None
def pop_scale(age):
    if age < 0.07: return 0.8 + 0.4 * age / 0.07
    if age < 0.14: return 1.2 - 0.2 * (age - 0.07) / 0.07
    return 1.0
def draw_arrow(d, x, y):
    red = (226, 30, 30, 255)
    d.line([x - 95, y - 130, x - 28, y - 28], fill=BLACK, width=18); d.line([x - 95, y - 130, x - 28, y - 28], fill=red, width=11)
    d.polygon([(x - 8, y), (x - 54, y - 20), (x - 20, y - 58)], fill=red, outline=BLACK)
def make_stamp(text, sub=None):
    f0 = 92
    while font(f0).getlength(text) > 440 and f0 > 30: f0 -= 4
    im = Image.new("RGBA", (520, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im); red = (200, 30, 40, 255)
    d.rounded_rectangle([10, 10, 510, 210], radius=26, outline=red, width=10); d.rounded_rectangle([26, 26, 494, 194], radius=18, outline=red, width=3)
    sf = 34
    if sub:
        while font(sf).getlength(sub) > 440 and sf > 18: sf -= 2
    d.text((260, 105 if not sub else 92), text, font=font(f0), fill=red, anchor="mm")
    if sub: d.text((260, 160), sub, font=font(sf), fill=red, anchor="mm")
    arr = np.array(im); arr[..., 3] = (arr[..., 3] * (np.random.default_rng(1).random(arr.shape[:2]) > 0.12)).astype(np.uint8)
    return Image.fromarray(arr, "RGBA").rotate(8, expand=True, resample=Image.BICUBIC)
STAMPS = {11: make_stamp("NOT FINANCIAL", "DOCUMENT"), 18: make_stamp("BY AMMA", "INTERVIEW COMPLETED")}
def make_emoji(sz=150):
    S2 = 4; im = Image.new("RGBA", (sz * S2, sz * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = sz * S2 / 2
    d.ellipse([8, 8, sz * S2 - 8, sz * S2 - 8], fill=(255, 205, 50, 255), outline=(190, 130, 20, 255), width=10)
    for sx in (-1, 1):
        ex = c + sx * sz * S2 * 0.2
        d.arc([ex - 60, c - 90, ex + 60, c + 10], 200, 340, fill=(110, 60, 10, 255), width=22)
        d.ellipse([ex - 22 + sx * 70, c + 10, ex + 22 + sx * 70, c + 70], fill=(110, 190, 255, 255))
    d.chord([c - 170, c - 20, c + 170, c + 190], 0, 180, fill=(100, 40, 20, 255)); d.chord([c - 110, c + 50, c + 110, c + 175], 0, 180, fill=(220, 90, 90, 255))
    d.rectangle([c - 150, c - 22, c + 150, c + 25], fill=(255, 255, 255, 255))
    return im.rotate(18, resample=Image.BICUBIC).resize((sz, sz), Image.LANCZOS)
EMOJI = make_emoji()
def make_bangle(sz=120):
    S2 = 4; im = Image.new("RGBA", (sz * S2, sz * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = sz * S2 / 2
    d.ellipse([20, 20, sz * S2 - 20, sz * S2 - 20], fill=(236, 186, 48, 255), outline=(150, 100, 10, 255), width=8)
    d.ellipse([c - 105, c - 105, c + 105, c + 105], fill=(0, 0, 0, 0), outline=(150, 100, 10, 255), width=8)
    d.arc([40, 40, sz * S2 - 40, sz * S2 - 40], 200, 260, fill=(255, 245, 190, 255), width=18)
    for k in range(10):
        a = k * math.pi / 5; d.ellipse([c + 160 * math.cos(a) - 9, c + 160 * math.sin(a) - 9, c + 160 * math.cos(a) + 9, c + 160 * math.sin(a) + 9], fill=(150, 100, 10, 255))
    im = im.resize((sz, sz), Image.LANCZOS)
    arr = np.array(im)
    # punch the hole
    yy, xx = np.mgrid[0:sz, 0:sz]; hole = ((xx - sz / 2) ** 2 + (yy - sz / 2) ** 2) < (sz * 0.25) ** 2; arr[hole, 3] = 0
    return Image.fromarray(arr, "RGBA")
BANGLE = make_bangle()

def draw_scoreboard(fr, t):
    d = ImageDraw.Draw(fr, "RGBA")
    d.rounded_rectangle([396, 40, 702, 190], radius=16, fill=(20, 22, 30, 215), outline=(255, 255, 255, 120), width=2)
    d.text((549, 64), "WORDS SPOKEN", font=font(19, FONT_B), fill=(210, 210, 220, 255), anchor="mm")
    for row, (nm, col, spk) in enumerate([("AMMA", (176, 130, 226, 255), "AMMA"), ("ARJUN", (236, 196, 40, 255), "ARJUN")]):
        y = 106 + row * 44; n = words_by(spk, t)
        d.text((412, y), nm, font=font(19, FONT_B), fill=(255, 255, 255, 255), anchor="lm")
        d.rounded_rectangle([508, y - 11, 508 + 120, y + 11], radius=8, fill=(60, 62, 74, 255))
        bw = min(120, int(n * 2.2))
        if bw > 0: d.rounded_rectangle([508, y - 11, 508 + max(bw, 12), y + 11], radius=8, fill=col)
        d.text((690, y), str(n), font=font(24, FONT_B), fill=col, anchor="rm")

BG = make_bg(); BENCH = make_bench(); VIG = make_vignette()
def render(t):
    L = line_at(t)
    fr = BG.copy()
    os_ = char_state("OFFICER", t, L)
    sp = sprite("OFFICER", (40, 52, 90, 255), os_["eyes"], os_["look"], os_["mouth"], os_["pose"], False, OSC)
    fr.paste(sp, (int(OFF_X - CXS * OSC), int(OFF_HEAD_Y - 150 * OSC) + os_["dy"]), sp)
    fr.alpha_composite(BENCH)
    # Arjun and Amma
    for name, shirt, cx in (("ARJUN", (236, 196, 40, 255), ARJUN_X), ("AMMA", (166, 120, 206, 255), amma_x(t))):
        s = char_state(name, t, L)
        sp = sprite(name, shirt, s["eyes"], s["look"], s["mouth"], s["pose"], s["sweat"], DSC)
        x = int(cx - CXS * DSC)
        if x < W: fr.paste(sp, (x, int(FEET_Y - 506 * DSC - s["dy"])), sp)
    # bangle pop-ins
    for bt in BANGLE_T:
        age = t - bt
        if 0 <= age < 1.0:
            k = 0.5 + 0.9 * ease(age / 0.25) if age < 0.25 else 1.4 - 0.4 * min(1, (age - 0.25) / 0.2)
            if age > 0.7: k *= 1 - (age - 0.7) / 0.3
            bg_ = BANGLE.resize((max(2, int(120 * k)), max(2, int(120 * k))), Image.LANCZOS).rotate(age * 120, resample=Image.BICUBIC)
            fr.alpha_composite(bg_, (int(AMMA_X0 - 150 - bg_.width / 2 + 40), int(470 - bg_.height / 2)))
    for i, th in STAMP_T.items():
        age = t - th
        if 0 <= age < 1.4:
            base = STAMPS[i]; k = 1.9 - 0.9 * min(1, age / 0.12)
            st_im = base.resize((int(base.width * 0.62 * k), int(base.height * 0.62 * k)), Image.LANCZOS)
            if age > 1.05: st_im.putalpha(st_im.split()[3].point(lambda v: int(v * (1 - (age - 1.05) / 0.35))))
            fr.alpha_composite(st_im, (int(W / 2 - 20 - st_im.width / 2), int(300 - st_im.height / 2)))
    d = ImageDraw.Draw(fr)
    if t < 2.0: draw_arrow(d, AMMA_X0 + 30, FEET_Y - 408 * DSC - 14)
    if t > 0.4: draw_scoreboard(fr, t)
    cap = caption_at(t)
    if cap:
        w, st0 = cap; w = w.upper().strip(".,!?")
        sz = 66 if w in EMPH else 56
        layer = Image.new("RGBA", (680, 180), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        ld.text((340, 90), w, font=font(sz), fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255), anchor="mm")
        k = pop_scale(t - st0)
        if k != 1.0: layer = layer.resize((int(680 * k), int(180 * k)), Image.LANCZOS)
        fr.alpha_composite(layer, (int(W / 2 - layer.width / 2), int(440 - layer.height / 2)))
    if t >= T_LAUGH + 0.05:
        k = 1 + 0.08 * math.sin((t - T_LAUGH) * 14)
        em = EMOJI.resize((int(150 * k), int(150 * k)), Image.LANCZOS)
        fr.alpha_composite(em, (30 - (em.width - 150) // 2, 230 - (em.height - 150) // 2))
    fr.alpha_composite(VIG)
    img = fr.convert("RGB")
    t_in = tl[15]["t0"]
    if t_in <= t < T_LAUGH - 0.05:
        z = 1 + 0.06 * (t - t_in) / (T_LAUGH - t_in); cw, ch = W / z, H / z; cx, cy = 450, 700
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        img = img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    for i, th in STAMP_T.items():
        if th <= t < th + 0.2:
            amp = 7 if i == 18 else 4
            img = ImageChops.offset(img, random.Random(int(t * 100)).randint(-amp, amp), random.Random(int(t * 100) + 1).randint(-amp, amp))
    if t > TOTAL - 0.35: img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), min(1, (t - (TOTAL - 0.35)) / 0.35))
    return img

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for tt in [0.8, tl[5]["t0"] + 1.5, BANGLE_T[0] + 0.3 if BANGLE_T else 20, STAMP_T[11] + 0.3, tl[17]["t0"] + 0.4, T_LAUGH + 1.0]:
            render(tt).save(f"/home/claude/out/m_still_{tt:05.1f}.png")
        print("total", TOTAL, [round(x["t0"], 1) for x in tl]); sys.exit()
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "/home/claude/build/audio4.wav", "-t", f"{TOTAL:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for f in range(int(TOTAL * FPS)): p.stdin.write(render(f / FPS).tobytes())
    except BrokenPipeError: pass
    try: p.stdin.close()
    except Exception: pass
    p.wait(); print("done", TOTAL)
