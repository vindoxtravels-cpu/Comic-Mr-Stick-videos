import math, random, subprocess, wave, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from tts import speak, SR

W, H, FPS = 720, 1280, 30
BLACK = (20, 20, 20, 255)
HEAD = (246, 231, 203, 255)
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-BoldItalic.ttf"

# ---------------------------------------------------------------- script
VOICES = {  # voice, rate, pitch, range
    "JUDGE":  ("en-gb+m6", 135, 18, 35),
    "RED":    ("en-us+m3", 172, 55, 50),
    "BLUE":   ("en-us+m1", 178, 64, 55),
    "YELLOW": ("en-us+f3", 172, 62, 55),
    "GREY":   ("en-us+m2", 150, 78, 45),
}
LINES = [  # speaker, text, pause_after
    ("RED",    "Judge, I only changed one thing.", 0.45),
    ("JUDGE",  "Red shirt. What did you do?", 0.35),
    ("RED",    "I showed money that was not mine to show.", 0.45),
    ("JUDGE",  "Thirty years of reading source of funds rules.", 0.9),
    ("BLUE",   "I applied to six courses with no connection.", 0.45),
    ("JUDGE",  "Thirty years of explaining your plan to a mirror.", 0.9),
    ("YELLOW", "I said I would work full time during studies.", 0.45),
    ("JUDGE",  "Thirty years of reading the work hours clause.", 0.9),
    ("GREY",   "I. did not read the checklist.", 1.0),
    ("JUDGE",  "Thirty. Years. Of reading the checklist.", 0.9),
    ("GREY",   "That is the same sentence as everyone is.", 0.5),
    ("JUDGE",  "Yes. Because it is the same answer.", 0.5),
]
GAVEL_AFTER = {3, 5, 7, 9}
EMPH = {"THIRTY", "YEARS", "CHECKLIST"}

# ---------------------------------------------------------------- audio timeline
t = 0.35
tl = []
audio_parts = []
for i, (spk, text, pause) in enumerate(LINES):
    v, r, p, g = VOICES[spk]
    a, words = speak(text, v, r, p, g)
    # trim trailing silence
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
    put(GAVEL_T[i], gavel(), 0.9 if i != 9 else 1.2)
# soft whoosh at start
n = int(0.4 * SR); tt = np.arange(n) / SR
wh = rng.standard_normal(n) * np.sin(np.pi * tt / 0.4) ** 2
wh = np.convolve(wh, np.ones(40) / 40, mode="same") * 0.25
put(0.0, wh.astype(np.float32), 1.0)
# laughter (cartoon): three pitched 'ha' trains
for k, (voice, pitch, off) in enumerate([("en-us+m3", 85, 0.0), ("en-us+m1", 70, 0.18), ("en-us+f3", 95, 0.33)]):
    a, _ = speak("ha ha ha ha ha ha ha ha", voice, 210, pitch, 70)
    a = a[: int((LAUGH_LEN - off) * SR)]
    fade = np.linspace(1, 0.0, int(0.5 * SR)); a[-len(fade):] *= fade if len(a) > len(fade) else 1
    put(T_LAUGH + off, a, 0.55)
