import math, random, subprocess, wave, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from tts import speak, SR

W, H, FPS = 720, 1280, 30
BLACK = (20, 20, 20, 255)
HEAD = (246, 231, 203, 255)
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-BoldItalic.ttf"

# ---------------------------------------------------------------- script
VOICES = {  # espeak fallback only
    "JUDGE": ("en-gb+m6", 135, 18, 35), "RED": ("en-us+m3", 172, 55, 50), "BLUE": ("en-us+m1", 178, 64, 55),
    "YELLOW": ("en-us+f3", 172, 62, 55), "AGENT": ("en-us+m2", 175, 60, 50),
}
LINES = [
    ("AGENT",  "Your Honour, I guarantee I am innocent.", 0.35),
    ("JUDGE",  "Nobody can guarantee that. Red shirt, your complaint?", 0.45),
    ("RED",    "He guaranteed my visa. Hundred percent.", 0.4),
    ("AGENT",  "And I stand by it. Hundred percent of the fee was non refundable.", 0.9),
    ("JUDGE",  "Blue shirt?", 0.3),
    ("BLUE",   "He said the embassy officer is his uncle.", 0.4),
    ("JUDGE",  "Which embassy?", 0.3),
    ("AGENT",  "All of them. He is a very busy uncle.", 0.55),
    ("YELLOW", "He said results in two days. It has been two years.", 0.4),
    ("AGENT",  "I never said which two days.", 0.6),
    ("JUDGE",  "Mister Sharma. Any official proof?", 0.3),
    ("AGENT",  "I have this badge.", 0.3),
    ("JUDGE",  "It says guarantee. In marker.", 0.35),
    ("AGENT",  "Permanent marker.", 0.7),
    ("JUDGE",  "Sentence. Thirty years. Of reading the official website.", 1.0),
    ("AGENT",  "Your Honour, that website says nothing is guaranteed!", 0.55),
    ("JUDGE",  "Exactly.", 0.5),
]
GAVEL_AFTER = {1, 14, 16}
EMPH = {"GUARANTEE", "GUARANTEED", "UNCLE", "MARKER", "EXACTLY", "THIRTY", "YEARS", "REFUNDABLE"}

# ---------------------------------------------------------------- audio timeline
import os
VDIR = "/home/claude/voices_agent"
HAVE_EDGE = os.path.exists(VDIR + "/voices.json")
def load_mp3(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()
def fit_words(text, words, lead, dur):
    ws = [(max(0.0, w[0] - lead), w[1].strip(".,!?")) for w in words if w[1].strip(".,!?")]
    if len(ws) >= 1: return ws
    toks = text.replace("...", " ").split(); wts = [len(x) + 2 for x in toks]; tot = sum(wts); out = []; c = 0
    for tk, wt in zip(toks, wts): out.append((c / tot * dur, tk.strip(".,!?"))); c += wt
    return out
if HAVE_EDGE:
    META = json.load(open(VDIR + "/voices.json"))
    LINES = [(m["who"], m["text"], p[2]) for m, p in zip(META["lines"], LINES)]
t = 0.35
tl = []
audio_parts = []
for i, (spk, text, pause) in enumerate(LINES):
    if HAVE_EDGE:
        m = META["lines"][i]
        a = load_mp3(VDIR + "/" + m["file"])
        nz = np.nonzero(np.abs(a) > 0.01)[0]
        lead = max(0.0, nz[0] / SR - 0.03) if len(nz) else 0.0
        a = a[int(lead * SR): (nz[-1] + int(0.06 * SR)) if len(nz) else None]
        dur = len(a) / SR
        words = fit_words(text, m["words"], lead, dur)
    else:
        v, r, p, g = VOICES[spk]
        a, words = speak(text, v, r, p, g)
        nz = np.nonzero(np.abs(a) > 0.01)[0]
        if len(nz): a = a[: nz[-1] + int(0.05 * SR)]
        dur = len(a) / SR
    tl.append(dict(i=i, spk=spk, text=text, t0=t, t1=t + dur, words=[(t + w[0], w[1]) for w in words]))
    audio_parts.append((t, a))
    t += dur + pause
T_LAUGH = tl[-1]["t1"] + 0.3
LAUGH_LEN = 3.4
TOTAL = T_LAUGH + LAUGH_LEN + 0.4

N = int(TOTAL * SR)
mix = np.zeros(N, np.float32)
def put(start, a, gain=1.0):
    s = int(start * SR); e = min(N, s + len(a))
    if s < N: mix[s:e] += a[: e - s] * gain
for st, a in audio_parts: put(st, a, 0.9)

rng = np.random.default_rng(3)
def gavel():
    n = int(0.35 * SR); tt = np.arange(n) / SR
    noise = rng.standard_normal(n) * np.exp(-tt * 55)
    noise = np.convolve(noise, np.ones(12) / 12, mode="same")
    thump = np.sin(2 * np.pi * 95 * tt) * np.exp(-tt * 22)
    click = np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 90) * 0.5
    return (noise * 0.8 + thump * 0.9 + click).astype(np.float32)
