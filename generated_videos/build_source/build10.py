import math, subprocess, wave, json, sys, os, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from videos10 import V
SR=44100; W,H,FPS=720,1280,30
BLACK=(20,20,20,255); HEAD=(246,231,203,255); WHITE=(255,255,255,255)
FONT="/usr/share/fonts/truetype/google-fonts/Poppins-BoldItalic.ttf"; FONT_B="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
FONT_R="/usr/share/fonts/truetype/google-fonts/Poppins-Regular.ttf"
C=V[sys.argv[1]]; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,"..",".."))
VDIR=os.path.join(ROOT,"eleven",C["slug"]); OUT=os.path.join(ROOT,"generated_videos",C["out"])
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
# ---------- backgrounds
def static_bg():
    im=Image.new("RGBA",(W,H),(220,220,210,255)); d=ImageDraw.Draw(im)
    if bg=="kitchen":
        d.rectangle([0,0,W,800],fill=(170,190,160,255))                                              # sage wall
        d.rectangle([0,150,W,360],fill=(176,126,80,255),outline=BLACK,width=4)                       # upper cabinets
        for x2 in range(0,W,180): d.line([x2,150,x2,360],fill=BLACK,width=3); d.rectangle([x2+150,250,x2+160,262],fill=BLACK)
        d.rectangle([40,430,300,700],fill=(200,230,235,255),outline=BLACK,width=6)                    # window
        for k in range(4): d.ellipse([60+k*55,520+(k%2)*30,120+k*55,600+(k%2)*30],fill=(96,150,80,255))
        d.line([170,430,170,700],fill=BLACK,width=4); d.line([40,565,300,565],fill=BLACK,width=4)
        d.rectangle([380,470,690,486],fill=(120,80,50,255),outline=BLACK,width=3)                    # shelf with jars
        for k in range(5): d.rectangle([400+k*55,420,440+k*55,470],fill=(240,220,180,255),outline=BLACK,width=2)
        d.rectangle([0,790,W,960],fill=(160,116,72,255))                                              # lower cabinets
        for x2 in range(0,W,240): d.line([x2,790,x2,960],fill=BLACK,width=3); d.rectangle([x2+100,840,x2+110,852],fill=BLACK)
        d.rectangle([0,740,W,790],fill=(196,150,100,255),outline=BLACK,width=4)                       # counter top
        d.rectangle([80,700,170,740],fill=(200,200,205,255),outline=BLACK,width=3)                    # toaster
        d.rectangle([560,660,650,740],fill=(90,90,96,255),outline=BLACK,width=3)                      # coffee maker
        d.rectangle([575,630,635,660],fill=(60,60,66,255),outline=BLACK,width=2)
        d.rectangle([0,960,W,H],fill=(224,210,180,255)); d.line([0,960,W,960],fill=BLACK,width=4)
        for x2 in range(-100,W+200,120): d.line([x2,960,x2-200,H],fill=(200,186,156,255),width=2)
    elif bg=="airport":
        d.rectangle([0,0,W,470],fill=(226,230,238,255))
        d.rectangle([20,30,700,300],fill=(150,200,240,255),outline=BLACK,width=5)                    # windows
        for x2 in range(20,700,170): d.line([x2,30,x2,300],fill=BLACK,width=4)
        d.rectangle([150,320,570,440],fill=(28,30,36,255),outline=BLACK,width=5)                      # departure board
        d.text((360,345),"DEPARTURES",font=font(26,FONT_B),fill=(255,220,80,255),anchor="mm")
        d.rectangle([160,370,560,398],fill=(40,40,44,255))
        d.rectangle([0,560,W,700],fill=(200,225,235,255),outline=BLACK,width=4)                       # glass partition
        d.rectangle([250,585,470,625],fill=(20,50,110,255),outline=BLACK,width=3)
        d.text((360,605),"IMMIGRATION",font=font(24,FONT_B),fill=WHITE,anchor="mm")
        d.rectangle([0,700,W,790],fill=(236,240,246,255),outline=BLACK,width=4)                       # counter
        d.rectangle([0,840,W,880],fill=(60,60,66,255),outline=BLACK,width=3)                          # conveyor belt
        for x2 in range(0,W,40): d.ellipse([x2+4,852,x2+20,868],fill=(120,120,126,255))
        d.rectangle([0,880,W,H],fill=(200,202,206,255)); d.line([0,880,W,880],fill=BLACK,width=4)
        for x2 in range(-60,W+200,140): d.line([x2,880,x2-220,H],fill=(184,186,190,255),width=2)
    elif bg=="park":
        im.paste(vgrad(W,700,(170,215,240),(236,246,220)),(0,0)); d=ImageDraw.Draw(im)
        d.ellipse([560,90,650,180],fill=(255,230,120,255),outline=BLACK,width=3)                     # sun
        for cx,cy,r in [(140,430,120),(600,450,130)]:
            d.rectangle([cx-14,cy+60,cx+14,740],fill=(120,80,50,255),outline=BLACK,width=3)
            d.ellipse([cx-r,cy-r,cx+r,cy+int(r*0.8)],fill=(110,170,90,255),outline=BLACK,width=4)
        d.rectangle([0,700,W,H],fill=(150,196,110,255)); d.line([0,700,W,700],fill=BLACK,width=4)
        d.polygon([(300,700),(420,700),(640,H),(80,H)],fill=(226,210,170,255),outline=BLACK)          # path
        d.rectangle([500,780,700,806],fill=(150,100,60,255),outline=BLACK,width=3)                    # bench seat
        d.rectangle([500,740,700,780],fill=(130,86,50,255),outline=BLACK,width=3)                     # bench back
        d.line([520,806,510,840],fill=BLACK,width=6); d.line([680,806,690,840],fill=BLACK,width=6)
    elif bg=="classroom":
        d.rectangle([0,0,W,H],fill=(236,232,220,255))
        d.rectangle([0,0,W,90],fill=(180,200,170,255))
        d.rectangle([280,20,440,44],fill=(255,250,220,255),outline=BLACK,width=3)            # ceiling light
        d.rectangle([40,250,680,560],fill=(34,84,62,255),outline=(120,80,40,255),width=14)   # blackboard
        d.rectangle([40,560,680,580],fill=(150,110,70,255),outline=BLACK,width=3)            # chalk tray
        d.rectangle([0,880,W,H],fill=(176,140,96,255)); d.line([0,880,W,880],fill=BLACK,width=4)
        for x2 in range(-60,W+200,120): d.line([x2,880,x2-200,H],fill=(150,116,78,255),width=2)
        d.rectangle([0,660,W,700],fill=(120,90,60,255),outline=BLACK,width=3)                  # teacher's desk top
    elif bg=="restaurant":
        d.rectangle([0,0,W,700],fill=(120,60,50,255))
        for x2 in range(0,W,90): d.line([x2,0,x2,700],fill=(100,48,40,255),width=2)
        d.rectangle([40,120,260,380],fill=(250,236,200,255),outline=BLACK,width=6)            # menu board
        d.text((150,160),"MENU",font=font(40,FONT_B),fill=BLACK,anchor="mm")
        for k in range(5): d.line([70,200+k*35,230,200+k*35],fill=(90,70,60,255),width=4)
        d.rectangle([480,100,680,300],fill=(255,210,120,255),outline=BLACK,width=5)           # window
        for k in range(4): d.rectangle([60+k*150,430,120+k*150,500],fill=(200,120,40,255),outline=BLACK,width=2)  # bottles
        d.rectangle([0,700,W,800],fill=(90,50,40,255),outline=BLACK,width=4)                  # counter
        d.rectangle([0,800,W,H],fill=(200,150,100,255))
        for x2 in range(0,W,80): d.line([x2,800,x2,H],fill=(176,128,84,255),width=2)
    elif bg=="vidhan":
        im.paste(vgrad(W,820,(150,200,240),(230,240,250)),(0,0)); d=ImageDraw.Draw(im)
        d.rectangle([60,430,660,760],fill=(214,206,190,255),outline=BLACK,width=4)            # main block
        d.rectangle([250,330,470,430],fill=(222,214,198,255),outline=BLACK,width=4)           # central tower
        d.polygon([(250,330),(360,260),(470,330)],fill=(190,180,160,255),outline=BLACK)
        d.line([(360,260),(360,120)],fill=BLACK,width=4)                                      # flagpole
        d.rectangle([362,120,410,150],fill=(255,150,50,255),outline=BLACK,width=2)
        d.rectangle([362,150,410,165],fill=(250,250,250,255),outline=BLACK,width=2)
        d.rectangle([362,165,410,180],fill=(40,140,60,255),outline=BLACK,width=2)
        for x2 in range(90,660,60): d.rectangle([x2,500,x2+30,740],fill=(240,234,220,255),outline=BLACK,width=2)  # columns
        d.rectangle([40,740,680,760],fill=(226,220,206,255),outline=BLACK,width=3)
        for cx in (40,700): d.ellipse([cx-70,600,cx+70,760],fill=(110,170,90,255),outline=BLACK,width=3)  # trees
        d.rectangle([0,760,W,H],fill=(150,196,110,255)); d.line([0,760,W,760],fill=BLACK,width=4)
        d.polygon([(300,760),(420,760),(560,H),(160,H)],fill=(226,210,170,255),outline=BLACK)  # road
    else:  # office
        d.rectangle([0,0,W,800],fill=(236,226,208,255))
        for y0 in (250,385):   # certificates sit below the hook text
            d.rectangle([60,y0,220,y0+110],fill=(250,246,235,255),outline=BLACK,width=6)
            d.rectangle([76,y0+16,204,y0+94],fill=(200,160,110,255),outline=BLACK,width=2)
            for k in range(3): d.line([92,y0+38+k*20,188,y0+38+k*20],fill=(90,60,40,255),width=3)
        d.rectangle([470,250,690,480],fill=(250,210,70,255),outline=BLACK,width=6)                     # "100% SUCCESS" poster
        d.text((580,320),"100%",font=font(70,FONT_B),fill=(200,40,40,255),anchor="mm")
        d.text((580,400),"SUCCESS",font=font(40,FONT_B),fill=BLACK,anchor="mm")
        d.rectangle([0,760,W,800],fill=(120,80,60,255),outline=BLACK,width=4)                         # glossy desk top
        d.rectangle([0,800,W,960],fill=(100,66,48,255))
        d.rectangle([0,960,W,H],fill=(190,170,150,255)); d.line([0,960,W,960],fill=BLACK,width=4)
        for x2 in range(-100,W+200,110): d.line([x2,960,x2-180,H],fill=(176,156,136,255),width=2)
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
    if bg=="kitchen":   # steam rising from the coffee maker
        for k in range(3):
            pts=[(608+k*12-18+ (2*math.sin(t*3+k+j*0.7)*(j+1)),622-j*18) for j in range(6)]
            d.line(pts,fill=WHITE,width=3,joint="curve")
    elif bg=="airport":
        if int(t*2)%2==0: d.text((360,384),"DENIED BOARDING",font=font(22,FONT_B),fill=(255,70,60,255),anchor="mm")
        else: d.text((360,384),"DENIED BOARDING",font=font(22,FONT_B),fill=(120,40,40,255),anchor="mm")
        st=tl[C["suitcase_line"]]["t0"]
        if t>st:
            x=-160+(W+320)*ease((t-st)/4.0)
            d.rounded_rectangle([x,790,x+120,850],radius=10,fill=(200,40,60,255),outline=BLACK,width=4)
            d.line([x+40,790,x+60,772,x+80,790],fill=BLACK,width=4)
    elif bg=="park":
        px=300+90*math.sin(t*1.3); py=905
        fl=tl[C["pigeon_line"]]["t0"]+0.2
        if t<fl: pigeon(d,px,py,flip=math.cos(t*1.3)<0)
        else:
            k=min(1,(t-fl)/1.2); pigeon(d,px+k*380,py-k*520,flip=False)
    elif bg=="classroom":
        msg="STUDY VISA = ?"; n=min(len(msg),int(t*5))
        d.text((360,405),msg[:n],font=font(58,FONT_B),fill=WHITE,anchor="mm")
    elif bg=="restaurant":
        for k in range(3):
            pts=[(300+k*40+(2*math.sin(t*3+k+j*0.7)*(j+1)),650-j*18) for j in range(6)]
            d.line(pts,fill=WHITE,width=3,joint="curve")
    elif bg=="vidhan":
        for k,(bx,by) in enumerate([(120,200),(220,160),(560,230)]):
            x=(bx+t*30*(k+1))%(W+120)-60; y=by+8*math.sin(t*2+k)
            d.line([(x-12,y-6),(x,y),(x+12,y-6)],fill=BLACK,width=3)
    elif bg=="office":
        bt=tl[C["bell_line"]]["t0"]+0.25
        if bt<t<bt+0.6:
            for r in (22,34): d.arc([610-r,722-r,610+r,722+r],200,340,fill=BLACK,width=3)
        else: d.line([610,740,610,716],fill=BLACK,width=3)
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
