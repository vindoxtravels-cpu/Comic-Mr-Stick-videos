import math, subprocess, wave, json, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from videos6 import V
SR=44100; W,H,FPS=720,1280,30
BLACK=(20,20,20,255); HEAD=(246,231,203,255)
FONT="/usr/share/fonts/truetype/google-fonts/Poppins-BoldItalic.ttf"; FONT_B="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
C=V[sys.argv[1]]; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,"..",".."))
VDIR=os.path.join(ROOT,"eleven",C["slug"]); OUT=os.path.join(ROOT,"generated_videos",C["out"])
WORK=os.path.join(ROOT,"_work",C["slug"]); os.makedirs(WORK,exist_ok=True)
META=json.load(open(VDIR+"/voices.json"))
def load_mp3(p):
    raw=subprocess.run(["ffmpeg","-v","error","-i",p,"-f","f32le","-ac","1","-ar",str(SR),"-"],capture_output=True).stdout
    return np.frombuffer(raw,np.float32).copy()
# ---------- timeline
t=0.35; tl=[]; parts=[]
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
for k,off in enumerate([0.0,0.2]):
    a=load_mp3(f"{VDIR}/laugh_{k}.mp3"); nz=np.nonzero(np.abs(a)>0.01)[0]
    if len(nz): a=a[max(0,nz[0]-int(0.03*SR)):nz[-1]]
    a=a[:int((LAUGH_LEN-off)*SR)].copy(); fl=min(len(a),int(0.5*SR)); a[-fl:]*=np.linspace(1,0,fl); put(T_LAUGH+off,a,0.8)
def tone(f,d,g=0.4,sq=False):
    n=int(d*SR); x=np.arange(n)/SR; w=np.sin(2*np.pi*f*x); w=np.sign(w)*0.6 if sq else w
    return (w*np.minimum(1,np.minimum(x/0.01,(d-x)/0.03))*g).astype(np.float32)
def whoosh(d=1.0,g=0.5):
    n=int(d*SR); x=np.arange(n)/SR; nz=np.convolve(rng.standard_normal(n),np.ones(30)/30,mode="same"); return (nz*np.sin(np.pi*x/d)**2*g*3).astype(np.float32)
def thump():
    n=int(0.35*SR); x=np.arange(n)/SR; return (np.sin(2*np.pi*95*x)*np.exp(-x*22)*0.9).astype(np.float32)
amb=np.convolve(rng.standard_normal(N),np.ones(200)/200,mode="same").astype(np.float32)*0.5
bg=C["bg"]
if bg=="street":
    for i in C["honk"]: put(tl[i]["t0"]-0.05,np.concatenate([tone(420,0.18,0.35,True),np.zeros(int(0.06*SR),np.float32),tone(420,0.22,0.35,True)]))
    mix+=amb*0.08
if bg=="beach":
    put(tl[C["wave_line"]]["t0"]+0.3,whoosh(1.4,0.6)); mix+=amb*0.12*(0.6+0.4*np.sin(np.arange(N)/SR*1.3))