GAVEL_T = {}
for i in GAVEL_AFTER:
    GAVEL_T[i] = tl[i]["t1"] + 0.12
    put(GAVEL_T[i], gavel(), 0.9 if i != 16 else 1.2)
STAMP_T = {3: tl[3]["t1"] + 0.12, 14: GAVEL_T[14], 16: GAVEL_T[16]}
put(STAMP_T[3], gavel(), 0.7)
# soft whoosh at start
n = int(0.4 * SR); tt = np.arange(n) / SR
wh = rng.standard_normal(n) * np.sin(np.pi * tt / 0.4) ** 2
wh = np.convolve(wh, np.ones(40) / 40, mode="same") * 0.25
put(0.0, wh.astype(np.float32), 1.0)
# laughter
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
        a = a[: int((LAUGH_LEN - off) * SR)]
        put(T_LAUGH + off, a, 0.55)
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
wav = (mix * 32767).astype(np.int16)
with wave.open("/home/claude/build/audio3.wav", "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes(wav.tobytes())
json.dump(dict(total=TOTAL, lines=tl, laugh=T_LAUGH, edge=HAVE_EDGE), open("/home/claude/out/timings3.json", "w"), indent=1)

# ---------------------------------------------------------------- background
from PIL import ImageChops
def vgrad(w, h, top, bot):
    a = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a).astype(np.uint8)
    arr = np.repeat(arr, w, axis=1)
    return Image.fromarray(arr, "RGB").convert("RGBA")