mix = mix / max(1.0, np.abs(mix).max() / 0.95)
wav = (mix * 32767).astype(np.int16)
with wave.open("/home/claude/build/audio.wav", "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes(wav.tobytes())
json.dump(dict(total=TOTAL, lines=tl, laugh=T_LAUGH), open("/home/claude/out/timings.json", "w"), indent=1)

# ---------------------------------------------------------------- background
def make_bg():
    im = Image.new("RGBA", (W, H), (239, 230, 208, 255)); d = ImageDraw.Draw(im)
    d.ellipse([-160, 180, 880, 1100], fill=(244, 237, 218, 255))           # arched soffit
    d.rectangle([0, 640, W, 790], fill=(196, 152, 98, 255))                # wainscot
    for x in range(40, W, 120): d.rectangle([x, 668, x + 90, 764], outline=(160, 118, 70, 255), width=3)
    d.line([0, 640, W, 640], fill=(150, 108, 64, 255), width=5)
    d.rectangle([0, 790, W, H], fill=(228, 214, 184, 255))                 # floor
    d.line([0, 790, W, 790], fill=(140, 104, 62, 255), width=5)
    for i in range(14):
        y = 830 + i * 34; d.line([0, y, W, y], fill=(216, 200, 168, 255), width=2)
    d.rectangle([590, 330, 720, 640], fill=(141, 107, 69, 255), outline=BLACK, width=4)  # door
    d.rectangle([610, 360, 700, 470], outline=(110, 80, 50, 255), width=3)
    d.ellipse([608, 500, 626, 518], fill=(220, 190, 110, 255), outline=BLACK, width=2)
    d.rectangle([0, 0, 46, 1010], fill=(169, 123, 73, 255), outline=BLACK, width=4)     # pillar
    d.rectangle([10, 0, 18, 1010], fill=(190, 146, 92, 255))
    # window light / hanging line
    d.line([0, 150, W, 150], fill=(205, 195, 170, 255), width=3)
    # floor shadows under defendants
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for cx in DEF_X: sd.ellipse([cx - 50, 888, cx + 50, 916], fill=(60, 45, 20, 70))
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    return Image.alpha_composite(im, sh)

DEF_X = [335, 445, 555, 660]
DEF = [("RED", (214, 56, 56, 255)), ("BLUE", (66, 124, 214, 255)), ("YELLOW", (236, 196, 40, 255)), ("GREY", (150, 150, 150, 255))]
JX, JHEAD_Y, BENCH_TOP = 150, 560, 700
JSC, DSC, FEET_Y = 0.95, 0.85, 905

def make_bench():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, BENCH_TOP, 300, 1010], fill=(176, 128, 76, 255), outline=BLACK, width=5)
    d.rectangle([0, BENCH_TOP, 306, BENCH_TOP + 34], fill=(214, 170, 108, 255), outline=BLACK, width=5)
    for x in (20, 120, 220): d.rectangle([x, BENCH_TOP + 70, x + 85, 960], outline=(140, 98, 56, 255), width=4)
    d.rectangle([55, 790, 255, 840], fill=(70, 48, 28, 255), outline=BLACK, width=3)
    f = ImageFont.truetype(FONT, 22); d.text((155, 815), "VISA COURT", font=f, fill=(246, 231, 203, 255), anchor="mm")
    d.rectangle([205, BENCH_TOP - 16, 250, BENCH_TOP], fill=(120, 80, 44, 255), outline=BLACK, width=3)  # sound block
    d.rectangle([20, BENCH_TOP - 10, 110, BENCH_TOP + 2], fill=(250, 250, 244, 255), outline=BLACK, width=3)  # papers
    return im

