"""Generates Edge TTS voice-overs (one MP3 per line, with word timings) for Script 3 - Visa Court.
Run on your Mac:   python3 make_voices.py
It installs edge-tts by itself if needed. Output goes into this same folder."""
import asyncio, json, os, subprocess, sys
try:
    import edge_tts
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", "-q", "-U", "edge-tts"])
    import edge_tts

HERE = os.path.dirname(os.path.abspath(__file__))
# character -> (edge voice, rate, pitch)
VOICES = {
    "JUDGE":  ("en-GB-RyanNeural",       "-8%",  "-10Hz"),
    "RED":    ("en-IN-PrabhatNeural",    "+4%",  "+0Hz"),
    "BLUE":   ("en-US-AndrewNeural",     "+6%",  "+2Hz"),
    "YELLOW": ("en-IN-NeerjaNeural",     "+4%",  "+0Hz"),
    "GREY":   ("en-US-ChristopherNeural","-4%",  "+12Hz"),
}
LINES = [
    ("RED",    "Judge, I only changed one thing."),
    ("JUDGE",  "Red shirt. What did you do?"),
    ("RED",    "I showed money that was not mine to show."),
    ("JUDGE",  "Thirty years of reading source of funds rules."),
    ("BLUE",   "I applied to six courses with no connection."),
    ("JUDGE",  "Thirty years of explaining your plan to a mirror."),
    ("YELLOW", "I said I would work full time during studies."),
    ("JUDGE",  "Thirty years of reading the work hours clause."),
    ("GREY",   "I... did not read the checklist."),
    ("JUDGE",  "Thirty. Years. Of reading the checklist."),
    ("GREY",   "That is the same sentence as everyone is."),
    ("JUDGE",  "Yes. Because it is the same answer."),
]
LAUGHS = [("RED", "Ha ha ha ha ha ha ha!"), ("BLUE", "Hahaha! Ha ha ha ha!"), ("YELLOW", "Ha ha ha ha ha ha!")]

async def synth(key, who, text, out):
    voice, rate, pitch = VOICES[who]
    for attempt in range(3):
        try:
            try:
                c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
            except TypeError:
                c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
            words, audio = [], bytearray()
            async for ch in c.stream():
                if ch["type"] == "audio": audio += ch["data"]
                elif ch["type"] == "WordBoundary":
                    words.append([ch["offset"] / 1e7, ch["text"]])
            open(out, "wb").write(audio)
            print("ok ", key, who, voice, f"{len(words)} words")
            return dict(file=os.path.basename(out), who=who, text=text, words=words)
        except Exception as e:
            print("retry", key, type(e).__name__, str(e)[:120]); await asyncio.sleep(1.5)
    raise SystemExit("FAILED on " + key + " - check your internet connection and try again")

async def main():
    meta = {"lines": [], "laughs": []}
    for i, (who, text) in enumerate(LINES):
        meta["lines"].append(await synth(f"line_{i:02d}", who, text, os.path.join(HERE, f"line_{i:02d}.mp3")))
    for i, (who, text) in enumerate(LAUGHS):
        meta["laughs"].append(await synth(f"laugh_{i}", who, text, os.path.join(HERE, f"laugh_{i}.mp3")))
    json.dump(meta, open(os.path.join(HERE, "voices.json"), "w"), indent=1)
    print("\nDONE - tell Claude the voices are ready.")
asyncio.run(main())