def make_bg():
    im = vgrad(W, 800, (232, 222, 196), (246, 238, 218))
    full = Image.new("RGBA", (W, H), (228, 214, 184, 255)); full.paste(im, (0, 0)); im = full
    d = ImageDraw.Draw(im)
    d.ellipse([-160, 180, 880, 1100], fill=(247, 241, 224, 255))           # arched soffit
    # ceiling light cone
    cone = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cone)
    cd.polygon([(300, 0), (420, 0), (640, 800), (80, 800)], fill=(255, 250, 225, 60)); cone = cone.filter(ImageFilter.GaussianBlur(25))
    im = Image.alpha_composite(im, cone); d = ImageDraw.Draw(im)
    # wall decor: scales of justice emblem, clock, two frames
    cx, cy = 125, 262
    d.ellipse([cx - 58, cy - 58, cx + 58, cy + 58], fill=(214, 186, 120, 255), outline=BLACK, width=4)
    d.line([cx, cy - 36, cx, cy + 34], fill=BLACK, width=6); d.line([cx - 34, cy - 24, cx + 34, cy - 24], fill=BLACK, width=5)
    for sx in (-1, 1):
        d.line([cx + sx * 34, cy - 24, cx + sx * 34, cy + 2], fill=BLACK, width=3)
        d.chord([cx + sx * 34 - 20, cy - 6, cx + sx * 34 + 20, cy + 22], 0, 180, fill=(240, 220, 150, 255), outline=BLACK, width=3)
    d.rectangle([cx - 22, cy + 30, cx + 22, cy + 38], fill=BLACK)
    d.ellipse([400, 90, 480, 170], fill=(250, 248, 238, 255), outline=BLACK, width=5)       # clock
    d.line([440, 130, 440, 102], fill=BLACK, width=4); d.line([440, 130, 462, 140], fill=BLACK, width=4)
    for k in range(12):
        a = k * math.pi / 6; d.line([440 + 33 * math.sin(a), 130 - 33 * math.cos(a), 440 + 37 * math.sin(a), 130 - 37 * math.cos(a)], fill=BLACK, width=2)
    for fx in (500, 585):
        d.rectangle([fx, 80, fx + 62, 152], fill=(250, 246, 232, 255), outline=(120, 84, 48, 255), width=6)
        d.line([fx + 12, 105, fx + 50, 105], fill=(150, 150, 140, 255), width=3); d.line([fx + 12, 122, fx + 50, 122], fill=(150, 150, 140, 255), width=3)
    d.rectangle([0, 640, W, 790], fill=(196, 152, 98, 255))                # wainscot
    for x in range(40, W, 120): d.rectangle([x, 668, x + 90, 764], outline=(160, 118, 70, 255), width=3)
    d.line([0, 640, W, 640], fill=(150, 108, 64, 255), width=5)
    d.rectangle([0, 790, W, H], fill=(228, 214, 184, 255))                 # floor
    d.line([0, 790, W, 790], fill=(140, 104, 62, 255), width=5)
    for i in range(14):
        y = 830 + i * 34; d.line([0, y, W, y], fill=(214, 198, 166, 255), width=2)
    for i in range(0, W, 140):
        for j in range(14):
            y = 830 + j * 34; xo = (j % 2) * 70
            d.line([i + xo, y, i + xo, y + 34], fill=(214, 198, 166, 255), width=2)
    d.rectangle([590, 330, 720, 640], fill=(141, 107, 69, 255), outline=BLACK, width=4)  # door
    d.rectangle([610, 360, 700, 470], outline=(110, 80, 50, 255), width=3); d.rectangle([610, 490, 700, 620], outline=(110, 80, 50, 255), width=3)
    d.ellipse([608, 500, 626, 518], fill=(220, 190, 110, 255), outline=BLACK, width=2)
    d.rectangle([0, 0, 46, 1010], fill=(169, 123, 73, 255), outline=BLACK, width=4)     # pillar
    d.rectangle([10, 0, 18, 1010], fill=(190, 146, 92, 255))
    d.line([0, 150, W, 150], fill=(205, 195, 170, 255), width=3)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for cx2 in DEF_X: sd.ellipse([cx2 - 50, 888, cx2 + 50, 916], fill=(60, 45, 20, 80))
    sd.ellipse([0, 990, 340, 1040], fill=(60, 45, 20, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    im = Image.alpha_composite(im, sh)
    # paper grain
    g = (np.random.default_rng(5).standard_normal((H, W)) * 5).astype(np.int16)
    arr = np.array(im).astype(np.int16); arr[..., :3] = np.clip(arr[..., :3] + g[..., None], 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")

def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.5) / (H * 0.7)) ** 2)
    a = np.clip((r - 0.55) * 140, 0, 90).astype(np.uint8)
    v = np.zeros((H, W, 4), np.uint8); v[..., 3] = a; v[..., :3] = (40, 28, 12)
    return Image.fromarray(v, "RGBA")

DEF_X = [335, 445, 555, 660]
DEF = [("RED", (214, 56, 56, 255)), ("BLUE", (66, 124, 214, 255)), ("YELLOW", (236, 196, 40, 255)), ("AGENT", (74, 78, 90, 255))]
JX, JHEAD_Y, BENCH_TOP = 150, 560, 700
JSC, DSC, FEET_Y = 0.95, 0.85, 905

