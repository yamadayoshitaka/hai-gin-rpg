"""Original deterministic transparent VFX flipbooks, no external imagery or paid APIs."""
import argparse,json,math
from pathlib import Path
import numpy as np
from PIL import Image
P={"fire":(255,99,20),"ice":(130,220,255),"lightning":(173,181,255),"water":(40,145,255),"earth":(188,126,69),"wind":(178,244,214),"light":(255,237,156),"dark":(127,66,209),"heal":(98,255,161),"slash":(217,237,255),"impact":(255,190,91),"smoke":(104,110,117),"barrier":(108,194,255),"poison":(153,212,62),"summon":(189,128,255),"dust":(182,156,115),"sleep":(133,160,239),"buff":(255,211,82),"debuff":(199,78,132)}
def frame(kind,t,n):
    y,x=np.mgrid[:n,:n]/(n-1)*2-1;y=-y;r=np.hypot(x,y);a=np.arctan2(y,x);fade=math.sin(math.pi*t)**.65
    if kind=="slash":
        arc=np.maximum(0,np.cos(a-2.5*t))**3
        radius=.38+.36*t
        alpha=np.exp(-((r-radius)/.026)**2)*arc
        alpha+=.45*np.exp(-((r-radius+.065)/.065)**2)*arc
        alpha+=.25*np.exp(-((r-radius-.09)/.025)**2)*np.maximum(0,np.cos(a*13-t*9))**16
    elif kind=="wind":
        alpha=np.exp(-((r-(.40+.30*t))/.055)**2)*np.maximum(0,np.cos(a-2.5*t))**2
    elif kind=="lightning":
        center=.16*np.sin(y*19+t*12)+.07*np.cos(y*39-t*7)
        alpha=np.exp(-((x-center)/.033)**2)*np.exp(-(y/.8)**6)
        alpha+=.25*np.exp(-((x-center)/.10)**2)
        for j in (-1,1):
            branch=center+j*.48*np.maximum(0,j*y+.25)
            alpha+=.48*np.exp(-((x-branch)/.019)**2)*np.exp(-((y-j*.36)/.32)**4)
    elif kind=="fire":
        alpha=np.zeros_like(r)
        for j in range(7):
            dx=(j-3)*.105+.045*np.sin(y*13+t*17+j)
            height=.22+.45*t+.10*math.sin(j*2.4+t*7)
            alpha+=.65*np.exp(-((x-dx)/(.09+.04*t))**2-((y-height+.28)/(.25+.15*t))**2)
        alpha*=np.clip((1+y)*1.4,0,1)
    elif kind in ("smoke","dust","poison"):
        radius=.20+.49*t;rr=np.hypot(x*(1.1 if kind=="fire" else 1),y-(.22*t if kind=="fire" else 0))
        alpha=np.exp(-(rr/radius)**2*3)*(0.65+.35*np.sin(a*6+r*24-t*13)**2)
        if kind=="fire":alpha*=np.clip((1+y)*.9,0,1)
    elif kind=="ice":
        alpha=np.exp(-((r-.5*t)/.085)**2)*np.abs(np.cos(a*3))**12
        for j in range(6):
            angle=j*math.pi/3
            along=x*math.cos(angle)+y*math.sin(angle)
            across=-x*math.sin(angle)+y*math.cos(angle)
            alpha+=.65*np.exp(-(across/.018)**2)*np.clip(along*20,0,1)*np.clip((.18+.58*t-along)*18,0,1)
            alpha+=.3*np.exp(-((np.abs(across)-.45*np.maximum(0,along-.22))/.02)**2)*np.exp(-((along-.4*t)/.12)**2)
    elif kind=="water":
        wave=.22+.48*t+.035*np.sin(a*7-t*12)
        alpha=np.exp(-((r-wave)/.045)**2)+.45*np.exp(-((r-wave+.12)/.065)**2)
        alpha+=.35*np.exp(-((r-.72*t)/.09)**2)*np.maximum(0,np.cos(a*11+t*4))**14
    elif kind=="earth":
        alpha=np.zeros_like(r)
        for j in range(9):
            ang=j*2.399963;dist=(.12+.55*t)*(.65+.35*math.sin(j*7)**2)
            dx=x-dist*math.cos(ang);dy=y-dist*math.sin(ang)
            alpha+=np.exp(-((np.abs(dx)+np.abs(dy))/(.045+.025*(1-t)))**4)
        alpha+=.28*np.exp(-(r/(.18+.42*t))**2)
    elif kind=="summon":
        alpha=np.exp(-((r-.58)/.025)**2)+.6*np.exp(-((r-.44)/.018)**2)
        alpha+=.7*np.exp(-((r-.51)/.08)**2)*np.abs(np.cos(a*6-t*3))**24
        alpha+=.45*np.exp(-((r-.35-.07*np.sin(a*5+t*6))/.025)**2)
    elif kind=="barrier":
        alpha=np.exp(-((r-.68)/.035)**2)+.35*np.exp(-((r-.59)/.055)**2)
        alpha+=.5*np.exp(-((r-.62)/.10)**2)*np.abs(np.cos(a*6))**18
    elif kind=="heal":
        alpha=.65*np.exp(-((r-.18-.40*t)/.045)**2)
        for j in range(12):
            ang=j*2.399963+t*1.8
            px=.48*math.cos(ang);py=.48*math.sin(ang)+.18*t
            alpha+=.8*np.exp(-((x-px)/.025)**2-((y-py)/.065)**2)
    elif kind=="light":
        alpha=.7*np.exp(-(r/(.12+.25*t))**2)+.65*np.exp(-(r/.65)**4)*np.abs(np.cos(a*8+t))**24
    elif kind=="dark":
        alpha=np.exp(-((r-.40-.12*np.sin(a*3-t*8))/.075)**2)*(.4+.6*np.cos(a*4-t*5)**2)
    elif kind=="sleep":
        alpha=np.zeros_like(r)
        for j in range(5):
            px=.22*math.sin(j*2+t*4);py=-.55+j*.23+.15*t
            alpha+=.65*np.exp(-((np.hypot(x-px,y-py)-.06-.02*j)/.018)**2)
    elif kind in ("buff","debuff"):
        alpha=np.exp(-((r-(.14+.57*t))/.055)**2)*(.6+.4*np.cos(a*8-t*5)**2)+.3*np.exp(-((r-(.08+.48*t))/.10)**2)
    else:alpha=np.exp(-((r-.65*t)/.07)**2)*np.abs(np.cos(a*9))**3+.6*np.exp(-(r/(.12+.22*t))**2)
    alpha=np.clip(alpha*fade,0,1)*np.clip((1-r)*9,0,1)
    rgb=np.array(P[kind],dtype=float);core=alpha**3
    out=np.empty((n,n,4),np.uint8);out[:,:,:3]=np.uint8(np.clip(rgb+(255-rgb)*core[:,:,None],0,255));out[:,:,3]=np.uint8(alpha*255);return Image.fromarray(out,"RGBA")
