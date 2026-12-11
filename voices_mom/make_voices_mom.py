"""Edge TTS voice-overs for Script 10 - Amma at the Visa Interview. Run:  python3 make_voices_mom.py"""
import asyncio, json, os, subprocess, sys
try:
    import edge_tts
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", "-q", "-U", "edge-tts"])
    import edge_tts
HERE = os.path.dirname(os.path.abspath(__file__))
VOICES = {   # voice, rate, pitch, volume
    "OFFICER": ("en-GB-RyanNeural",    "-6%",  "-6Hz", "+0%"),
    "AMMA":    ("en-IN-NeerjaNeural",  "+14%", "+4Hz", "+0%"),
    "ARJUN":   ("en-IN-PrabhatNeural", "-2%",  "+0Hz", "+0%"),
}
LINES = [
    ("OFFICER", "Good morning. Name?", "OFFICER"),
    ("AMMA",    "Arjun Kumar.", "AMMA"),
    ("OFFICER", "Madam, I asked the student.", "OFFICER"),
    ("AMMA",    "He is shy. I am his spokesperson.", "AMMA"),
    ("OFFICER", "Which course?", "OFFICER"),
    ("AMMA",    "Computer Science. Master's. Best course. Sharma ji's son also did it.", "AMMA"),
    ("OFFICER", "Arjun, why this course?", "OFFICER"),
    ("ARJUN",   "Because...", "ARJUN"),
    ("AMMA",    "Because he loves computers! Since age five! He fixed our mixer!", "AMMA"),
    ("OFFICER", "Who is sponsoring?", "OFFICER"),
    ("AMMA",    "I am. His father also. His grandmother also. And my bangle.", "AMMA"),
    ("OFFICER", "Madam, a bangle is not a financial document.", "OFFICER"),
    ("AMMA",    "Sir, it is a very good bangle.", "AMMA"),
    ("OFFICER", "Please wait outside.", "OFFICER"),
    ("AMMA",    "Okay. I will listen from outside also.", "AMMA"),
    ("OFFICER", "Arjun. Do you want to say something yourself?", "OFFICER"),
    ("ARJUN",   "Sir... which course did she say?", "ARJUN"),
    ("AMMA",    "COMPUTER SCIENCE!", "AMMA_LOUD"),
    ("OFFICER", "Next.", "OFFICER"),
]
VOICES["AMMA_LOUD"] = ("en-IN-NeerjaNeural", "+8%", "+6Hz", "+60%")
LAUGHS = [("ARJUN", "Ha ha ha ha ha ha ha!"), ("OFFICER", "Hahaha! Ha ha ha!"), ("AMMA", "Ha ha ha ha ha ha!")]
async def synth(key, who, text, out, vkey=None):
    voice, rate, pitch, vol = VOICES[vkey or who]
    for attempt in range(3):
        try:
            try: c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=vol, boundary="WordBoundary")
            except TypeError: c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=vol)
            words, audio = [], bytearray()
            async for ch in c.stream():
                if ch["type"] == "audio": audio += ch["data"]
                elif ch["type"] == "WordBoundary": words.append([ch["offset"] / 1e7, ch["text"]])
            open(out, "wb").write(audio); print("ok ", key, who, f"{len(words)} words")
            return dict(file=os.path.basename(out), who=who, text=text, words=words)
        except Exception as e:
            print("retry", key, type(e).__name__, str(e)[:120]); await asyncio.sleep(1.5)
    raise SystemExit("FAILED on " + key)
async def main():
    meta = {"lines": [], "laughs": []}
    for i, (who, text, vk) in enumerate(LINES):
        meta["lines"].append(await synth(f"line_{i:02d}", who, text, os.path.join(HERE, f"line_{i:02d}.mp3"), vk))
    for i, (who, text) in enumerate(LAUGHS):
        meta["laughs"].append(await synth(f"laugh_{i}", who, text, os.path.join(HERE, f"laugh_{i}.mp3")))
    json.dump(meta, open(os.path.join(HERE, "voices.json"), "w"), indent=1)
    print("\nDONE - tell Claude the voices are ready.")
asyncio.run(main())