# ---------------------------------------------------------------- sprites
S = 3; SW, SH = 260, 520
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
    else:
        body = [(80, 212), (180, 400)]
    d.rounded_rectangle([P(*body[0]), P(*body[1])], radius=18 * S, fill=shirt, outline=BLACK, width=4 * S)
    if judge:
        d.polygon([P(112, 214), P(148, 214), P(130, 262)], fill=(245, 245, 240, 255), outline=BLACK)
    # arms
    L0, R0 = (98, 228), (162, 228)
    arms = {
        "down": ([L0, (88, 285), (86, 328)], [R0, (172, 285), (174, 328)]),
        "point_right": ([L0, (88, 285), (86, 328)], [R0, (205, 232), (252, 238)]),
        "shock": ([L0, (66, 262), (88, 198)], [R0, (194, 262), (172, 198)]),
        "cover": ([L0, (88, 285), (86, 328)], [R0, (182, 238), (140, 192)]),
        "laugh_point": ([L0, (78, 285), (110, 292)], [R0, (205, 232), (252, 238)]),
        "judge_rest": ([L0, (70, 300), (110, 340)], [R0, (190, 300), (150, 340)]),
        "gavel_up": ([L0, (70, 300), (110, 340)], [R0, (205, 215), (222, 120)]),
        "gavel_down": ([L0, (70, 300), (110, 340)], [R0, (208, 280), (226, 330)]),
    }[pose]
    for pts in arms:
        stroke(pts, 7); circ(pts[-1], 9, BLACK)
    if pose == "gavel_up":
        d.rectangle([P(196, 92), P(250, 112)], fill=(120, 80, 44, 255), outline=BLACK, width=3 * S)
    if pose == "gavel_down":
        d.rectangle([P(198, 318), P(252, 338)], fill=(120, 80, 44, 255), outline=BLACK, width=3 * S)
    if judge:  # hair behind head
        for sx in (-1, 1):
            d.ellipse([P(130 + sx * 56 - 13, 118), P(130 + sx * 56 + 13, 170)], fill=(190, 190, 190, 255), outline=BLACK, width=3 * S)
    circ((130, 150), 58, HEAD, BLACK, 4.5)
    # eyes
    for sx in (-1, 1):
        ex, ey = 130 + sx * 21, 148
        if eyes == "laugh":
            d.arc([P(ex - 15, ey - 8), P(ex + 15, ey + 16)], 200, 340, fill=BLACK, width=4 * S)
            continue
        r = 19 if eyes == "shock" else 16
        circ((ex, ey), r, (255, 255, 255, 255), BLACK, 3.5)
        pr = 3.5 if eyes == "shock" else 6
        dy = 5 if eyes == "nervous" else 2
        circ((ex + look * 6, ey + dy), pr, BLACK)
        if eyes == "deadpan":
            d.rectangle([P(ex - 17, ey - 19), P(ex + 17, ey - 1)], fill=HEAD)
            stroke([(ex - 16, ey - 1), (ex + 16, ey - 1)], 3.5)
        if judge:
            circ((ex, ey), 23, None, BLACK, 3)
    if judge:
        stroke([(130 - 4, 146), (130 + 4, 146)], 3)
        for sx in (-1, 1): stroke([(130 + sx * 21 - 15, 118), (130 + sx * 21 + 15, 114 + (4 if sx < 0 else 0))], 6, (150, 150, 150, 255))
    # mouth
    mx, my = 130, 188
    if mouth == "closed": stroke([(mx - 9, my), (mx + 9, my)], 3.5)
    elif mouth == "small": d.ellipse([P(mx - 7, my - 6), P(mx + 7, my + 6)], fill=BLACK)
    elif mouth == "wide": d.ellipse([P(mx - 13, my - 8), P(mx + 13, my + 12)], fill=BLACK)
    elif mouth == "o": circ((mx, my), 8, BLACK)
    elif mouth == "grin":
        d.chord([P(mx - 20, my - 14), P(mx + 20, my + 20)], 0, 180, fill=BLACK)
        d.chord([P(mx - 12, my - 4), P(mx + 12, my + 12)], 0, 180, fill=(190, 70, 70, 255))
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
def react_start(i):  # when a defendant reacts to the judge line i
    return tl[i]["t0"] + 0.9
REACT = {3: "RED", 5: "BLUE", 7: "YELLOW", 9: "GREY"}

def char_state(name, t, L):
    spk = L["spk"] if L else None
    laugh = t >= T_LAUGH - 0.05
    st = dict(eyes="open", look=-1, mouth="closed", pose="down", sweat=False, dy=0)
    if name == "JUDGE":
        st.update(eyes="deadpan", look=1, pose="judge_rest")
        if spk == "JUDGE": st["mouth"] = mouth_for(t, L)
        if laugh: st.update(eyes="deadpan", look=1)
        # gavel
        for i, th in GAVEL_T.items():
            up_t = th - (0.9 if i == 9 else 0.4)
            if up_t <= t < th: st["pose"] = "gavel_up"
            elif th <= t < th + 0.22: st["pose"] = "gavel_down"
        return st
    if spk == name: st["mouth"] = mouth_for(t, L)
    # who is the judge addressing
    for i, nm in REACT.items():
        if nm == name and t >= react_start(i) and t < (tl[i + 1]["t0"] + 0.3 if i + 1 < len(tl) else 1e9):
            st.update(eyes="shock", mouth="o" if spk != name else st["mouth"], sweat=True, pose="shock" if i == 9 else "down")
    if name == "GREY" and tl[8]["t0"] - 0.3 <= t:
        st["sweat"] = True
        if st["eyes"] == "open": st["eyes"] = "nervous"
    if name == "RED" and t < tl[1]["t0"]: st["sweat"] = True
    if name != "GREY" and t >= tl[10]["t1"] - 0.2 and not laugh:   # smirk building before the laugh
        st.update(eyes="deadpan", look=1, mouth="closed" if spk != name else st["mouth"])
    if laugh and name != "GREY":
        idx = [n for n, _ in DEF].index(name)
        st.update(eyes="laugh", mouth="grin", pose="laugh_point" if idx == 2 else "cover" if idx == 1 else "laugh_point",
                  dy=int(7 * abs(math.sin((t - T_LAUGH) * 17 + idx))))
        st["look"] = 0
    if laugh and name == "GREY":
        st.update(eyes="deadpan", look=-1, sweat=True, mouth="closed", pose="down")
    return st

