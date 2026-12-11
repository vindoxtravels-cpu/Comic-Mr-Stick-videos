import math, subprocess, wave, json, sys, os, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from videos11 import V
SR=44100; W,H,FPS=720,1280,30
BLACK=(20,20,20,255); HEAD=(246,231,203,255); WHITE=(255,255,255,255)
FONT="/usr/share/fonts/truetype/google-fonts/Poppins-BoldItalic.ttf"; FONT_B="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FONT_R="/usr/share/fonts/truetype/google-fonts/Poppins-Regular.ttf"
C=V[sys.argv[1]]; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,"..",".."))
VDIR=os.path.join(ROOT,"eleven",C["slug"]); OUT=os.path.join(ROOT,"generated_videos",C["out"]+".part.mp4")
WORK=os.path.join(ROOT,"_work",C["slug"]); os.makedirs(WORK,exist_ok=True)
META=json.load(open(VDIR+"/voices.json"))
LOGO=Image.open(os.path.join(ROOT,"_work","vvisa_logo.png")).convert("RGBA")
def load_mp3(p):
    raw=subprocess.run(["ffmpeg","-v","error","-i",p,"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True).stdout
    return np.frombuffer(raw,np.float32).copy()
# ---------- timeline (voice lines trimmed to speech, word timings from ElevenLabs alignment)
t=0.35; tl=[]; parts=[]
assert len(META["lines"])==len(C["lines"]), "voice count != script lines"
for i,(who,text,pause) in enumerate(C["lines"]):
    a=load_mp3(VDIR+"/"+META["lines"][i]["file"]); nz=np.nonzero(np.abs(a)>0.01)[0]
    lead=max(0.0,nz[0]/SR-0.03) if len(nz) else 0.0
    a=a[int(lead*SR):(nz[-1]+int(0.06*SR)) if len(nz) else None]; dur=len(a)/SR
    ws=[(max(0.0,w[0]-lead),w[1].strip(".,!?")) for w in META["lines"][i]["words"] if w[1].strip(".,!?")]
    tl.append(dict(i=i,spk=who,text=text,t0=t,t1=t+dur,words=[(t+w[0],w[1]) for w in ws])); parts.append((t,a)); t+=dur+pause
T_LAUGH=tl[-1]["t1"]+0.35; LAUGH_LEN=2.6; T_CTA=T_LAUGH+LAUGH_LEN; TOTAL=T_CTA+4.2
# ---------- audio
N=int(TOTAL*SR); mix=np.zeros(N,np.float32); rng=np.random.default_rng(3)
def put(s,a,g=1.0):
    s=int(s*SR); e=min(N,s+len(a))
    if 0<=s<N: mix[s:e]+=a[:e-s]*g
for s,a in parts: put(s,a,0.9)
for k in range(2):
    a=load_mp3(f"{VDIR}/laugh_{k}.mp3"); nz=np.nonzero(np.abs(a)>0.01)[0]
    if len(nz): a=a[max(0,nz[0]-int(0.03*SR)):nz[-1]]
    a=a[:int((LAUGH_LEN-0.2*k)*SR)].copy(); fl=min(len(a),int(0.5*SR)); a[-fl:]*=np.linspace(1,0,fl); put(T_LAUGH+0.2*k,a,0.8)
def tone(f,d,g=0.4,sq=False):
    n=int(d*SR); x=np.arange(n)/SR; w=np.sin(2*np.pi*f*x); w=np.sign(w)*0.6 if sq else w
    return (w*np.minimum(1,np.minimum(x/0.01,(d-x)/0.03))*g).astype(np.float32)
def whoosh(d=1.0,g=0.5):
    n=int(d*SR); x=np.arange(n)/SR; nz=np.convolve(rng.standard_normal(n),np.ones(30)/30,mode="same"); return (nz*np.sin(np.pi*x/d)**2*g*3).astype(np.float32)
def bell(d=1.0,g=0.35):
    n=int(d*SR); x=np.arange(n)/SR; return ((np.sin(2*np.pi*1400*x)*np.exp(-3.2*x)*0.6+np.sin(2*np.pi*2100*x)*np.exp(-4.5*x)*0.3)*g).astype(np.float32)
def thump():
    n=int(0.35*SR); x=np.arange(n)/SR; return (np.sin(2*np.pi*95*x)*np.exp(-x*22)*0.9).astype(np.float32)
amb=np.convolve(rng.standard_normal(N),np.ones(200)/200,mode="same").astype(np.float32)*0.5
bg=C["bg"]
if bg=="kitchen":
    mix+=amb*0.04+0.02*np.sin(2*np.pi*55*np.arange(N)/SR).astype(np.float32)          # fridge hum
    put(tl[C["clink_line"]]["t1"]+0.05,np.concatenate([tone(1800,0.12,0.3),np.zeros(int(0.05*SR),np.float32),tone(2600,0.2,0.25)]))
if bg=="airport":
    mix+=amb*0.1
    put(0.1,np.concatenate([tone(880,0.25,0.25),tone(660,0.4,0.25)]))                       # boarding chime
    put(tl[C["suitcase_line"]]["t0"],whoosh(1.2,0.3))
if bg=="park":
    mix+=amb*0.06
    for k,ts in enumerate([0.6,2.1,4.4,6.2,8.9,11.0]):
        if ts<TOTAL-1: put(ts,tone(2600+300*(k%3),0.09,0.12))
    put(tl[C["pigeon_line"]]["t0"]+0.2,whoosh(0.6,0.3))
if bg=="office":
    mix+=amb*0.05
    put(tl[C["bell_line"]]["t0"]+0.25,bell(1.2,0.4))
if bg=="classroom":
    mix+=amb*0.03
    put(0.05,bell(1.6,0.35))
    put(tl[C["chalk_line"]]["t0"],np.concatenate([tone(3000,0.08,0.10),tone(3300,0.12,0.10)]))
if bg=="restaurant":
    mix+=amb*0.08
    put(tl[C["clink_line"]]["t1"]+0.05,np.concatenate([tone(2200,0.1,0.25),np.zeros(int(0.04*SR),np.float32),tone(2900,0.15,0.22)]))
if bg=="vidhan":
    mix+=amb*0.07
    put(tl[C["whistle_line"]]["t0"],np.concatenate([tone(2400,0.3,0.2),tone(2600,0.4,0.2)]))
put(T_CTA,thump(),1.0)
mix=mix/max(1.0,np.abs(mix).max()/0.95)
with wave.open(WORK+"/audio.wav","wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix*32767).astype(np.int16).tobytes())
# ---------- helpers
def vgrad(w,h,top,bot):
    a=np.linspace(0,1,h)[:,None,None]; arr=(np.array(top)[None,None,:]*(1-a)+np.array(bot)[None,None,:]*a).astype(np.uint8)
    return Image.fromarray(np.repeat(arr,w,axis=1),"RGB").convert("RGBA")
def ease(x): x=max(0.0,min(1.0,x)); return x*x*(3-2*x)
_f={}
def font(sz,p=FONT):
    if (sz,p) not in _f: _f[(sz,p)]=ImageFont.truetype(p,sz)
    return _f[(sz,p)]
FEET=960
LOGO_SM=LOGO.resize((236,round(236*LOGO.height/LOGO.width)),Image.LANCZOS)
LOGO_BIG=LOGO.resize((500,round(500*LOGO.height/LOGO.width)),Image.LANCZOS)
PILL=Image.new("RGBA",(LOGO_SM.width+26,LOGO_SM.height+14),(0,0,0,0))
ImageDraw.Draw(PILL).rounded_rectangle([0,0,PILL.width-1,PILL.height-1],radius=18,fill=(255,255,255,240),outline=(14,28,66,255),width=2)
PILL.alpha_composite(LOGO_SM,(13,7))
# ---------- backgrounds (Ticket First, four transit locations)
def static_bg():
    im=Image.new("RGBA",(W,H),(220,220,210,255)); d=ImageDraw.Draw(im)
    if bg=="goragunte":
        im.paste(vgrad(W,700,(170,205,235),(226,236,242)),(0,0)); d=ImageDraw.Draw(im)
        for x2,h in [(10,150),(150,100),(300,170),(470,120),(600,160)]: d.rectangle([x2,640-h,x2+120,640],fill=(214,200,176,255),outline=BLACK,width=3)
        for x2 in range(-30,W+160,160): d.rectangle([x2,300,x2+34,640],fill=(168,168,172,255),outline=BLACK,width=3)
        d.rectangle([0,250,W,302],fill=(150,150,156,255),outline=BLACK,width=4)
        d.rectangle([200,140,520,186],fill=(20,110,70,255),outline=BLACK,width=4)
        d.text((360,163),"GORAGUNTEPALYA",font=font(28,FONT_B),fill=WHITE,anchor="mm")
        d.rectangle([0,640,W,930],fill=(88,90,96,255))
        for x2 in range(0,W,120): d.rectangle([x2,800,x2+60,810],fill=(250,250,240,255))
        d.rectangle([0,930,W,960],fill=(190,190,186,255),outline=BLACK,width=3)
        d.rectangle([0,960,W,H],fill=(206,198,180,255))
        d.line([620,330,620,930],fill=BLACK,width=10)
        d.rectangle([592,330,648,440],fill=(30,30,30,255),outline=BLACK,width=3)
    elif bg=="majestic":
        im.paste(vgrad(W,560,(200,226,240),(246,244,232)),(0,0)); d=ImageDraw.Draw(im)
        d.rectangle([0,90,W,200],fill=(232,122,52,255),outline=BLACK,width=5)
        for x2 in range(0,W,60): d.polygon([(x2,200),(x2+30,200),(x2+30,232),(x2,232)],fill=(250,246,236,255))
        d.rectangle([150,110,570,170],fill=(20,60,120,255),outline=BLACK,width=4)
        d.text((360,140),"MAJESTIC BUS STAND",font=font(30,FONT_B),fill=WHITE,anchor="mm")
        d.rectangle([0,232,W,560],fill=(206,206,200,255))
        for k in range(4):
            d.rectangle([60+k*160,400,180+k*160,440],fill=(30,30,36,255),outline=BLACK,width=2)
            d.text((120+k*160,420),f"BAY {k+1}",font=font(22,FONT_B),fill=(255,220,80,255),anchor="mm")
        d.rectangle([0,560,W,930],fill=(190,190,186,255))
        for x2 in range(0,W,160): d.line([x2,560,x2,930],fill=(170,170,166,255),width=3)
        d.rectangle([0,520,W,532],fill=(250,200,40,255),outline=BLACK,width=2)
        for x2 in (40,680): d.rectangle([x2-12,200,x2+12,930],fill=(180,180,184,255),outline=BLACK,width=3)
        d.rectangle([0,930,W,960],fill=(170,170,166,255),outline=BLACK,width=3)
        d.rectangle([0,960,W,H],fill=(150,150,146,255))
    elif bg=="kia":
        im.paste(vgrad(W,560,(170,210,240),(232,240,246)),(0,0)); d=ImageDraw.Draw(im)
        d.rectangle([0,50,W,128],fill=(20,50,110,255),outline=BLACK,width=4)
        d.text((360,89),"KEMPEGOWDA INTERNATIONAL",font=font(30,FONT_B),fill=WHITE,anchor="mm")
        d.rectangle([20,150,700,520],fill=(150,200,240,255),outline=BLACK,width=5)
        for x2 in range(190,700,170): d.line([x2,150,x2,520],fill=BLACK,width=4)
        d.rectangle([0,520,W,930],fill=(236,240,246,255),outline=BLACK,width=4)
        d.rectangle([470,580,700,630],fill=(28,30,36,255),outline=BLACK,width=5)
        d.text((585,605),"DEPARTURES",font=font(26,FONT_B),fill=(255,220,80,255),anchor="mm")
        d.rectangle([0,930,W,960],fill=(60,60,66,255),outline=BLACK,width=3)
        d.rectangle([0,960,W,H],fill=(200,202,206,255))
        for x2 in range(-60,W+200,140): d.line([x2,960,x2-220,H],fill=(184,186,190,255),width=2)
    elif bg=="mangalore":
        im.paste(vgrad(W,420,(186,220,236),(214,238,240)),(0,0)); d=ImageDraw.Draw(im)
        d.rectangle([0,380,W,700],fill=(40,140,160,255))
        d.rectangle([0,700,W,930],fill=(176,172,160,255),outline=BLACK,width=4)
        for x2 in range(40,W,160): d.rectangle([x2,700,x2+30,730],fill=(60,60,66,255),outline=BLACK,width=2)
        d.rectangle([0,930,W,960],fill=(120,118,112,255),outline=BLACK,width=3)
        d.rectangle([0,960,W,H],fill=(150,146,136,255))
        d.polygon([(20,440),(700,440),(640,520),(90,520)],fill=(40,40,50,255),outline=BLACK)
        for k,c in enumerate([(220,70,60),(60,120,220),(240,190,60),(90,170,100),(220,70,60)]):
            d.rectangle([110+k*110,380,210+k*110,440],fill=c,outline=BLACK,width=3)
        d.rectangle([600,150,616,700],fill=(230,140,40,255),outline=BLACK,width=3)
        d.line([608,160,460,160],fill=BLACK,width=8)
        d.line([470,160,470,260],fill=BLACK,width=3)
        d.rectangle([440,260,500,300],fill=(230,140,40,255),outline=BLACK,width=3)
        d.rectangle([150,220,420,270],fill=(20,70,120,255),outline=BLACK,width=4)
        d.text((285,245),"MANGALORE PORT",font=font(28,FONT_B),fill=WHITE,anchor="mm")
    g=(np.random.default_rng(5).standard_normal((H,W))*4).astype(np.int16); arr=np.array(im).astype(np.int16); arr[...,:3]=np.clip(arr[...,:3]+g[...,None],0,255)
    return Image.fromarray(arr.astype(np.uint8),"RGBA")
BG=static_bg()
# ---------- sprites
S=2; SW,SH=300,520
_c={}
def sprite(shirt,pants,acc,eyes,look,mouth,pose,sweat,scale):
    key=(shirt,pants,acc,eyes,look,mouth,pose,sweat,scale)
    if key in _c: return _c[key]
    im=Image.new("RGBA",(SW*S,SH*S),(0,0,0,0)); d=ImageDraw.Draw(im); P=lambda x,y:(x*S,y*S)
    def stroke(pts,w,col=BLACK):
        d.line([P(*p) for p in pts],fill=col,width=int(w*S),joint="curve")
        for p in (pts[0],pts[-1]): d.ellipse([P(p[0]-w/2,p[1]-w/2),P(p[0]+w/2,p[1]+w/2)],fill=col)
    def circ(c,r,fill,ol=None,w=0): d.ellipse([P(c[0]-r,c[1]-r),P(c[0]+r,c[1]+r)],fill=fill,outline=ol,width=int(w*S))
    for sx in (-1,1):
        stroke([(130+sx*15,330),(130+sx*19,488)],26); stroke([(130+sx*15,330),(130+sx*19,488)],18,pants)
        d.ellipse([P(130+sx*22-20,490),P(130+sx*22+20,508)],fill=BLACK)
    if acc=="hair": d.rounded_rectangle([P(66,120),P(194,226)],radius=40*S,fill=(104,66,38,255),outline=BLACK,width=3*S)
    d.rounded_rectangle([P(96,212),P(164,340)],radius=18*S,fill=shirt,outline=BLACK,width=4*S)
    if acc=="hoodie":
        d.arc([P(96,196),P(164,250)],20,160,fill=BLACK,width=4*S)
        d.line([P(104,214),P(100,330)],fill=(40,40,46,255),width=5*S); d.line([P(156,214),P(160,330)],fill=(40,40,46,255),width=5*S)
    L0,R0=(98,228),(162,228)
    arms={"down":([L0,(88,285),(86,328)],[R0,(172,285),(174,328)]),"gesture":([L0,(88,285),(86,328)],[R0,(196,252),(214,212)]),
          "gesture2":([L0,(70,262),(52,214)],[R0,(172,285),(174,328)]),"shock":([L0,(66,262),(88,198)],[R0,(194,262),(172,198)]),
          "shrug":([L0,(66,270),(46,238)],[R0,(194,270),(214,238)]),"cover":([L0,(88,285),(86,328)],[R0,(182,238),(140,192)])}[pose]
    for pts in arms: stroke(pts,7); circ(pts[-1],9,BLACK)
    circ((130,150),58,HEAD,BLACK,4.5)
    if acc=="hair": d.chord([P(72,92),P(188,208)],200,340,fill=(104,66,38,255),outline=BLACK,width=3*S)
    d.arc([P(78,98),P(182,202)],210,250,fill=(255,250,238,255),width=int(5*S))
    for sx in (-1,1):
        ex,ey=130+sx*21,150
        if eyes in("laugh","blink"):
            if eyes=="laugh": d.arc([P(ex-15,ey-8),P(ex+15,ey+16)],200,340,fill=BLACK,width=4*S)
            else: stroke([(ex-14,ey+2),(ex+14,ey+2)],4)
            continue
        r=19 if eyes=="shock" else 16; circ((ex,ey),r,(255,255,255,255),BLACK,3.5); pr=3.5 if eyes=="shock" else 6
        circ((ex+look*6,ey+2),pr,BLACK); circ((ex+look*6-2,ey),1.6,(255,255,255,255))
        if eyes=="deadpan": d.rectangle([P(ex-17,ey-19),P(ex+17,ey-1)],fill=HEAD); stroke([(ex-16,ey-1),(ex+16,ey-1)],3.5)
        if eyes=="shock": d.arc([P(ex-16,ey-38),P(ex+16,ey-14)],205,335,fill=BLACK,width=4*S)
    mx,my=130,190
    if mouth=="closed": stroke([(mx-9,my),(mx+9,my)],3.5)
    elif mouth=="small": d.ellipse([P(mx-7,my-6),P(mx+7,my+6)],fill=BLACK)
    elif mouth=="wide": d.ellipse([P(mx-13,my-8),P(mx+13,my+12)],fill=BLACK); d.ellipse([P(mx-7,my+3),P(mx+7,my+11)],fill=(200,80,80,255))
    elif mouth=="grin":
        d.chord([P(mx-22,my-14),P(mx+22,my+22)],0,180,fill=BLACK); d.chord([P(mx-13,my-2),P(mx+13,my+14)],0,180,fill=(200,80,80,255)); d.rectangle([P(mx-18,my-14),P(mx+18,my-8)],fill=(255,255,255,255))
    if sweat:
        d.polygon([P(190,92),P(180,114),P(200,114)],fill=(110,198,255,255),outline=BLACK); circ((190,116),10,(110,198,255,255),BLACK,2)
    out=im.resize((int(SW*scale),int(SH*scale)),Image.LANCZOS); _c[key]=out; return out
# ---------- state
def line_at(t):
    for L in tl:
        if L["t0"]-0.02<=t<=L["t1"]+0.04: return L
def speaking(L,t):
    if not L: return False
    for k,(ws,_) in enumerate(L["words"]):
        we=L["words"][k+1][0] if k+1<len(L["words"]) else L["t1"]
        if ws<=t<=we-0.04: return True
    return False
SHOCK=set(C.get("shock",[])); POINT=C.get("point",{}); PH={n:i*1.9 for i,n in enumerate(C["chars"])}
def state(name,t,L):
    ch=C["chars"][name]; spk=L["spk"] if L else None
    st=dict(eyes="open",look=ch["look"],mouth="closed",pose="down",sweat=False,dy=int(2.5*math.sin(t*2.3+PH[name])))
    if spk==name:
        st["mouth"]=["small","wide","wide","small"][int(t*13)%4]
        st["pose"]=POINT.get(L["i"],"gesture" if int(t*1.8)%2==0 else "gesture2")
        if L["i"] in SHOCK and speaking(L,t): st["eyes"]="shock"
    else:
        if L and L["i"] in SHOCK: st["eyes"]="shock"; st["pose"]="shock" if L["i"]%2 else "down"; st["sweat"]=True
        else: st["eyes"]="deadpan" if (L and L["i"]>=len(tl)-3) else "open"
    if t>=T_LAUGH-0.05: st.update(eyes="laugh",mouth="grin",pose="cover",sweat=False,dy=int(8*abs(math.sin((t-T_LAUGH)*15))))
    elif st["eyes"] in("open","deadpan") and ((t*0.8+PH[name])%3.3)<0.13: st["eyes"]="blink"
    return st
# ---------- captions / overlays
def stroke_text(d,xy,txt,f,fill,sw=8):
    d.text(xy,txt,font=f,fill=fill,anchor="mm",stroke_width=sw,stroke_fill=BLACK)
def caption_at(t):
    if t>=T_LAUGH+0.1 and t<T_CTA-0.2:
        k=int((t-T_LAUGH)/0.55); return ("HA HA HA" if k%2==0 else "HAHAHA"),T_LAUGH+k*0.55
    for L in tl:
        if L["t0"]-0.02<=t<=L["t1"]+0.15:
            cur=None; st=L["t0"]
            for ws,w in L["words"]:
                if ws<=t+0.01: cur,st=w,ws
            return (cur,st) if cur else None
def pop(a): return 0.8+0.4*a/0.07 if a<0.07 else (1.2-0.2*(a-0.07)/0.07 if a<0.14 else 1.0)
def pigeon(d,x,y,flip=False):
    d.ellipse([x-22,y-12,x+22,y+12],fill=(150,150,160,255),outline=BLACK,width=3)
    d.ellipse([x+(14 if not flip else -36),y-22,x+(34 if not flip else -16),y-2],fill=(150,150,160,255),outline=BLACK,width=3)
    d.polygon([(x+(32 if not flip else -32),y-12),(x+(44 if not flip else -44),y-8),(x+(32 if not flip else -32),y-4)],fill=(240,170,60,255),outline=BLACK)
def dyn_bg(d,im,t):
    if bg=="goragunte":
        ph=t%6.0; col=[(230,40,40,255),(250,190,40,255),(40,200,80,255)]
        lit=0 if ph<3.0 else (1 if ph<3.5 else 2)
        for k,cy in enumerate((355,385,415)): d.ellipse([609,cy-11,631,cy+11],fill=col[k] if k==lit else (60,60,60,255),outline=BLACK,width=2)
        x=-220+(W+440)*((t/7.0)%1.0)
        d.rounded_rectangle([x,560,x+260,660],radius=14,fill=(40,140,70,255),outline=BLACK,width=4)
        for wx in range(0,260,60): d.rectangle([x+wx+10,575,x+wx+50,605],fill=(190,230,240,255),outline=BLACK,width=2)
    elif bg=="majestic":
        x=(W+40)-((W+40)-190)*ease(min(1.0,t/4.0))
        d.rounded_rectangle([x,500,x+360,650],radius=18,fill=(40,140,70,255),outline=BLACK,width=5)
        for wx in range(0,360,90): d.rectangle([x+wx+14,520,x+wx+74,560],fill=(190,230,240,255),outline=BLACK,width=2)
        d.rectangle([x+10,600,x+350,612],fill=(250,200,40,255))
    elif bg=="kia":
        px=-120+(W+240)*((t/8.0)%1.0)
        d.polygon([(px-10,216),(px+30,216),(px-20,176),(px-40,176)],fill=(245,245,248,255),outline=BLACK)
        d.polygon([(px-10,220),(px+25,220),(px-30,262),(px-50,262)],fill=(245,245,248,255),outline=BLACK)
        d.ellipse([px-70,206,px+70,230],fill=(250,250,252,255),outline=BLACK,width=3)
        d.polygon([(px+55,216),(px+70,216),(px+80,188),(px+66,188)],fill=(20,50,110,255),outline=BLACK)
        d.line([(px-66,218),(px+62,218)],fill=(20,50,110,255),width=3)
    elif bg=="mangalore":
        for k in range(6):
            x=((k*140+t*45)%(W+120))-60; y=560+(k%3)*48
            d.arc([x-34,y-7,x+34,y+7],200,340,fill=WHITE,width=3)
def cta_card(a):
    im=Image.new("RGBA",(W,H),(14,28,66,255)); d=ImageDraw.Draw(im); gold=(212,175,55,255)
    d.rounded_rectangle([50,190,670,580],radius=40,fill=WHITE,outline=gold,width=8)
    im.alpha_composite(LOGO_BIG,(110,250))
    for k,ln in enumerate(textwrap.wrap(C["cta"],20)):
        d.text((360,640+k*50),ln,font=font(40,FONT_B),fill=WHITE,anchor="mm")
    d.text((360,790),"Study abroad. Work abroad.",font=font(34),fill=(230,230,240,255),anchor="mm")
    d.text((360,840),"Step by step guidance.",font=font(34),fill=(230,230,240,255),anchor="mm")
    d.rounded_rectangle([140,900,580,1010],radius=30,fill=gold); d.text((360,955),"vvisa.in",font=font(64,FONT_B),fill=(14,28,66,255),anchor="mm")
    d.text((360,1100),"Follow for more visa comedy",font=font(34),fill=(200,200,215,255),anchor="mm")
    return im
CTA_IMG=cta_card(0)
# ---------- render
names=list(C["chars"]); SC=0.85
if os.environ.get("STILL"):
    for tt in (0.5,3.0,6.0):
        im=BG.copy(); d=ImageDraw.Draw(im); dyn_bg(d,im,tt); d=ImageDraw.Draw(im); L=line_at(tt)
        for n in names:
            st=state(n,tt,L); ch=C["chars"][n]
            sp=sprite(ch["shirt"],ch["pants"],ch["acc"],st["eyes"],st["look"],st["mouth"],st["pose"],st["sweat"],SC)
            im.alpha_composite(sp,(int(ch["x"]-130*SC),int(FEET-508*SC+st["dy"])))
        im.convert("RGB").save(f"{WORK}/still_{C['bg']}_{tt}.jpg",quality=92)
    print("STILLS",C["bg"]); sys.exit(0)
ff=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",WORK+"/audio.wav",
    "-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest",OUT],stdin=subprocess.PIPE)
for fr in range(int(TOTAL*FPS)):
    t=fr/FPS
    if t>=T_CTA:
        ff.stdin.write(CTA_IMG.convert("RGB").tobytes()); continue
    im=BG.copy(); d=ImageDraw.Draw(im); dyn_bg(d,im,t); d=ImageDraw.Draw(im)
    L=line_at(t)
    for n in names:
        st=state(n,t,L); ch=C["chars"][n]
        sp=sprite(ch["shirt"],ch["pants"],ch["acc"],st["eyes"],st["look"],st["mouth"],st["pose"],st["sweat"],SC)
        im.alpha_composite(sp,(int(ch["x"]-130*SC),int(FEET-508*SC+st["dy"])))
    d=ImageDraw.Draw(im)
    im.alpha_composite(PILL,((W-PILL.width)//2,1140))                                           # V-Visas logo watermark
    if t<2.6:
        for k,tx in enumerate(C["hook"]): stroke_text(d,(360,150+k*70),tx,font(46,FONT_B),WHITE,6)
    cap=caption_at(t)
    if cap:
        w,st0=cap; sc=pop(t-st0); fs=int(78*sc)
        while font(fs).getlength(w.upper())>640 and fs>30: fs-=4
        stroke_text(d,(360,1060),w.upper(),font(fs),(255,230,60,255),9)
    ff.stdin.write(im.convert("RGB").tobytes())
ff.stdin.close(); ff.wait(); print("DONE",OUT,round(TOTAL,1),"s")
