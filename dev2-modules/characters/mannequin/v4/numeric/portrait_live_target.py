"""Per-image V13 viewer intake. Never uses 12842 coordinates or infers hidden depth."""
import hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps, ImageDraw
from scipy.ndimage import gaussian_filter, label, binary_closing
from portrait_projection_v11 import Projector
from portrait_measure_v13 import KEYS

MAX_SIDE=3072
Image.MAX_IMAGE_PIXELS=24_000_000
EYES={'eye_R':[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7],
      'eye_L':[362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382]}
IRIS={'R':[468,469,470,471,472],'L':[473,474,475,476,477]}
def normalize(source,dst):
    with Image.open(source) as im:
        if im.format not in ('JPEG','PNG','WEBP'):raise ValueError('JPEG / PNG / WebP のみ対応')
        if im.width*im.height>24_000_000 or min(im.size)<128:raise ValueError('画像寸法が範囲外')
        im=ImageOps.exif_transpose(im).convert('RGB')
        w,h=im.size;side=max(w,h)
        if side>MAX_SIDE:
            f=MAX_SIDE/side;im=im.resize((round(w*f),round(h*f)),Image.Resampling.LANCZOS)
        n=max(im.size);square=Image.new('RGB',(n,n),(32,35,42))
        square.paste(im,((n-im.width)//2,(n-im.height)//2));square.save(dst)
    return {'source_size':[w,h],'square_size':n,'source_sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),
            'normalized_sha256':hashlib.sha256(Path(dst).read_bytes()).hexdigest(),'registration':'uniform letterbox, no aspect distortion'}

def detect_landmarks(image,model=None):
    try:import mediapipe as mp
    except ImportError as e:raise RuntimeError('自動採寸には MediaPipe が必要です。手動輪郭入力も使用できます。') from e
    rgb=np.asarray(Image.open(image).convert('RGB'))
    if model:
        from mediapipe.tasks.python import BaseOptions, vision
        options=vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.IMAGE,num_faces=2,min_face_detection_confidence=.65)
        with vision.FaceLandmarker.create_from_options(options) as detector:
            landmarks=detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb)).face_landmarks
    elif hasattr(mp,'solutions'):
        with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=2,refine_landmarks=True,min_detection_confidence=.65) as detector:
            result=detector.process(rgb)
            landmarks=[x.landmark for x in (result.multi_face_landmarks or [])]
    else:raise RuntimeError('MediaPipe task model を --face-model で指定してください。')
    if len(landmarks)!=1 or len(landmarks[0])<478:raise ValueError('正面の顔1人・虹彩検出が必要です。手動輪郭入力も使用できます。')
    p=np.array([(v.x*750,v.y*750) for v in landmarks[0]],float)
    if not np.isfinite(p).all():raise ValueError('無効な顔ランドマーク')
    return p

def ellipse(center,rx,ry,n=48):
    th=np.linspace(0,2*np.pi,n,endpoint=False)
    return np.c_[center[0]+rx*np.cos(th),center[1]+ry*np.sin(th)]
def mask750(poly):
    im=Image.new('1',(750,750));ImageDraw.Draw(im).polygon([tuple(p) for p in poly],fill=1)
    return np.asarray(im).copy()
