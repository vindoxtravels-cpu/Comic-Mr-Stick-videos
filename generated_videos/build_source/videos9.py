# Batch 9: four new V-Visas comedy videos (new scripts 26-29). Voices from eleven/spec_<slug>.json.
def _c(shirt, pants, acc, look, x): return dict(x=x, shirt=shirt, pants=pants, acc=acc, look=look)
V = {
"proof_of_funds": dict(
  slug="proof_of_funds", out="VVisas_Kitchen_ProofOfFunds_Script26.mp4", bg="kitchen",
  hook=["PROOF OF FUNDS", "IN A TIFFIN?"], cta="Ask your bank for the statement format they accept.",
  chars={"ARJUN": _c((244,200,60,255),(60,70,100,255),"hoodie",1,170),
         "AMMA":  _c((140,80,170,255),(70,50,70,255),"none",-1,430)},
  lines=None, laughs=[], clink_line=4, shock=[4], point={}),
"missing_signature": dict(
  slug="missing_signature", out="VVisas_Park_MissingSignature_Script27.mp4", bg="park",
  hook=["ONE MISSING", "SIGNATURE?"], cta="Sign and check every page before you submit.",
  chars={"APPA":  _c((200,100,50,255),(190,170,120,255),"none",1,170),
         "ARJUN": _c((244,200,60,255),(60,70,100,255),"hoodie",-1,430)},
  lines=None, laughs=[], pigeon_line=11, shock=[6], point={}),
"originals_folder": dict(
  slug="originals_folder", out="VVisas_Airport_Originals_Script28.mp4", bg="airport",
  hook=["ORIGINAL", "OR PHOTO?"], cta="Keep originals and copies in separate folders.",
  chars={"OFFICER": _c((70,74,86,255),(44,48,60,255),"none",1,170),
         "ARJUN":   _c((244,200,60,255),(60,70,100,255),"hoodie",-1,440)},
  lines=None, laughs=[], suitcase_line=9, shock=[3,7], point={}),
"dependent_bruno": dict(
  slug="dependent_bruno", out="VVisas_Office_DependentBruno_Script29.mp4", bg="office",
  hook=["DEPENDENT?", "MY DOG?"], cta="Check who counts as a dependent on the official list.",
  chars={"AGENT": _c((90,96,110,255),(50,54,64,255),"none",1,130),
         "AMMA":  _c((140,80,170,255),(70,50,70,255),"none",0,360),
         "ARJUN": _c((244,200,60,255),(60,70,100,255),"hoodie",-1,590)},
  lines=None, laughs=[], bell_line=6, shock=[2,3], point={}),
}
# Fill timeline lines from the voice specs so on-screen text always matches the audio.
import json as _json, os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
for _k, _c in V.items():
    _spec = _json.load(open(_os.path.join(_HERE, "..", "..", "eleven", f"spec_{_k}.json")))
    _c["lines"] = [(l["who"], l["text"], 0.4) for l in _spec["lines"]]
