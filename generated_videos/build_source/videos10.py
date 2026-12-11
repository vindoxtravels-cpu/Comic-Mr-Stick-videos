# Batch 10: three new V-Visas comedy videos (scripts 30-32), backgrounds: classroom, restaurant, Vidhan Soudha.
import json as _json, os as _os
def _c(shirt, pants, acc, look, x): return dict(x=x, shirt=shirt, pants=pants, acc=acc, look=look)
V = {
"sir_which_visa": dict(
  slug="sir_which_visa", out="VVisas_Classroom_SirWhichVisa_Script30.mp4", bg="classroom",
  hook=["WHICH VISA?", "SIR, WHICH?"], cta="Pick the course before you pick the flight.",
  chars={"KIRAN": _c((70,100,140,255),(40,40,60,255),"none",1,150),
         "ARJUN": _c((244,200,60,255),(60,70,100,255),"hoodie",-1,370),
         "PRIYA": _c((200,90,120,255),(60,50,70,255),"none",-1,590)},
  lines=None, laughs=[], chalk_line=9, shock=[4,6], point={}),
"tiffin_proof": dict(
  slug="tiffin_proof", out="VVisas_Restaurant_TiffinProof_Script31.mp4", bg="restaurant",
  hook=["NO DESSERT", "WITHOUT PROOF"], cta="Show the full statement, not a screenshot.",
  chars={"APPA":   _c((200,100,50,255),(190,170,120,255),"none",1,170),
         "WAITER": _c((240,240,240,255),(40,40,50,255),"none",-1,470)},
  lines=None, laughs=[], clink_line=7, shock=[2,8], point={}),
"protest_zone": dict(
  slug="protest_zone", out="VVisas_VidhanSoudha_ProtestZone_Script32.mp4", bg="vidhan",
  hook=["GIVE ME A", "VISA SLOT!"], cta="Book your slot on the official portal first.",
  chars={"ARJUN":  _c((244,200,60,255),(60,70,100,255),"hoodie",1,150),
         "PRIYA":  _c((200,90,120,255),(60,50,70,255),"none",1,360),
         "POLICE": _c((30,60,140,255),(30,30,40,255),"none",-1,580)},
  lines=None, laughs=[], whistle_line=3, shock=[1,4], point={}),
}
for _k, _c in V.items():
    _spec = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "eleven", f"spec_{_k}.json")))
    _c["lines"] = [(l["who"], l["text"], 0.4) for l in _spec["lines"]]
