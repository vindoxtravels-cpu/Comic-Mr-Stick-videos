"""ElevenLabs per-character voice-overs. Usage: python3 make_voices_eleven.py spec_xxx.json
Key is read from ../API's/ELEVEN_LAB_API/ELEVEN.env (never printed)."""
import base64, json, os, sys, urllib.request, urllib.error, time
HERE = os.path.dirname(os.path.abspath(__file__))
env = open(os.path.join(HERE, "..", "API's", "ELEVEN_LAB_API", "ELEVEN.env")).read()
KEY = [l.split("=", 1)[1].strip().strip('"\'') for l in env.splitlines() if l.startswith("ELEVEN_LAB_API_KEY")][0]
spec = json.load(open(sys.argv[1]))
out = os.path.join(HERE, spec["slug"]); os.makedirs(out, exist_ok=True)
def tts(vid, text, vs, model):
    body = json.dumps({"text": text, "model_id": model, "voice_settings": vs}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128", body,
                                 {"xi-api-key": KEY, "Content-Type": "application/json"})
    for a in range(3):
        try: return json.load(urllib.request.urlopen(req, timeout=90))
        except urllib.error.HTTPError as e:
            print("HTTP", e.code, e.read()[:200]); 
            if e.code in (400, 401, 402, 422): raise
            time.sleep(2)
def words_from(al):
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    ws, cur, t0 = [], "", None
    for c, s in zip(ch, st):
        if c.isspace():
            if cur: ws.append([t0, cur]); cur, t0 = "", None
        else:
            if t0 is None: t0 = s
            cur += c
    if cur: ws.append([t0, cur])
    return ws
def one(name, who, text, model):
    v = spec["voices"][who]
    r = tts(v["id"], text, v["settings"], model)
    open(os.path.join(out, name + ".mp3"), "wb").write(base64.b64decode(r["audio_base64"]))
    print("ok", name, who, len(text), "chars"); return dict(file=name + ".mp3", who=who, text=text, words=words_from(r["alignment"]))
meta = {"lines": [], "laughs": []}
for i, (who, text) in enumerate([(l["who"], l["text"]) for l in spec["lines"]]):
    meta["lines"].append(one(f"line_{i:02d}", who, text, spec.get("model", "eleven_multilingual_v2")))
for i, (who, text) in enumerate(spec["laughs"]):
    meta["laughs"].append(one(f"laugh_{i}", who, text, spec.get("laugh_model", spec.get("model", "eleven_multilingual_v2"))))
json.dump(meta, open(os.path.join(out, "voices.json"), "w"), indent=1)
print("DONE", spec["slug"])
