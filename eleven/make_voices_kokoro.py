"""Open-source voice-over generation with Kokoro-82M (Apache-2.0, runs locally, no API key).
Usage: python3 make_voices_kokoro.py spec_<slug>.json
Writes <slug>/line_XX.wav and <slug>/voices.json in the same layout build7.py expects.
Word timings are estimated from character length inside each line's speech span."""
import json, os, sys, re
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.expanduser("~/tts_models/kokoro-v1.0.onnx")
VOICES = os.path.expanduser("~/tts_models/voices-v1.0.bin")
# speaker -> (kokoro voice, speed)
VOICE = {"OFFICER": ("bm_george", 0.92), "AGENT": ("bm_lewis", 1.0), "ARJUN": ("am_adam", 1.0),
         "APPA": ("am_michael", 1.0), "AMMA": ("af_bella", 0.95), "MEERA": ("af_heart", 1.0)}
spec = json.load(open(sys.argv[1]))
out = os.path.join(HERE, spec["slug"]); os.makedirs(out, exist_ok=True)
kk = Kokoro(MODEL, VOICES)
def speak(text, who):
    voice, speed = VOICE[who]
    a, sr = kk.create(text, voice=voice, speed=speed, lang="en-us")
    a = np.asarray(a, np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]
    a = a[max(0, nz[0] - int(0.03 * sr)): nz[-1] + int(0.06 * sr)]
    return a, sr
def words_timed(text, dur):
    ws = text.split(); w = np.array([len(re.sub(r"\W", "", x)) + 1.5 for x in ws], float)
    t = np.concatenate([[0], np.cumsum(w)[:-1]]) / w.sum() * dur
    return [[round(float(s), 3), x] for s, x in zip(t, ws)]
meta = {"lines": [], "laughs": []}
for i, l in enumerate(spec["lines"]):
    a, sr = speak(l["text"], l["who"])
    name = f"line_{i:02d}.wav"; sf.write(os.path.join(out, name), a, sr)
    meta["lines"].append(dict(file=name, who=l["who"], text=l["text"], words=words_timed(l["text"], len(a) / sr)))
    print("ok", name, l["who"], len(l["text"]), "chars")
json.dump(meta, open(os.path.join(out, "voices.json"), "w"), indent=1, ensure_ascii=False)
print("DONE", spec["slug"])
