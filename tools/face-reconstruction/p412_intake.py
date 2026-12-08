"""P412 native 6x6 Lucia intake; geometry and texture evidence are independent."""
import argparse, hashlib, json, shutil
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

X = [(3,255),(261,511),(517,766),(772,1020),(1026,1276),(1282,1533)]
Y = [(3,261),(267,511),(517,777),(783,1008),(1014,1251),(1257,1504)]
V = ['front','left_facing','right_facing','back','top','underside']
ROWS = [[p+'_'+v for v in V] for p in ('hair_head','bald','groom')] + [
 ['expression_'+v for v in ('neutral','joy','anger','sad','surprise','closed')],
 ['viseme_'+v for v in ('A_candidate','I_candidate','U_candidate','E_candidate','O_candidate','closed')],
 ['detail_'+v for v in ('eyes','nose','lips','ears','brow_lashes','ribbon')]]
EXPECTED = '16e31309846c5ef111e1e5e5b4e82db16be3e6ba02f11afccdd48acd6d14f5d1'

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--out',type=Path,default=Path('work/p412'));a=p.parse_args()
    src=a.source;out=a.out;native=out/'native';native.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(src.read_bytes()).hexdigest()
    if digest!=EXPECTED:raise ValueError('Unregistered source; validate layout and identity before use')
    im=Image.open(src).convert('RGB');assert im.size==(1536,1507)
    shutil.copyfile(src,out/'source.webp')
    face=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml');assert not face.empty()
    review=Image.new('RGB',(6*260,6*285),(35,35,38));draw=ImageDraw.Draw(review)
    report={'revision':'P412','source_sha256':digest,'source_size':list(im.size),'cells':{},'review_only':True,'releaseApproved':False,'blender_executed':False,'missing_independent_observations':['left45','right45','side_open_mouth','oral_internal','fun_expression'],'texture_policy':'native detail is not certified by resampling; targeted regeneration only if required','legacy_p410_compatible':False}
    for i,row in enumerate(ROWS):
        for j,name in enumerate(row):
            box=(X[j][0],Y[i][0],X[j][1],Y[i][1]);crop=im.crop(box);crop.save(native/(name+'.png'))
            rgb=np.asarray(crop);gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
            border=np.concatenate((rgb[:,:3].reshape(-1,3),rgb[:,-3:].reshape(-1,3)))
            delta=np.linalg.norm(rgb.astype(float)-np.median(border,axis=0),axis=2)
            mask=delta>22
            required=(j==0 and i<2) or i in (3,4)
            found=[]
            if required:
                found=[list(map(int,b)) for b in face.detectMultiScale(gray,scaleFactor=1.05,minNeighbors=3,minSize=(35,35))] if gray.size else []
                if not found:
                    big=cv2.resize(gray,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
                    found=[[round(int(q)/2) for q in b] for b in face.detectMultiScale(big,1.05,3,minSize=(70,70))]
            content=bool(gray.std()>5 and mask.mean()>.01)
            report['cells'][name]={'box':box,'native_size':crop.size,'foreground_proxy':float(mask.mean()),'native_laplacian_variance':float(cv2.Laplacian(gray,cv2.CV_64F).var()),'frontal_detection_required':required,'face_boxes':found,'shape_trial_candidate':content and (bool(found) if required else True),'dense_landmarks_validated':False,'texture_native_detail_validated':False}
            thumb=ImageOps.contain(crop,(250,250));x=j*260;y=i*285;review.paste(thumb,(x+(260-thumb.width)//2,y));draw.text((x+4,y+252),name,fill='white');draw.text((x+4,y+267),str(crop.size),fill='white')
    checks=list(report['cells'].values());required=[c for c in checks if c['frontal_detection_required']]
    report['frontal_detection']={'detected':sum(bool(c['face_boxes']) for c in required),'expected':len(required)}
    report['shape_trial_candidate']=all(c['shape_trial_candidate'] for c in checks)
    report['status']='intake_complete' if report['shape_trial_candidate'] else 'intake_needs_review'
    review.save(out/'split_review.jpg',quality=94);(out/'audit.json').write_text(json.dumps(report,indent=2))
    requests=[{"id":v,"reason":"missing independent observation","role":"geometry_or_action","reference_sha256":digest} for v in report["missing_independent_observations"]]
    (out/"image_requests.json").write_text(json.dumps({"character":"lucia","source_sha256":digest,"reuse_existing":True,"requests":requests,"texture_requests_deferred_until_quality_test":True,"provider":"chatgpt_images","api_calls":0},indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='cells'},indent=2))
    if not report['shape_trial_candidate']:raise SystemExit(2)
if __name__=='__main__':main()