# ---------------------------------------------------------------- caption + effects
font_cache = {}
def font(sz):
    if sz not in font_cache: font_cache[sz] = ImageFont.truetype(FONT, sz)
    return font_cache[sz]
def caption_at(t):
    for L in tl:
        if L["t0"] - 0.02 <= t <= L["t1"] + 0.15:
            cur = None
            for k, (ws, w) in enumerate(L["words"]):
                if ws <= t + 0.01: cur = w
            return cur
    return None
def draw_arrow(d, x, y):
    red = (226, 30, 30, 255)
    d.line([x + 95, y - 130, x + 28, y - 28], fill=BLACK, width=18)
    d.line([x + 95, y - 130, x + 28, y - 28], fill=red, width=11)
    d.polygon([(x + 8, y), (x + 54, y - 20), (x + 20, y - 58)], fill=red, outline=BLACK)

bg = make_bg(); bench = make_bench()
def render(t):
    L = line_at(t)
    fr = bg.copy()
    # judge (behind bench)
    js = char_state("JUDGE", t, L)
    sp = sprite("JUDGE", (36, 36, 44, 255), js["eyes"], js["look"], js["mouth"], js["pose"], False, JSC)
    fr.alpha_composite(sp, (int(JX - sp.width / 2), int(JHEAD_Y - 150 * JSC)))
    fr.alpha_composite(bench)
    for (name, col), cx in zip(DEF, DEF_X):
        s = char_state(name, t, L)
        sp = sprite(name, col, s["eyes"], s["look"], s["mouth"], s["pose"], s["sweat"], DSC)
        fr.alpha_composite(sp, (int(cx - sp.width / 2), int(FEET_Y - 506 * DSC - s["dy"])))
    d = ImageDraw.Draw(fr)
    if t < 2.0:
        draw_arrow(d, DEF_X[0] - 20, FEET_Y - 408 * DSC - 20)
    w = caption_at(t)
    if w:
        w = w.upper().strip(".,!?")
        sz = 66 if w in EMPH else 56
        d.text((W / 2, 400), w, font=font(sz), fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255), anchor="mm")
    img = fr.convert("RGB")
    # tension push-in on last two lines
    t_in = tl[10]["t0"]
    if t_in <= t < T_LAUGH - 0.05:
        k = (t - t_in) / (T_LAUGH - t_in); z = 1 + 0.06 * k
        cw, ch = W / z, H / z; cx, cy = 430, 700
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch / 2, 0), H - ch)
        img = img.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    # shake on gavel hits
    for i, th in GAVEL_T.items():
        if th <= t < th + 0.2:
            amp = 9 if i == 9 else 4
            ox, oy = random.Random(int(t * 100)).randint(-amp, amp), random.Random(int(t * 100) + 1).randint(-amp, amp)
            from PIL import ImageChops
            img = ImageChops.offset(img, ox, oy)
    return img

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for tt in [0.6, tl[1]["t0"] + 0.5, tl[3]["t1"] + 0.3, tl[8]["t0"] + 1.0, tl[9]["t1"] + 0.05, T_LAUGH + 1.0]:
            render(tt).save(f"/home/claude/out/still_{tt:05.1f}.png")
        print("total", TOTAL, [round(x["t0"], 1) for x in tl]); sys.exit()
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", "/home/claude/build/audio.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k", "-shortest", "/home/claude/out/Visa_Court_Script3.mp4"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(int(TOTAL * FPS)):
        p.stdin.write(render(f / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", TOTAL)