if bg=="metro":
    put(0.2,np.concatenate([tone(880,0.12,0.25),tone(660,0.25,0.25)])); put(tl[C["leave_line"]]["t0"],whoosh(2.2,0.6)); mix+=amb*0.1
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
# ---------- backgrounds
def static_bg():
    im=Image.new("RGBA",(W,H),(220,220,210,255)); d=ImageDraw.Draw(im)
    if bg=="street":
        im.paste(vgrad(W,700,(190,224,240),(252,230,200)),(0,0)); d=ImageDraw.Draw(im)
        cols=[(214,170,150),(170,190,200),(226,206,150),(190,160,176),(160,200,170)]
        x=0; k=0
        while x<W:
            bw=110+(k*37)%60; bh=300+(k*83)%220; c=cols[k%5]
            d.rectangle([x,700-bh,x+bw,700],fill=c,outline=BLACK,width=3)
            for wy in range(700-bh+25,690,55):
                for wx in range(x+14,x+bw-24,38): d.rectangle([wx,wy,wx+20,wy+28],fill=(250,240,200,255) if (wx+wy)%3 else (110,140,170,255),outline=BLACK,width=2)
            x+=bw; k+=1
        d.rectangle([0,700,W,800],fill=(200,190,170,255)); d.line([0,700,W,700],fill=BLACK,width=4)   # sidewalk
        d.rectangle([420,560,700,700],fill=(238,170,60,255),outline=BLACK,width=4)                     # chai tapri
        d.polygon([(400,560),(720,560),(700,520),(420,520)],fill=(200,60,60,255),outline=BLACK)
        d.text((560,590),"CHAI TAPRI",font=font(34,FONT_B),fill=(60,30,20,255),anchor="mm")
        d.rectangle([0,800,W,H],fill=(86,88,96,255)); d.line([0,800,W,800],fill=BLACK,width=5)
        for x2 in range(-20,W,150): d.rectangle([x2,1140,x2+80,1156],fill=(240,230,150,255))
    elif bg=="beach":
        im.paste(vgrad(W,640,(255,150,90),(255,214,150)),(0,0)); d=ImageDraw.Draw(im)
        d.ellipse([440,420,620,600],fill=(255,236,170,255)); d.rectangle([0,640,W,760],fill=(60,150,170,255))
        d.rectangle([0,760,W,H],fill=(236,208,160,255)); d.line([0,760,W,760],fill=(230,246,250,255),width=6)
        d.line([640,500,660,860],fill=(110,70,40,255),width=18)                                         # palm
        for ang in (-150,-110,-70,-30,10):
            a=math.radians(ang); d.line([650,500,650+170*math.cos(a),500+110*math.sin(a)-40],fill=(40,120,60,255),width=14)
        for x2 in range(30,700,170): d.ellipse([x2,1000+(x2%50),x2+40,1012+(x2%50)],fill=(214,184,136,255))
    else:
        d.rectangle([0,0,W,640],fill=(226,224,232,255))
        for y2 in range(0,640,64):
            for x2 in range(0,W,96): d.rectangle([x2,y2,x2+96,y2+64],outline=(196,194,204,255),width=2)
        d.rectangle([60,110,420,210],fill=(110,50,150,255),outline=BLACK,width=5)
        d.text((240,160),"MAJESTIC  >  MG ROAD",font=font(32,FONT_B),fill=(255,255,255,255),anchor="mm")
        d.rectangle([0,640,W,800],fill=(176,180,190,255)); d.line([0,640,W,640],fill=BLACK,width=5)    # train
        d.rectangle([0,800,W,H],fill=(210,206,196,255)); d.line([0,800,W,800],fill=BLACK,width=5)
        for i2 in range(0,W+160,160): d.line([i2,800,i2-200,H],fill=(190,186,176,255),width=2)
        d.rectangle([0,1120,W,1148],fill=(240,200,40,255))
        d.text((360,1134),"MIND THE GAP",font=font(22,FONT_B),fill=(40,30,0,255),anchor="mm")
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
    if acc=="towel": d.rounded_rectangle([P(92,206),P(168,226)],radius=6*S,fill=(250,250,244,255),outline=BLACK,width=3*S)
    if acc=="cap": d.rectangle([P(142,240),P(156,254)],fill=(236,190,50,255),outline=BLACK,width=2*S)
    L0,R0=(98,228),(162,228)
    arms={"down":([L0,(88,285),(86,328)],[R0,(172,285),(174,328)]),"gesture":([L0,(88,285),(86,328)],[R0,(196,252),(214,212)]),
          "gesture2":([L0,(70,262),(52,214)],[R0,(172,285),(174,328)]),"shock":([L0,(66,262),(88,198)],[R0,(194,262),(172,198)]),
          "shrug":([L0,(66,270),(46,238)],[R0,(194,270),(214,238)]),"cover":([L0,(88,285),(86,328)],[R0,(182,238),(140,192)])}[pose]
    for pts in arms: stroke(pts,7); circ(pts[-1],9,BLACK)
    circ((130,150),58,HEAD,BLACK,4.5)
    if acc=="hair": d.chord([P(72,92),P(188,208)],200,340,fill=(104,66,38,255),outline=BLACK,width=3*S)
    if acc=="cap":
        d.rounded_rectangle([P(76,88),P(184,124)],radius=14*S,fill=(60,66,80,255),outline=BLACK,width=4*S); d.rectangle([P(70,118),P(190,130)],fill=(60,66,80,255),outline=BLACK,width=3*S)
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
        st["mouth"]=["small","wide","wide","small"][int(t*13)%4]; st["look"]=-ch["look"] if False else ch["look"]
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
def dyn_bg(d,im,t):
    if bg=="street":
        bob=int(3*math.sin(t*9)) if any(abs(t-tl[i]["t0"])<0.5 for i in C["honk"]) else int(1.5*math.sin(t*5))
        y=bob; X=440
        d.rounded_rectangle([X,640+y,X+250,860+y],radius=40,fill=(244,200,50,255),outline=BLACK,width=5)
        d.polygon([(X+30,640+y),(X+220,640+y),(X+200,590+y),(X+50,590+y)],fill=(40,110,60,255),outline=BLACK)
        d.rectangle([X+55,660+y,X+130,730+y],fill=(180,220,240,255),outline=BLACK,width=4)
        for wx in (X+55,X+195): d.ellipse([wx-34,820+y,wx+34,888+y],fill=BLACK); d.ellipse([wx-14,840+y,wx+14,868+y],fill=(180,180,180,255))
        d.text((X+160,775+y),"AUTO",font=font(26,FONT_B),fill=BLACK,anchor="mm")
    elif bg=="beach":
        wl=tl[C["wave_line"]]["t0"]+0.3; ww=ease((t-wl)/1.0) if t>wl else 0; wr=ease((t-wl-1.4)/1.2) if t>wl+1.4 else 0
        sx,sy=520,860
        if ww<0.6:   # sandcastle (Kiran built it)
            d.rectangle([sx,sy+40,sx+150,sy+120],fill=(222,190,130,255),outline=BLACK,width=4)
            for k in range(4): d.rectangle([sx+k*40,sy+10,sx+k*40+26,sy+42],fill=(222,190,130,255),outline=BLACK,width=3)
            d.polygon([(sx+60,sy+10),(sx+90,sy-40),(sx+120,sy+10)],fill=(222,190,130,255),outline=BLACK); d.line([sx+90,sy-40,sx+90,sy-80],fill=BLACK,width=3); d.polygon([(sx+90,sy-80),(sx+118,sy-70),(sx+90,sy-62)],fill=(220,50,50,255))
        else: d.ellipse([sx+10,sy+90,sx+140,sy+130],fill=(206,176,122,255),outline=BLACK,width=3)
        wy=int(760+ (1-ww)*0+ww*200-wr*200) if ww>0 else None
        if ww>0 and wr<1:
            d.rectangle([0,760+int((1-ww)*0),W,760+int(ww*260-wr*260)+10],fill=(60,150,170,200))
        for k in range(8): d.arc([k*100-20+int(10*math.sin(t*2+k)),700+k%2*26,k*100+60+int(10*math.sin(t*2+k)),730+k%2*26],200,340,fill=(230,246,250,255),width=4)
        # crab + coconut
        cl=tl[C["crab_line"]]["t0"]; cx0=250
        cx=W+60-(W+60-cx0)*ease((t-(cl-3.0))/3.0) if t<cl+0.4 else cx0+(W+90-cx0)*ease((t-cl-0.4)/2.0)
        coc_taken=t>cl+0.6
        if not coc_taken: d.ellipse([cx0-26,1010,cx0+26,1062],fill=(110,70,40,255),outline=BLACK,width=3)
        cy=1050; ccx=cx+(0 if not coc_taken else 0)
        d.ellipse([ccx-34,cy-22,ccx+34,cy+22],fill=(220,70,50,255),outline=BLACK,width=3)
        for sgn in (-1,1):
            d.line([ccx+sgn*30,cy-10,ccx+sgn*52,cy-34],fill=BLACK,width=4); d.ellipse([ccx+sgn*52-10,cy-46,ccx+sgn*52+10,cy-26],fill=(220,70,50,255),outline=BLACK,width=3)
            d.ellipse([ccx+sgn*10-5,cy-34,ccx+sgn*10+5,cy-24],fill=(255,255,255,255),outline=BLACK,width=2)
            for k in range(3): d.line([ccx+sgn*(20+k*6),cy+12,ccx+sgn*(30+k*10),cy+30+int(3*math.sin(t*14+k))],fill=BLACK,width=3)
        if coc_taken: d.ellipse([ccx-18,cy-62,ccx+18,cy-26],fill=(110,70,40,255),outline=BLACK,width=3)
    else:
        lt=tl[C["leave_line"]]["t0"]; off=ease((t-lt-0.3)/2.2)*(W+200)
        d.rectangle([-off,500,W-off+6,830],fill=(236,238,244,255),outline=BLACK,width=5)
        for k in range(4): d.rectangle([20+k*180-off,540,150+k*180-off,640],fill=(150,190,220,255),outline=BLACK,width=4)
        d.rectangle([40-off,850-30,W-off-40,830],fill=(236,238,244,255))
        d.rectangle([-off,700,W-off+6,716],fill=(110,50,150,255))
        bl=tl[C["burst_line"]-1]["t1"] if C["burst_line"]>0 else 0
        if t>bl:
            for k in range(14):
                a=t-bl
                if a<0: continue
                px=190+60*math.sin(k*1.7)+ (k-7)*34*min(a,1.2); py=700+ (k%5)*10 - 300*min(a,0.5)*(1-min(a,0.5)*1.0)+ 420*max(0,a-0.5)**1.3*0.5 + k*8
                py=min(py,1090); ang=a*(60+k*20)+k*40
                pl=Image.new("RGBA",(60,80),(0,0,0,0)); pd=ImageDraw.Draw(pl); pd.rectangle([6,6,54,74],fill=(250,250,244,255),outline=BLACK,width=3)
                for q in range(4): pd.line([14,20+q*14,46,20+q*14],fill=(140,140,150,255),width=2)
                pl=pl.rotate(ang,expand=True,resample=Image.BICUBIC); im.alpha_composite(pl,(int(px-pl.width/2),int(py-pl.height/2)))