def auto_trace(image,model=None):
    p=detect_landmarks(image,model)
    rgb=np.asarray(Image.open(image).convert('RGB').resize((750,750)),float)
    gray=gaussian_filter(rgb@np.array([.2126,.7152,.0722]),.8)
    result={};notes={}
    for name,idx in EYES.items():
        pts=p[idx];result[name]=pts.tolist();notes[name]='MediaPipe 可視開口推定・要確認'
        side=name[-1];center=p[IRIS[side][0]];r=p[IRIS[side][1:]]
        rx=max(1.2,np.ptp(r[:,0])/2);ry=max(1.2,np.ptp(r[:,1])/2)
        result['iris_'+side]=ellipse(center,rx,ry).tolist()
        notes['iris_'+side]='MediaPipe 虹彩推定・開口でクリップ'
        region=mask750(result['iris_'+side])&mask750(pts)
        yy,xx=np.where(region)
        if len(xx)<10:raise ValueError('虹彩の観測範囲が不足')
        # Local dark-pixel estimate. Specular reflection and shadow can mislead;
        # never assert a true pupil boundary without review.
        cutoff=np.quantile(gray[yy,xx],.27)
        good=gray[yy,xx]<=cutoff;cx=float(np.median(xx[good]));cy=float(np.median(yy[good]))
        cx=float(np.clip(cx,center[0]-rx*.3,center[0]+rx*.3));cy=float(np.clip(cy,center[1]-ry*.3,center[1]+ry*.3))
        pr=float(np.clip(math.sqrt(good.sum()/np.pi),min(rx,ry)*.20,min(rx,ry)*.60))
        result['pupil_'+side]=ellipse([cx,cy],pr,pr).tolist()
        notes['pupil_'+side]='画像内暗部の近似・反射/陰影の影響あり・要確認'
    # Local skin color estimated from the detected nose/cheek area. No fixed
    # character coordinates or guessed hidden hairline. If insufficient, require drawing.
    a=np.mean(p[EYES['eye_R']],axis=0);b=np.mean(p[EYES['eye_L']],axis=0);ipd=float(np.linalg.norm(b-a))
    if ipd<20 or ipd>400:raise ValueError('顔サイズが範囲外')
    top=float(p[10,1]);bottom=float(min(p[107,1],p[336,1],(a[1]+b[1])/2-.15*ipd))
    x0=int(max(0,min(p[127,0],p[356,0],a[0]-.35*ipd)));x1=int(min(750,max(p[127,0],p[356,0],b[0]+.35*ipd)))
    y0=int(max(0,top));y1=int(min(750,bottom))
    if y1-y0>=8 and x1-x0>=12:
        # Chroma-normalized colors sampled from actual user image. Low saturation
        # or matching hair color may be ambiguous; UI demands review.
        samples=[]
        for i in (50,280,101,330,4,5):
            x,y=np.round(p[i]).astype(int)
            if 3<x<747 and 3<y<747:samples.extend(rgb[y-3:y+4,x-3:x+4].reshape(-1,3))
        if samples:
            s=np.array(samples);ch=lambda z:z/np.maximum(z.sum(axis=-1,keepdims=True),1)
            median=np.median(ch(s),axis=0);delta=np.linalg.norm(ch(rgb[y0:y1,x0:x1])-median,axis=-1)
            threshold=float(np.clip(np.quantile(np.linalg.norm(ch(s)-median,axis=-1),.90)*2.2,.035,.11))
            local=binary_closing(delta<threshold,iterations=2)
            lab,n=label(local)
            if n:
                counts=np.bincount(lab.ravel());counts[0]=0;local=lab==counts.argmax()
                rows=np.where(local.any(axis=1))[0]
                if len(rows)>=6:
                    rows=rows[::max(1,int(np.ceil(len(rows)/70)))]
                    curves=[(y,np.where(local[y])[0]) for y in rows]
                    left=[[int(v[0]+x0),int(y+y0)] for y,v in curves];right=[[int(v[-1]+x0),int(y+y0)] for y,v in curves[::-1]]
                    result['forehead']=left+right;notes['forehead']='肌色差の可視額推定（毛根・遮蔽未観測）・必ず輪郭確認'
    if 'forehead' not in result:notes['forehead']='露出額境界を自動検出できません。手動入力が必要です。'
    # Limit coordinate extent safely; individual missed parts can be redrawn.
    result={k:np.clip(np.array(v),0,749.999).tolist() for k,v in result.items()}
    return {'polygons':result,'notes':notes,'method':'mediapipe + local image pixels; provisional'}

def polygon_points(value,name):
    p=np.asarray(value,float)
    if p.ndim!=2 or p.shape[1]!=2 or not 3<=len(p)<=256 or not np.isfinite(p).all() or np.any(p<0) or np.any(p>750):
        raise ValueError(f'{name}: 3〜256点、画像内の有限座標が必要です')
    z=np.roll(p,-1,axis=0);area=abs(np.sum(p[:,0]*z[:,1]-p[:,1]*z[:,0]))*.5
    if area<2 or area>400000:raise ValueError(f'{name}: 輪郭の面積が不正です')
    return p
