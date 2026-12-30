"""High-density measurement of visible contours in one user-supplied reference.

Native pixels, fixed 750x750 source coordinates; no GLB, optimizer, fitting or
3D depth inference. Hand-guided envelopes and bounded coherent native-image
edge search; ambiguous hair/lash/reflection sections retain low-confidence
manual priors. Occluded arc support is NOT a measurement and is clipped out.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import map_coordinates,gaussian_filter
from scipy.interpolate import PchipInterpolator

def manual():
    # x -> (upper, lower) visible ocular aperture boundaries, NOT upper lash tops.
    # Checked against the unmodified source at 1536x1536 via a 750-coordinate grid.
    return {
      'eye_R': [[239,311,311],[243,307.5,314.5],[248,304.5,318.5],[253,302,321],
          [258,299,323],[263,296.5,324.5],[268,294.5,325.0],[273,294,325.5],
          [278,293.5,325.5],[283,294,326],[288,294.5,326],[293,295.5,326],
          [298,297,325.5],[303,299,325.0],[308,302,324.5],[313,306,324],
          [318,310,323],[323,315,322],[328,320.5,320.5]],
      'eye_L': [[434,320.5,320.5],[439,315.5,322],[444,310,323],
          [449,305.5,324],[454,302,325],[459,299.5,325.5],[464,297.5,326],
          [469,296,326],[474,295.5,326.5],[479,295.5,326.5],[484,295.5,326.5],
          [489,296,326],[494,297,325.5],[499,298.5,325],[504,300,323.5],
          [509,302.5,322],[514,304.5,320],[519,307,317.5],[524,308.5,314.5],
          [530,310,310]],
      # y -> (left x,right x) exposed forehead opening. Hair transition is
      # translucent and ambiguous at the apex, NOT an anatomical scalp root.
      # Bottom y=288 is an evaluation crop cutoff, not a hair edge.
      'forehead': [[115,505,505],[120,500,514],[125,493,520],[130,490,526],
          [140,482,538],[150,475,544],[160,468,548],[170,458,552],
          [180,452,554],[190,448,557],[200,442,557],[210,440,556],
          [220,432,557],[230,430,557],[240,426,558],[250,422,558],
          [260,418,558],[270,414,557],[280,409,557],[288,405,557]],
      # Radial support geometry is approximate manual prior. Actual visible
      # boundary is contrast-refined, then clipped by measured aperture.
      'iris_R': [284.1,304.2,18.9,18.5], 'iris_L':[478.7,304.0,19.1,18.5],
      'pupil_R':[284.9,303.2,7.3,8.3], 'pupil_L':[478.7,303.0,7.5,8.5]
    }
class Sampler:
    def __init__(self,path):
        im=np.asarray(Image.open(path).convert('RGB'),float)
        self.h,self.w=im.shape[:2]
        self.Y=gaussian_filter(im@np.array([.2126,.7152,.0722]),.75)
        self.C=gaussian_filter(im[:,:,0]-im[:,:,2],.9)
        self.T=gaussian_filter(np.abs(self.Y-gaussian_filter(self.Y,2.2)),2.0)
    def get(self,a,x,y):
        xn=(np.asarray(x)+.5)*self.w/750-.5;yn=(np.asarray(y)+.5)*self.h/750-.5
        xn,yn=np.broadcast_arrays(xn,yn)
        return map_coordinates(a,[yn,xn],order=1,mode='nearest')
    def ocular(self,x,y,upper):
        # Upper: dark upper rim->brighter ocular surface; lower: contrast edge,
        # especially red/warm skin beyond the gray sclera; mixed iris/rim shadow
        # is uncertain, so magnitude cannot override the manual corridor.
        dy=1.0
        l=self.get(self.Y,x,y+dy)-self.get(self.Y,x,y-dy)
        c=self.get(self.C,x,y+dy)-self.get(self.C,x,y-dy)
        if upper:return .8*np.maximum(l,0)+.25*np.abs(l)+.60*np.abs(c)
        return .56*np.abs(l)+.75*np.maximum(c,0)+.25*np.abs(c)
    def scalp(self,x,y,left):
        # Contrast at the dominant hair/skin transition: redness and local
        # high-frequency strand texture, averaged across a narrow support.
        a=3.0
        d=self.get(self.C,x+a,y)-self.get(self.C,x-a,y)
        t=self.get(self.T,x+a,y)-self.get(self.T,x-a,y)
        return np.maximum((1 if left else -1)*d,0)+.6*np.maximum((-1 if left else 1)*t,0)
    def radial(self,x,y,nx,ny):
        # Visible iris/pupil border: dark interior/light exterior gradient.
        a=1.0
        return np.maximum(self.get(self.Y,x+a*nx,y+a*ny)-self.get(self.Y,x-a*nx,y-a*ny),0)

def samples(lo,hi,step=.5):
    return np.linspace(lo,hi,1+int(np.ceil((hi-lo)/step)))
def fit_curve(pos,prior,metric,width=2.0,confidence=.9,anchor=True):
    """DP coherent native edge search at <=.5 source pixels, inside a manual
    bounded corridor. No more than about one native pixel per dense sample.
    Costs regularize tiny offsets and intersample changes."""
    offsets=np.arange(-width,width+.01,.5)
    X=pos[:,None]+np.zeros((1,len(offsets)))
    Z=prior[:,None]+offsets[None,:]
    strength=np.asarray(metric(X,Z),float)
    # Normalize global signal to avoid indiscriminate attraction to noise.
    scale=max(np.percentile(strength,85),8.)
    unary=-np.minimum(strength/scale,2.6)+.24*(offsets[None,:]/max(width,.5))**2
    # Low-confidence gradients: rely more on the prior.
    unary+=np.maximum(0,1-strength/scale)*.18*np.abs(offsets[None,:])/max(width,.5)
    if anchor:
        unary[0]+=3*(offsets/max(width,.5))**2
        unary[-1]+=3*(offsets/max(width,.5))**2
    # Small step changes, preserve the smooth hand-guided global curve.
    transition=.18*np.abs(offsets[None,:]-offsets[:,None])+.17*(offsets[None,:]-offsets[:,None])**2
    prev=unary[0].copy(); parents=[]
    for row in unary[1:]:
        p=prev[:,None]+transition
        q=np.argmin(p,axis=0);parents.append(q)
        prev=row+p[q,np.arange(len(offsets))]
    ix=np.empty(len(pos),int);ix[-1]=np.argmin(prev)
    for i in range(len(pos)-2,-1,-1):ix[i]=parents[i][ix[i+1]]
    delta=offsets[ix]
    vals=prior+delta
    selected=strength[np.arange(len(pos)),ix]
    c=np.clip(confidence*(.35+.65*np.minimum(selected/max(scale,1.),1.)),0.,1.)
    if anchor: vals[0]=prior[0];vals[-1]=prior[-1]
    return vals,c,selected,delta

def xy_array(xs,ys):return np.c_[xs,ys]
def polygon_pair(up,lo,upc,loc):
    # Exclude repeated coincident endpoints; ordered clockwise or ccw.
    return np.r_[up,lo[-2:0:-1]],np.r_[upc,loc[-2:0:-1]]
def serialize(poly,c,info,**kw):
    return {'polygon':np.round(poly,3).tolist(),'sample_confidence':np.round(c,3).tolist(),
            'sample_count':len(poly),'observability':info,**kw}
def eye_part(s,controls,key):
    a=np.array(controls,float)
    xs=samples(a[0,0],a[-1,0])
    upper=PchipInterpolator(a[:,0],a[:,1])(xs)
    lower=PchipInterpolator(a[:,0],a[:,2])(xs)
    u,uc,us,ud=fit_curve(xs,upper,lambda x,y:s.ocular(x,y,True),1.5,.87)
    l,lc,ls,ld=fit_curve(xs,lower,lambda x,y:s.ocular(x,y,False),1.5,.94)
    # At near-coincident corners, collapse the sampled aperture naturally.
    mid=(u+l)/2; u=np.minimum(u,mid); l=np.maximum(l,mid)
    if key=='eye_R':
        # Native visible side partly hidden by diagonal silver strands.
        uc[xs<267]*=.57;lc[xs<250]*=.58
    # Dark rim on either side is not an independently observed eyeball edge.
    corner=(xs<xs[0]+3)|(xs>xs[-1]-3)
    uc[corner]*=.65;lc[corner]*=.65
    up=xy_array(xs,u);lo=xy_array(xs,l)
    p,c=polygon_pair(up,lo,uc,lc)
    return serialize(p,c,'Visible eyelid opening; eyeliner/lash outside margin excluded as far as resolvable; hair/reflection/shadow retained as lower-confidence',upper=np.round(up,3).tolist(),lower=np.round(lo,3).tolist(),upper_confidence=np.round(uc,3).tolist(),lower_confidence=np.round(lc,3).tolist(),corners=np.round([up[0],up[-1]],3).tolist(),prior_control_points=a.tolist(),native_edge_samples=int(len(us)+len(ls)),local_refined_points=int(np.count_nonzero(ud)+np.count_nonzero(ld)),edge_search_radius_px=1.5)

def clip_radial(s,eye,prior,pupil):
    # Manual ellipse scaffold with radial searches only at directly visible
    # samples; hidden upper arcs are not used as observations or score target.
    cx,cy,rx,ry=prior
    theta=np.arange(0,2*np.pi,.5/max(rx,ry))
    cs,ss=np.cos(theta),np.sin(theta)
    px,py=cx+rx*cs,cy+ry*ss
    nx,ny=cs/rx,ss/ry
    norm=np.hypot(nx,ny);nx/=norm;ny/=norm
    up=np.array(eye['upper']);lo=np.array(eye['lower'])
    yu=np.interp(px,up[:,0],up[:,1]);yl=np.interp(px,lo[:,0],lo[:,1])
    obs=(px>up[0,0]+1.5)&(px<up[-1,0]-1.5)&(py>yu+1.5)&(py<yl-1.5)
    # Upper iris passes underneath lash/eyelid. Pupil has catchlights.
    ds=np.arange(-1.25 if pupil else -2.0, (1.25 if pupil else 2.0)+.01,.25 if pupil else .5)
    X=px[:,None]+ds[None,:]*nx[:,None];Y=py[:,None]+ds[None,:]*ny[:,None]
    strength=s.radial(X,Y,nx[:,None],ny[:,None])
    scale=max(np.percentile(strength[obs],80),10.) if obs.any() else 10.
    # Select locally, then smooth angular shifts to reject individual hair /
    # specular noise peaks; retain prior on hidden sections.
    value=strength/scale-.34*np.square(ds[None,:]/max(abs(ds[0]),.5))
    ids=value.argmax(1)
    shift=ds[ids]
    shift[~obs]=0
    # smooth circular offsets on about 2-4 neighboring angles
    shift=gaussian_filter(shift,1.7,mode='wrap');shift[~obs]=0
    px+=nx*shift;py+=ny*shift
    ring=np.c_[px,py]
    # Ring -> visible x-monotonic upper/lower envelope (polygon line intersections).
    left=max(float(px.min()),float(up[0,0]));right=min(float(px.max()),float(up[-1,0]))
    xs=samples(left,right,.5)[1:-1]
    ua=[];la=[];uc=[];lc=[]
    for x in xs:
        a=ring; b=np.roll(ring,-1,axis=0); on=((a[:,0]<=x)&(b[:,0]>x))|((b[:,0]<=x)&(a[:,0]>x))
        vals=a[on,1]+(x-a[on,0])*(b[on,1]-a[on,1])/(b[on,0]-a[on,0])
        if len(vals)<2:continue
        eyu=np.interp(x,up[:,0],up[:,1]);eyl=np.interp(x,lo[:,0],lo[:,1])
        y0=max(vals.min(),eyu);y1=min(vals.max(),eyl)
        if y0>y1:continue
        ua.append([x,y0]);la.append([x,y1])
        # Clipped segments are measured eyelid edge, not visible iris-root arc.
        # Confidence falls at occlusion and specular/reflections.
        for yy,which,clipped in ((y0,uc,y0>vals.min()+.01),(y1,lc,y1<vals.max()-.01)):
            j=np.argmin((ring[:,0]-x)**2+(ring[:,1]-yy)**2)
            edge=np.minimum(1.,strength[j,ids[j]]/scale)
            c=(.65 if pupil else .86)*(.35+.65*edge)
            if clipped:c=.45
            if not obs[j]:c*=.6
            if pupil and yy<cy:c*=.65
            which.append(c)
    ua=np.array(ua);la=np.array(la);uc=np.array(uc);lc=np.array(lc)
    # x envelopes at min/max x need not coincide because sampled near tips.
    p=np.r_[ua,la[::-1]];c=np.r_[uc,lc[::-1]]
    return serialize(p,c,'Only the visible clipped region. Radial edges in native image refined where observable; scaffold under occluded lid is not measured; pupil specular highlights and dark upper liner introduce uncertainty',upper=np.round(ua,3).tolist(),lower=np.round(la,3).tolist(),manual_prior_ellipse=prior,angular_native_probe_count=int(obs.sum()),local_refined_points=int(np.count_nonzero(shift)),hidden_angular_samples_excluded=int((~obs).sum()),clipped_visible_only=True)

def forehead_part(s,controls):
    a=np.array(controls,float);ys=samples(a[0,0],a[-1,0])
    l=PchipInterpolator(a[:,0],a[:,1])(ys);r=PchipInterpolator(a[:,0],a[:,2])(ys)
    x0,c0,g0,d0=fit_curve(ys,l,lambda y,x:s.scalp(x,y,True),3.0,.68)
    x1,c1,g1,d1=fit_curve(ys,r,lambda y,x:s.scalp(x,y,False),3.0,.84)
    mid=(x0+x1)/2;x0=np.minimum(x0,mid);x1=np.maximum(x1,mid)
    # Apex and translucent overlaid strands on left: uncertain boundary.
    c0[ys<140]*=.56;c1[ys<138]*=.6;c0[ys>215]*=.75
    c0[ys>=286]*=.25;c1[ys>=286]*=.25
    le=xy_array(x0,ys);ri=xy_array(x1,ys)
    p=np.r_[le,ri[:0:-1]]
    c=np.r_[c0,c1[:0:-1]]
    return serialize(p,c,'Dominant visible skin/hair transition at forehead (single front view), left feathered semitransparent strands ambiguous; bottom cutoff y=288 is not hairline; true scalp roots unobserved',left_edge=np.round(le,3).tolist(),right_edge=np.round(ri,3).tolist(),left_confidence=np.round(c0,3).tolist(),right_confidence=np.round(c1,3).tolist(),prior_control_points=a.tolist(),native_edge_samples=int(len(g0)+len(g1)),local_refined_points=int(np.count_nonzero(d0)+np.count_nonzero(d1)),crop_bottom_y=288,edge_search_radius_px=3)

def overlay(source,parts,output):
    im=Image.open(source).convert('RGB').resize((750,750),Image.Resampling.LANCZOS)
    colors={'eye_R':'#00F3FF','eye_L':'#00F3FF','iris_R':'#F2D96D','iris_L':'#F2D96D','pupil_R':'#F77DF1','pupil_L':'#F77DF1','forehead':'#67E5C1'}
    a=im.resize((1500,1500),Image.Resampling.LANCZOS)
    d=ImageDraw.Draw(a)
    for key,part in parts.items():
        q=np.array(part['polygon'])*2
        cf=np.array(part['sample_confidence'])
        for i in range(len(q)):
            j=(i+1)%len(q)
            # Low-confidence parts drawn dotted, high-confidence continuous.
            if min(cf[i],cf[j])<.45 and i%6>=3:continue
            d.line([tuple(q[i]),tuple(q[j])],fill=colors[key],width=2)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    f=ImageFont.truetype(font,23)
    canvas=Image.new('RGB',(1500,1588),'#222629');canvas.paste(a,(0,0));dc=ImageDraw.Draw(canvas)
    dc.text((20,1510),'V13 native pixel-guided dense measurement | visible 2D contours only',font=f,fill='white')
    dc.text((20,1545),'Cyan: eyelid aperture | Yellow: visible iris | Magenta: pupil | Green: dominant forehead | Dashed: uncertain',font=ImageFont.truetype(font,20),fill='white')
    canvas.save(output)

def build(source,old,output):
    source=Path(source);old=json.loads(Path(old).read_text());out=Path(output);out.mkdir(parents=True,exist_ok=True)
    controls=manual();s=Sampler(source);parts={}
    for key in ('eye_R','eye_L'):parts[key]=eye_part(s,controls[key],key)
    for side in ('R','L'):
        for category in ('iris','pupil'):
            k=category+'_'+side;parts[k]=clip_radial(s,parts['eye_'+side],controls[k],category=='pupil')
    parts['forehead']=forehead_part(s,controls['forehead'])
    density={'eye_R':len(parts['eye_R']['polygon'])/len(old['reference_points']['left_eye']),
         'eye_L':len(parts['eye_L']['polygon'])/len(old['reference_points']['right_eye']),
         'forehead':len(parts['forehead']['polygon'])/len(old['reference_points']['forehead'])}
    r={'schema':'V13-reference-dense-visible-v1','reference_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'reference_size':[750,750],'native_size':[s.w,s.h],
       'baseline_alignment':old['baseline_alignment'],'parts':parts,'density_vs_v11_sparse':density,
       'density_notice':'Dense sample spacing <=0.5 in 750-coordinate image = about 1.024 native pixels; adjacent samples are correlated. This is increased sampling density, not a 10x optical precision claim. Local native-image contrast evaluation and bounded correction applied, not pure interpolation.',
       'coordinate_convention':'anatomical R=image-left, L=image-right; raw source pixels at 750x750; no per-part warp',
       'fit_started':False,'depth_estimated':False,'old_history_modified':False}
    assert r['reference_sha256']==old['reference_sha256']
    for k,v in density.items():assert v>=10,(k,v)
    for k,p in parts.items():assert len(p['polygon'])==len(p['sample_confidence'])
    (out/'target_dense.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
    overlay(source,parts,out/'target_dense_overlay.png')
    print(json.dumps({'counts':{k:len(p['polygon']) for k,p in parts.items()},'density':density,'fit_started':False,'edge_refined':{k:p['local_refined_points'] for k,p in parts.items()}},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('old');p.add_argument('output')
    a=p.parse_args();build(a.source,a.old,a.output)
