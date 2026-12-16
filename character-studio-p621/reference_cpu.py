"""Offline CPU reference diagnostics. No hosted inference or API keys."""
from pathlib import Path
import sys,json
import cv2
import numpy as np
from PIL import Image
p,q=map(Path,sys.argv[1:]);q.mkdir(parents=True,exist_ok=True)
report={}
for view in ('front','left','right','rear'):
    rgb=np.asarray(Image.open(p/(view+'-reference.png')).convert('RGB'))
    h,w=rgb.shape[:2]
    src=p/(view+'.hair-mask')
    if src.exists():
        mask=np.asarray(Image.open(src).convert('L').resize((w,h),Image.Resampling.NEAREST))>127
        provenance='registered hair mask'
    else:
        mask=np.asarray(Image.open(p/(view+'-reference.png')).convert('RGBA'))[:,:,3]>127
        provenance='foreground only; not semantic hair'
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0);gy=cv2.Sobel(gray,cv2.CV_32F,0,1)
    a=cv2.GaussianBlur(gx*gx,(0,0),3);b=cv2.GaussianBlur(gx*gy,(0,0),3);c=cv2.GaussianBlur(gy*gy,(0,0),3)
    angle=(.5*np.arctan2(2*b,a-c)+np.pi/2)%np.pi
    coherence=np.sqrt((a-c)**2+4*b*b)/(a+c+1e-6)
    hsv=np.zeros((h,w,3),np.uint8);hsv[:,:,0]=(angle/np.pi*179).astype(np.uint8);hsv[:,:,1]=(coherence*255).clip(0,255).astype(np.uint8);hsv[:,:,2]=mask.astype(np.uint8)*255
    cv2.imwrite(str(q/(view+'-flow.png')),cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR))
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    report[view]={'mask_source':provenance,'coverage':float(mask.mean()),'components':int(n-1),'largest_component_pixels':int(stats[1:,4].max()) if n>1 else 0,'mean_flow_coherence':float(coherence[mask].mean()) if mask.any() else 0}
(q/'reference-diagnostics.json').write_text(json.dumps({'method':'OpenCV structure tensor; diagnostic only, not semantic strands','views':report},indent=2))
