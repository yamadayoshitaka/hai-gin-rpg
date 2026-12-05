"""Normalize the actual sheet crops for the existing 512px experimental Blender geometry.
No content approval, no extra generation, no mirrored inputs."""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from scipy import ndimage as ndi
from p320_split_sheet import main as split,sha,VIEWS,ANGLES,POSES,VOWELS
from p314_hull_math import mask as segment
from p305_adaptive_references import detect,pose
def main(src,out):
    cuts=out/'cuts';a=split(src,cuts);ref=out/'refs';ref.mkdir()
    m={'schema':'P320','source_sha256':sha(src),'native_resolution_gate':a['native_resolution_gate'],'candidate_only':True,'cells':{},'pose_targets':{},'limitations':['declared angles not calibrated','source sheet cells are small','expressions not approved','fun panel actually depicts surprise-like open mouth']}
    def save():(ref/'manifest.json').write_text(json.dumps(m,indent=2))
    for name in ['bald_'+v for v in VIEWS]+['hair_'+v for v in VIEWS]+POSES+VOWELS:
        crop=Image.open(cuts/(name+'_native.png')).convert('RGB')
        px=np.asarray(crop);bg=tuple(int(x) for x in np.median(np.concatenate([px[:,0],px[:,-1]]),axis=0))
        p=ImageOps.contain(crop,(482,482),Image.Resampling.LANCZOS);canvas=Image.new('RGB',(512,512),bg);canvas.paste(p,((512-p.width)//2,(512-p.height)//2))
        path=ref/(name+'.png');canvas.save(path)
        pts=detect(canvas);info=pose(pts)
        e={'path':path.name,'sha256':sha(path),'native_size':a['cells'][name]['native_size'],'pose_proxy':info,'identity_verified':False,'camera_calibrated':False}
        if isinstance(pts,np.ndarray):
            lp=ref/(name+'_landmarks.json');lp.write_text(json.dumps({'points':pts.tolist(),'image_sha256':sha(path)}));e['landmarks_path']=lp.name
        if name.startswith(('hair_','bald_')):
            e['angle_deg']=ANGLES[VIEWS.index(name.split('_',1)[1])]
            mask=segment(np.asarray(canvas));yy,xx=np.nonzero(mask);top=int(yy.min());bottom=int(yy.max())
            band=mask[top+18:min(bottom,top+100)];bx=np.where(band)[1];cx=float(np.median(bx)) if len(bx) else float(np.median(xx))
            # Hair-and-bald sheet rows use different framing. Normalize by face height where detectable; rear uses median peer scale below.
            e['calibration']={'cx':cx,'top':float(top),'pixels_per_unit':1.,'neck_cut':-float(bottom-top)*.77,'estimated':True}
            mp=ref/(name+'_mask.png');Image.fromarray(mask.astype(np.uint8)*255).save(mp)
            e['mask_path']=mp.name;e['mask_sha256']=sha(mp)
            m['cells'][name]=e
        else:m['pose_targets'][name]=e
        save()
    # Same reference unit for the two rows, based on face height where available.
    heights=[e['pose_proxy']['face_height_px'] for n,e in m['cells'].items() if n.startswith('bald_') and e['pose_proxy'] and n in ('bald_front','bald_oblique_left','bald_oblique_right')]
    common=float(np.median(heights)) if heights else 225.
    for kind in ('bald','hair'):
        entries=[e for n,e in m['cells'].items() if n.startswith(kind+'_')]
        ratios=[float(np.clip(e['pose_proxy']['face_height_px']/max(common,1),.5,2)) for e in entries if e['pose_proxy'] and e['angle_deg'] in (0,45,315)]
        ratio=float(np.median(ratios)) if ratios else 1.
        for e in entries:
            factor=float(np.clip(e['pose_proxy']['face_height_px']/max(common,1),.5,2)) if e['pose_proxy'] and e['angle_deg'] in (0,45,315) else ratio
            e['calibration']['pixels_per_unit']=factor
            e['calibration']['neck_cut']/=factor
    save()
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