def main(out):
    out.mkdir(parents=True,exist_ok=True);rows=[]
    for kind in P:
        reference=[frame(kind,i/15,256) for i in range(16)];trials=[];best=256
        for n in (128,192,256):
            frames=[frame(kind,i/15,n) for i in range(16)]
            error=max(float(np.mean(np.abs(np.asarray(a.getchannel("A"),dtype=float)-np.asarray(b.resize((256,256),Image.Resampling.BILINEAR).getchannel("A"),dtype=float)))) for a,b in zip(reference,frames))
            trials.append({"size":n,"alpha_mae":error})
            if error<=1.0:best=min(best,n)
        atlas=Image.new("RGBA",(4*best,4*best))
        for i in range(16):atlas.paste(frame(kind,i/15,best),((i%4)*best,(i//4)*best))
        p=out/(kind+".png");atlas.save(p,optimize=True)
        assert atlas.getchannel("A").getextrema()[1]>0
        rows.append({"id":kind,"url":p.name,"columns":4,"rows":4,"frames":16,"frameSize":best,"fps":24,"blend":"alpha" if kind in ("smoke","dust") else "additive","trials":trials,"license":"original procedural project asset","runtimeAdopted":False})
    (out/"vfx-master.json").write_text(json.dumps({"effects":rows},indent=2));print("VFX",len(rows),"atlases")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);main(p.parse_args().out)
