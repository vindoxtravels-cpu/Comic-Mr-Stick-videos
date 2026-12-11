# Ticket First (script 18 lines + existing voices) rendered at four transit locations.
import json as _json, os as _os
def _c(shirt, pants, acc, look, x): return dict(x=x, shirt=shirt, pants=pants, acc=acc, look=look)
_CH = {"ARJUN": _c((244,200,60,255),(60,70,100,255),"hoodie",1,170),
       "AMMA":  _c((140,80,170,255),(70,50,70,255),"none",-1,430)}
_HOOK = ["POV: YOU BOOKED THE FLIGHT", "BEFORE THE VISA."]
_CTA = "Check the steps before you book."
def _v(bg, out):
    return dict(slug="ticket_first", out=out, bg=bg, hook=_HOOK, cta=_CTA, chars=dict(_CH), lines=None, laughs=[], shock=[], point={})
V = {
 "goragunte": _v("goragunte", "VVisas_Goraguntepalya_TicketFirst_Script33.mp4"),
 "majestic":  _v("majestic",  "VVisas_MajesticBusStand_TicketFirst_Script34.mp4"),
 "kia":       _v("kia",       "VVisas_KempegowdaAirport_TicketFirst_Script35.mp4"),
 "mangalore": _v("mangalore", "VVisas_MangalorePort_TicketFirst_Script36.mp4"),
}
_spec = _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "eleven", "spec_ticket_first.json")))
for _k in V: V[_k]["lines"] = [(l["who"], l["text"], 0.4) for l in _spec["lines"]]
