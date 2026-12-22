"""Common image/measurement evidence. No guessed semantic identity is approved.
Run with registered reference file, explicit crop definitions, source digest."""
import argparse, hashlib, json, re, subprocess, tempfile, math
from pathlib import Path
from PIL import Image,ImageOps,ImageFilter
import numpy as np
from scipy import ndimage as ndi

def analyze(path,config,output):
    b=path.read_bytes()
    if config.get('sha256')!=hashlib.sha256(b).hexdigest():raise ValueError('reference digest mismatch')
    im=Image.open(path).convert('RGB');w,h=im.size
    out={'assetId':config['assetId'],'domain':config['domain'],'sourceSha256':config['sha256'],'imageSize':[w,h],'views':{},'dimensionCandidates':[],'reviewRequired':True,'autoApprove':False}
    output.mkdir(parents=True,exist_ok=True)
    for name,box in config.get('views',{}).items():
        l,t,r,d=box
        if not(0<=l<r<=w and 0<=t<d<=h):raise ValueError('bad ROI')
        crop=im.crop(box);a=np.asarray(crop,dtype=np.float32)
        border=np.concatenate([a[:2].reshape(-1,3),a[-2:].reshape(-1,3),a[:,:2].reshape(-1,3),a[:,-2:].reshape(-1,3)])
        bg=np.median(border,axis=0);dist=np.linalg.norm(a-bg,axis=2)
        threshold=float(np.clip(np.quantile(np.linalg.norm(border-bg,axis=1),.55)*2.5+8,13,42))
        fg=ndi.binary_closing(dist>threshold,iterations=1);labels,n=ndi.label(fg);counts=np.bincount(labels.ravel());counts[0]=0
        components=[]
        for cid in np.argsort(counts)[::-1][:24]:
            if counts[cid]<max(20,fg.size*.001):continue
            yy,xx=np.where(labels==cid);rgb=np.median(a[labels==cid],axis=0).astype(int)
            components.append({'regionPx':[int(xx.min()+l),int(yy.min()+t),int(xx.max()+1+l),int(yy.max()+1+t)],'pixels':int(counts[cid]),'medianSrgb':rgb.tolist(),'semanticId':None})
        yy,xx=np.where(fg)
        if len(xx)==0:raise ValueError('foreground missing')
        Image.fromarray((fg*255).astype(np.uint8)).save(output/(name+'_mask.png'))
        out['views'][name]={'sourceRegionPx':box,'foregroundBoundsPx':[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],'components':components,'method':'border-color threshold + connected components','metricScaleVerified':False}
    # OCR on declared dimension-label regions; no inferred unit or axes.
    for name,box in config.get('dimensionRegions',{}).items():
        l,t,r,d=box
        if not(0<=l<r<=w and 0<=t<d<=h):raise ValueError('invalid OCR ROI')
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'ocr.png';crop=ImageOps.grayscale(im.crop(box));crop.resize((crop.width*3,crop.height*3)).save(f)
            s=subprocess.run(['tesseract',str(f),'stdout','-l','eng','--psm','6','tsv'],capture_output=True,text=True,check=True,timeout=30).stdout
        lines=s.splitlines(); tokens=[row.split('\t')[-1] for row in lines[1:] if len(row.split('\t'))>=12 and row.split('\t')[-1].strip()]
        value=' '.join(tokens); found=[]
        for m in re.finditer(r'(?<![\d.])(\d+(?:\.\d+)?)\s*(mm|cm|m)\b',value,re.I):
            factor={'m':1,'cm':.01,'mm':.001}[m[2].lower()];n=float(m[1])*factor
            if 0<n<100000:found.append(n)
        out['dimensionCandidates'].append({'regionId':name,'sourceRegionPx':box,'ocrText':value,'meters':found,'axisUnverified':True})
    out['limitations']=['image components are not semantic parts','OCR values require axis and unit review','occluded geometry not observed']
    (output/'recognition.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('image',type=Path);p.add_argument('config',type=Path);p.add_argument('output',type=Path);a=p.parse_args();analyze(a.image,json.loads(a.config.read_text()),a.output)