def dense(p,step=.5):
    q=np.roll(p,-1,axis=0);parts=[]
    for a,b in zip(p,q):
        n=max(1,int(np.ceil(np.linalg.norm(b-a)/step)))
        parts.extend(a+(b-a)*np.arange(n)[:,None]/n)
    return np.asarray(parts)
def eyes_center(p):return (p.min(0)+p.max(0))/2
def alignment(projector,polygons):
    model=[]
    for s in 'RL':
        names=[n for n in projector.names if n=='ContinuousBody' or n=='Eyeball_'+s or n.startswith('Eyelash') or n.startswith('Lash')]
        yy,xx=np.where(projector.eye_mask(projector.raster(select=names),s))
        if len(xx)<10:raise ValueError('共通マネキンの眼開口を投影できません')
        model.append(np.array([(xx.min()+xx.max()+1)/2,(yy.min()+yy.max()+1)/2]))
    ref=[eyes_center(polygons['eye_'+s]) for s in 'RL']
    d=model[1]-model[0];e=ref[1]-ref[0]
    if e[0]<=0 or abs(math.atan2(e[1],e[0]))>math.radians(25):raise ValueError('左右眼を確認してください（正面、傾き25度以内）')
    scale=np.linalg.norm(e)/np.linalg.norm(d)
    if not .08<=scale<=2.5:raise ValueError('顔サイズが正面投影の適応範囲外')
    angle=math.atan2(e[1],e[0])-math.atan2(d[1],d[0])
    A=scale*np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
    T=np.mean(ref,axis=0)-A@np.mean(model,axis=0)
    return A,T,ref

def build_target(source,reference,polygons,meta,output,method='user-confirmed trace'):
    if set(polygons)!=set(KEYS):raise ValueError('7部位すべての輪郭を入力・確認してください')
    p={k:polygon_points(polygons[k],k) for k in KEYS}
    for s in 'RL':
        outer=mask750(p['eye_'+s]);iris=mask750(p['iris_'+s]);pupil=mask750(p['pupil_'+s])
        if (outer&iris).sum()<4 or (outer&pupil&iris).sum()<2:raise ValueError(f'{s}: 虹彩・瞳孔が眼開口と重なりません')
    A,T,eyes=alignment(Projector(source,768),p)
    ipd=float(np.linalg.norm(eyes[1]-eyes[0]));mid=np.mean(eyes,axis=0);f=p['forehead']
    if f[:,1].mean()>=mid[1]:raise ValueError('額の位置を確認してください')
    # Broad fixed target ROI, independent of candidate score. Preserve outside
    # false-positive exposure within the observed rectangle.
    mn=np.maximum(0,np.minimum(f.min(0),[mid[0]-ipd*1.05,mid[1]-ipd*1.15]))
    mx=np.minimum(750,np.maximum(f.max(0),[mid[0]+ipd*1.05,mid[1]-ipd*.13]))
    roi=np.array([mn,[mx[0],mn[1]],mx,[mn[0],mx[1]]])
    parts={}
    for k,v in p.items():
        q=dense(v);parts[k]={'polygon':q.tolist(),'sample_count':len(q),'observability':('automatic unreviewed visible 2D estimate; resampled, not independent optical observations' if method.startswith('automatic') else 'reviewed visible 2D contour; resampled, not independent optical observations'),'input_points':len(v)}
    out={'schema':'V13-viewer-visible-v1','reference_sha256':meta['source_sha256'],'normalized_sha256':meta['normalized_sha256'],
         'reference_size':[750,750],'native_size':[meta['square_size']]*2,'baseline_alignment':{'matrix':A.tolist(),'translation':T.tolist(),'method':'uniform two-eye similarity'},
         'forehead_roi':roi.tolist(),'parts':parts,'trace_method':method,'fit_started':False,'depth_estimated':False}
    Path(output).write_text(json.dumps(out,ensure_ascii=False,indent=2));return out