def make_bench():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, BENCH_TOP, 300, 1010], fill=(176, 128, 76, 255), outline=BLACK, width=5)
    rg = random.Random(2)
    for _ in range(60):                                                     # wood grain
        x = rg.randint(6, 294); y = rg.randint(BENCH_TOP + 40, 1000); l = rg.randint(20, 70)
        d.line([x, y, x + l, y + rg.randint(-3, 3)], fill=(160, 114, 66, 255), width=2)
    d.rectangle([0, BENCH_TOP, 306, BENCH_TOP + 34], fill=(214, 170, 108, 255), outline=BLACK, width=5)
    for x in (20, 120, 220): d.rectangle([x, BENCH_TOP + 70, x + 85, 960], outline=(140, 98, 56, 255), width=4)
    d.rectangle([55, 790, 255, 840], fill=(70, 48, 28, 255), outline=BLACK, width=3)
    f = ImageFont.truetype(FONT, 22); d.text((155, 815), "VISA COURT", font=f, fill=(246, 231, 203, 255), anchor="mm")
    d.rectangle([205, BENCH_TOP - 16, 250, BENCH_TOP], fill=(120, 80, 44, 255), outline=BLACK, width=3)  # sound block
    d.rectangle([20, BENCH_TOP - 10, 110, BENCH_TOP + 2], fill=(250, 250, 244, 255), outline=BLACK, width=3)  # papers
    d.rectangle([32, BENCH_TOP - 18, 100, BENCH_TOP - 8], fill=(240, 240, 232, 255), outline=BLACK, width=3)
    d.ellipse([112, BENCH_TOP - 22, 150, BENCH_TOP - 4], fill=(240, 200, 60, 255), outline=BLACK, width=3)  # bell/stamp
    return im