def cta_card(a):
    im=Image.new("RGBA",(W,H),(14,28,66,255)); d=ImageDraw.Draw(im); gold=(212,175,55,255)
    d.rounded_rectangle([60,330,660,950],radius=40,outline=gold,width=8)
    d.text((360,430),"V-VISAS",font=font(110,FONT_B),fill=gold,anchor="mm")
    d.text((360,550),C["cta"],font=font(42,FONT_B),fill=(255,255,255,255),anchor="mm")
    d.text((360,640),"Study abroad. Work abroad.",font=font(36),fill=(230,230,240,255),anchor="mm")
    d.text((360,700),"Step by step guidance.",font=font(36),fill=(230,230,240,255),anchor="mm")
    d.rounded_rectangle([140,790,580,900],radius=30,fill=gold); d.text((360,845),"vvisa.in",font=font(64,FONT_B),fill=(14,28,66,255),anchor="mm")
    d.text((360,1080),"Follow for more visa comedy",font=font(34),fill=(200,200,215,255),anchor="mm")
    return im
CTA_IMG=cta_card(0)
# ---------- render
names=list(C["chars"]); SC=0.85
ff=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",WORK+"/audio.wav",
    "-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest",OUT],stdin=subprocess.PIPE)
for fr in range(int(TOTAL*FPS)):
    t=fr/FPS
    if t>=T_CTA:
        a=min(1,(t-T_CTA)/0.35); f=CTA_IMG.copy(); sc=1+0.03*math.sin((t-T_CTA)*3)
        ff.stdin.write(f.convert("RGB").tobytes()); continue
    im=BG.copy(); d=ImageDraw.Draw(im); dyn_bg(d,im,t); d=ImageDraw.Draw(im)
    L=line_at(t)
    for n in names:
        st=state(n,t,L); ch=C["chars"][n]
        sp=sprite(ch["shirt"],ch["pants"],ch["acc"],st["eyes"],st["look"],st["mouth"],st["pose"],st["sweat"],SC)
        im.alpha_composite(sp,(int(ch["x"]-130*SC),int(FEET-508*SC+st["dy"])))
    d=ImageDraw.Draw(im)
    if t<2.6:
        for k,tx in enumerate(C["hook"]): stroke_text(d,(360,150+k*70),tx,font(46,FONT_B),(255,255,255,255),6)
    cap=caption_at(t)
    if cap:
        w,st0=cap; sc=pop(t-st0); fs=int(78*sc)
        while font(fs).getlength(w.upper())>640 and fs>30: fs-=4
        stroke_text(d,(360,1130),w.upper(),font(fs),(255,230,60,255),9)
    ff.stdin.write(im.convert("RGB").tobytes())
ff.stdin.close(); ff.wait(); print("DONE",OUT,round(TOTAL,1),"s")