# ---------------------------------------------------------------- sprites
S = 3; SW, SH = 300, 520; CXS = 130
_cache = {}
def sprite(kind, shirt, eyes, look, mouth, pose, sweat, scale):
    key = (kind, shirt, eyes, look, mouth, pose, sweat, scale)
    if key in _cache: return _cache[key]
    im = Image.new("RGBA", (SW * S, SH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda x, y: (x * S, y * S)
    def stroke(pts, w, col=BLACK):
        d.line([P(*p) for p in pts], fill=col, width=int(w * S), joint="curve")
        for p in (pts[0], pts[-1]):
            d.ellipse([P(p[0] - w / 2, p[1] - w / 2), P(p[0] + w / 2, p[1] + w / 2)], fill=col)
    def circ(c, r, fill, outline=None, w=0):
        d.ellipse([P(c[0] - r, c[1] - r), P(c[0] + r, c[1] + r)], fill=fill, outline=outline, width=int(w * S))
    judge = kind == "JUDGE"
    if not judge:
        for sx in (-1, 1):
            stroke([(130 + sx * 15, 330), (130 + sx * 19, 488)], 26)
            stroke([(130 + sx * 15, 330), (130 + sx * 19, 488)], 18, (88, 94, 102, 255))
            d.ellipse([P(130 + sx * 22 - 20, 490), P(130 + sx * 22 + 20, 508)], fill=BLACK)
        body = [(96, 212), (164, 340)]
        d.line([P(100, 300), P(160, 300)], fill=(60, 60, 66, 255), width=int(5 * S))   # belt
    else:
        body = [(80, 212), (180, 400)]
    d.rounded_rectangle([P(*body[0]), P(*body[1])], radius=18 * S, fill=shirt, outline=BLACK, width=4 * S)
    if kind == "AGENT":
        d.polygon([P(112, 214), P(148, 214), P(130, 280)], fill=(245, 245, 240, 255), outline=BLACK)   # shirt V
        d.polygon([P(124, 226), P(136, 226), P(140, 300), P(130, 312), P(120, 300)], fill=(190, 30, 40, 255), outline=BLACK)  # tie
        d.line([P(130, 280), P(100, 340)], fill=BLACK, width=int(3 * S)); d.line([P(130, 280), P(160, 340)], fill=BLACK, width=int(3 * S))
        circ((150, 250), 13, (236, 190, 50, 255), BLACK, 2.5)
        d.text(P(150, 250), "100%", font=ImageFont.truetype(FONT, 10 * S), fill=BLACK, anchor="mm")
    elif not judge:
        d.polygon([P(118, 214), P(142, 214), P(130, 232)], fill=(255, 255, 255, 120), outline=BLACK)   # collar
    if judge:
        d.polygon([P(112, 214), P(148, 214), P(130, 262)], fill=(245, 245, 240, 255), outline=BLACK)
    L0, R0 = (98, 228), (162, 228)
    arms = {
        "down": ([L0, (88, 285), (86, 328)], [R0, (172, 285), (174, 328)]),
        "gesture": ([L0, (88, 285), (86, 328)], [R0, (196, 252), (214, 212)]),
        "gesture2": ([L0, (70, 262), (60, 222)], [R0, (172, 285), (174, 328)]),
        "point_right": ([L0, (88, 285), (86, 328)], [R0, (205, 232), (252, 238)]),
        "shock": ([L0, (66, 262), (88, 198)], [R0, (194, 262), (172, 198)]),
        "cover": ([L0, (88, 285), (86, 328)], [R0, (182, 238), (140, 192)]),
        "laugh_point": ([L0, (78, 285), (110, 292)], [R0, (205, 232), (252, 238)]),
        "judge_rest": ([L0, (70, 300), (110, 340)], [R0, (190, 300), (150, 340)]),
        "judge_point": ([L0, (70, 300), (110, 340)], [R0, (215, 238), (276, 252)]),
        "gavel_up": ([L0, (70, 300), (110, 340)], [R0, (205, 215), (222, 120)]),
        "gavel_down": ([L0, (70, 300), (110, 340)], [R0, (208, 280), (226, 330)]),
    }[pose]
    for pts in arms:
        stroke(pts, 7); circ(pts[-1], 9, BLACK)
    if pose == "judge_point":
        d.line([P(276, 252), P(292, 254)], fill=BLACK, width=int(6 * S))
    if pose == "gavel_up":
        d.rectangle([P(196, 92), P(250, 112)], fill=(120, 80, 44, 255), outline=BLACK, width=3 * S)
    if pose == "gavel_down":
        d.rectangle([P(198, 318), P(252, 338)], fill=(120, 80, 44, 255), outline=BLACK, width=3 * S)
    if judge:
        for sx in (-1, 1):
            d.ellipse([P(130 + sx * 56 - 13, 118), P(130 + sx * 56 + 13, 170)], fill=(190, 190, 190, 255), outline=BLACK, width=3 * S)
    circ((130, 150), 58, HEAD, BLACK, 4.5)
    d.arc([P(78, 98), P(182, 202)], 210, 250, fill=(255, 250, 238, 255), width=int(5 * S))   # head highlight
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
        circ((ex + look * 6, ey + dy), pr, BLACK)
        circ((ex + look * 6 - 2, ey + dy - 2), 1.6, (255, 255, 255, 255))
        if eyes == "deadpan":
            d.rectangle([P(ex - 17, ey - 19), P(ex + 17, ey - 1)], fill=HEAD)
            stroke([(ex - 16, ey - 1), (ex + 16, ey - 1)], 3.5)
        if judge: circ((ex, ey), 23, None, BLACK, 3)
        # eyebrows
        if not judge:
            if eyes == "shock": d.arc([P(ex - 16, ey - 38), P(ex + 16, ey - 14)], 205, 335, fill=BLACK, width=4 * S)
            elif eyes == "nervous": stroke([(ex - 13 * sx * -1 * -1, ey - 26 + (4 if sx > 0 else -2)), (ex + 13 * sx * -1 * -1, ey - 26 + (-2 if sx > 0 else 4))], 3.5)
            elif eyes == "deadpan": stroke([(ex - 14, ey - 21), (ex + 14, ey - 21)], 3.5)
    if judge:
        stroke([(130 - 4, 146), (130 + 4, 146)], 3)
        for sx in (-1, 1): stroke([(130 + sx * 21 - 15, 118), (130 + sx * 21 + 15, 114 + (4 if sx < 0 else 0))], 6, (150, 150, 150, 255))
    mx, my = 130, 188
    if mouth == "closed": stroke([(mx - 9, my), (mx + 9, my)], 3.5)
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
def react_start(i): return tl[i]["t0"] + 0.9
REACT = {14: "AGENT"}
PHASE = {"JUDGE": 0.0, "RED": 1.3, "BLUE": 2.1, "YELLOW": 3.0, "AGENT": 4.4}
JUDGE_POINT = {1, 4, 10, 14}
def blinking(name, t): return ((t * 0.8 + PHASE[name]) % 3.3) < 0.13

def char_state(name, t, L):
    spk = L["spk"] if L else None
    laugh = t >= T_LAUGH - 0.05
    st = dict(eyes="open", look=-1, mouth="closed", pose="down", sweat=False, dy=0, bang=False)
    st["dy"] = int(2.5 * math.sin(t * 2.3 + PHASE[name]))
    if name == "JUDGE":
        st.update(eyes="deadpan", look=1, pose="judge_rest")
        if spk == "JUDGE":
            st["mouth"] = mouth_for(t, L)
            if L["i"] in JUDGE_POINT and t > L["t0"] + 0.3: st["pose"] = "judge_point"
        if blinking(name, t): st["eyes"] = "blink"
        for i, th in GAVEL_T.items():
            up_t = th - (0.9 if i == 16 else 0.4)
            if up_t <= t < th: st["pose"] = "gavel_up"
            elif th <= t < th + 0.22: st["pose"] = "gavel_down"
        return st
    if name == "AGENT":
        st.update(look=-1)
        if spk == "AGENT":
            st["mouth"] = mouth_for(t, L); st["pose"] = "gesture" if int(t * 1.9) % 2 == 0 else "gesture2"
            st["eyes"] = "deadpan" if L["i"] in (0, 3) else "open"      # smug early
        if t >= tl[11]["t0"] - 0.2:
            st["sweat"] = True
            if st["eyes"] == "open": st["eyes"] = "nervous"
        if t >= react_start(14) and not laugh:
            st.update(eyes="shock", sweat=True, bang=(t < react_start(14) + 0.9),
                      mouth="o" if spk != "AGENT" else st["mouth"], pose="shock" if spk != "AGENT" else st["pose"])
        if laugh: st.update(eyes="deadpan", look=-1, sweat=True, mouth="wobble", pose="down")
        if st["eyes"] in ("open", "deadpan") and blinking(name, t): st["eyes"] = "blink"
        return st
    # students
    if spk == name:
        st["mouth"] = mouth_for(t, L); st["pose"] = "gesture" if int(t * 1.7) % 2 == 0 else "gesture2"
    elif spk == "AGENT":
        st.update(eyes="deadpan", look=1)                                   # side-eye at the agent
    if laugh:
        idx = [n for n, _ in DEF].index(name)
        st.update(eyes="laugh", mouth="grin", pose="laugh_point" if idx != 1 else "cover",
                  dy=int(9 * abs(math.sin((t - T_LAUGH) * 15 + idx))), look=0, sweat=False)
    elif t >= tl[15]["t0"] and spk != name and spk != "AGENT":
        st.update(eyes="deadpan", look=1)
    if st["eyes"] in ("open", "deadpan") and blinking(name, t): st["eyes"] = "blink"
    return st

# ---------------------------------------------------------------- caption + overlays
font_cache = {}
def font(sz):
    if sz not in font_cache: font_cache[sz] = ImageFont.truetype(FONT, sz)
    return font_cache[sz]
def caption_at(t):
    if t >= T_LAUGH + 0.1 and t < T_LAUGH + LAUGH_LEN - 0.2:
        k = int((t - T_LAUGH) / 0.55); return "HA HA HA" if k % 2 == 0 else "HAHAHA", T_LAUGH + k * 0.55
    for L in tl:
        if L["t0"] - 0.02 <= t <= L["t1"] + 0.15:
            cur = None; st = L["t0"]
            for k, (ws, w) in enumerate(L["words"]):
                if ws <= t + 0.01: cur, st = w, ws
            return (cur, st) if cur else None
    return None
def pop_scale(age):
    if age < 0.07: return 0.8 + 0.4 * age / 0.07
    if age < 0.14: return 1.2 - 0.2 * (age - 0.07) / 0.07
    return 1.0
def draw_arrow(d, x, y):
    red = (226, 30, 30, 255)
    d.line([x - 95, y - 130, x - 28, y - 28], fill=BLACK, width=18)
    d.line([x - 95, y - 130, x - 28, y - 28], fill=red, width=11)
    d.polygon([(x - 8, y), (x - 54, y - 20), (x - 20, y - 58)], fill=red, outline=BLACK)

def make_stamp(text, sub=None):
    f0 = 92
    while font(f0).getlength(text) > 440 and f0 > 30: f0 -= 4
    im = Image.new("RGBA", (520, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    red = (200, 30, 40, 255)
    d.rounded_rectangle([10, 10, 510, 210], radius=26, outline=red, width=10)
    d.rounded_rectangle([26, 26, 494, 194], radius=18, outline=red, width=3)
    d.text((260, 105 if not sub else 92), text, font=font(f0), fill=red, anchor="mm")
    if sub: d.text((260, 160), sub, font=font(34), fill=red, anchor="mm")
    arr = np.array(im); noise = (np.random.default_rng(1).random(arr.shape[:2]) > 0.12)
    arr[..., 3] = (arr[..., 3] * noise).astype(np.uint8)
    return Image.fromarray(arr, "RGBA").rotate(8, expand=True, resample=Image.BICUBIC)
STAMPS = {3: make_stamp("NON-REFUNDABLE"), 14: make_stamp("30 YEARS"), 16: make_stamp("NOT GUARANTEED")}

def make_emoji(sz=150):
    S2 = 4; im = Image.new("RGBA", (sz * S2, sz * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = sz * S2 / 2
    d.ellipse([8, 8, sz * S2 - 8, sz * S2 - 8], fill=(255, 205, 50, 255), outline=(190, 130, 20, 255), width=10)
    for sx in (-1, 1):
        ex = c + sx * sz * S2 * 0.2
        d.line([ex - 55, c - 50, ex + 55 * (1 if sx > 0 else 1), c - 90 if sx > 0 else c - 10], fill=(110, 60, 10, 255), width=1)
        d.arc([ex - 60, c - 90, ex + 60, c + 10], 200, 340, fill=(110, 60, 10, 255), width=22)
        d.ellipse([ex - 22 + sx * 70, c + 10, ex + 22 + sx * 70, c + 70], fill=(110, 190, 255, 255))   # tears
    d.chord([c - 170, c - 20, c + 170, c + 190], 0, 180, fill=(100, 40, 20, 255))
    d.chord([c - 110, c + 50, c + 110, c + 175], 0, 180, fill=(220, 90, 90, 255))
    d.rectangle([c - 150, c - 22, c + 150, c + 25], fill=(255, 255, 255, 255))
    return im.rotate(18, resample=Image.BICUBIC).resize((sz, sz), Image.LANCZOS)
EMOJI = make_emoji()

bg = make_bg(); bench = make_bench(); VIG = make_vignette()
def render(t):
    L = line_at(t)
    fr = bg.copy()
    js = char_state("JUDGE", t, L)
    sp = sprite("JUDGE", (36, 36, 44, 255), js["eyes"], js["look"], js["mouth"], js["pose"], False, JSC)
    fr.alpha_composite(sp, (int(JX - CXS * JSC), int(JHEAD_Y - 150 * JSC) + js["dy"]))
    fr.alpha_composite(bench)
    for (name, col), cx in zip(DEF, DEF_X):
        s = char_state(name, t, L)
        sp = sprite(name, col, s["eyes"], s["look"], s["mouth"], s["pose"], s["sweat"], DSC)
        fr.alpha_composite(sp, (int(cx - CXS * DSC), int(FEET_Y - 506 * DSC - s["dy"])))
        if s["bang"]:
            d0 = ImageDraw.Draw(fr); bx, by = cx, int(FEET_Y - 408 * DSC - 34 - 8 * abs(math.sin((t - react_start(14)) * 14)))
            d0.rounded_rectangle([bx - 6, by - 26, bx + 6, by + 6], radius=5, fill=(226, 30, 30, 255), outline=BLACK, width=2)
            d0.ellipse([bx - 6, by + 12, bx + 6, by + 24], fill=(226, 30, 30, 255), outline=BLACK, width=2)
    # stamps
    for i, th in STAMP_T.items():
        age = t - th
        if 0 <= age < 1.3:
            base = STAMPS[i]; k = 1.9 - 0.9 * min(1, age / 0.12)
            sc = (1.3 if i == 16 else 1.0) * 0.62 * k
            st_im = base.resize((int(base.width * sc), int(base.height * sc)), Image.LANCZOS)
            if age > 0.95:
                a = st_im.split()[3].point(lambda v: int(v * (1 - (age - 0.95) / 0.35))); st_im.putalpha(a)
            fr.alpha_composite(st_im, (int(W / 2 + 20 - st_im.width / 2), int(250 - st_im.height / 2)))
    d = ImageDraw.Draw(fr)
    if t < 2.0: draw_arrow(d, DEF_X[3] + 20, FEET_Y - 408 * DSC - 20)
    cap = caption_at(t)
    if cap:
        w, st0 = cap; w = w.upper().strip(".,!?")
        sz = 66 if w in EMPH else 56
        layer = Image.new("RGBA", (640, 180), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
        ld.text((320, 90), w, font=font(sz), fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255), anchor="mm")
        k = pop_scale(t - st0)
        if k != 1.0: layer = layer.resize((int(640 * k), int(180 * k)), Image.LANCZOS)
        fr.alpha_composite(layer, (int(W / 2 - layer.width / 2), int(400 - layer.height / 2)))
    if t >= T_LAUGH + 0.05:
        k = 1 + 0.08 * math.sin((t - T_LAUGH) * 14)
        em = EMOJI.resize((int(150 * k), int(150 * k)), Image.LANCZOS)
        fr.alpha_composite(em, (50 - (em.width - 150) // 2, 80 - (em.height - 150) // 2))
    fr.alpha_composite(VIG)
    img = fr.convert("RGB")
    t_in = tl[14]["t0"]
    if t_in <= t < T_LAUGH - 0.05:
        k = (t - t_in) / (T_LAUGH - t_in); z = 1 + 0.06 * k
        cw, ch = W / z, H / z; cx, cy = 430, 700
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        img = img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    for i, th in GAVEL_T.items():
        if th <= t < th + 0.2:
            amp = 9 if i == 16 else 4
            ox, oy = random.Random(int(t * 100)).randint(-amp, amp), random.Random(int(t * 100) + 1).randint(-amp, amp)
            img = ImageChops.offset(img, ox, oy)
    if t > TOTAL - 0.35:
        img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), min(1, (t - (TOTAL - 0.35)) / 0.35))
    return img

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for tt in [0.6, tl[3]["t1"] + 0.4, tl[7]["t0"] + 1.0, tl[12]["t0"] + 1.0, tl[14]["t1"] + 0.5, T_LAUGH + 1.0]:
            render(tt).save(f"/home/claude/out/still_{tt:05.1f}.png")
        print("total", TOTAL, [round(x["t0"], 1) for x in tl]); sys.exit()
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "/home/claude/build/audio2.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k", "-shortest", "/home/claude/out/Agents_Trial_Script9.mp4"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=open("/tmp/ff.log", "w"))
    for f in range(int(TOTAL * FPS)):
        p.stdin.write(render(f / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", TOTAL)
