"""P388: derive registered reference files only from the dedicated input cells.
No face-image segmentation fallback, no synthesis of unseen hair."""
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw
N=("front","left45","left90","back","right90","right45")
def key_mask(im):
    a=np.asarray(im.convert("RGB"),dtype=np.int16)
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    return (r>=180)&(b>=180)&(g<=80)&(r-g>=90)&(b-g>=90)
def make_registered(hair,reference):
    # The new template requires matched normalized framing, not independent zoom.
    # Check background separation and absence of contact before any resampling.
    key=key_mask(hair); m=~key
    border=np.r_[key[0],key[-1],key[:,0],key[:,-1]]
    if not bool(border.all()):
        raise ValueError("hair-only image has non-key edge pixels; possible clipping or wrong background")
    if not .05<m.mean()<.85:
        raise ValueError("hair-only foreground fraction outside 5..85%")
    rgba=np.array(hair.convert("RGBA"));rgba[:,:,3]=m.astype(np.uint8)*255
    rgba[~m,:3]=0
    dst=Image.fromarray(rgba).resize(reference.size,Image.Resampling.LANCZOS)
    a=np.asarray(dst,dtype=float); b=np.asarray(reference.convert("RGB"),dtype=float)
    core=a[:,:,3]>245
    if core.sum()<100:raise ValueError("registered mask too small")
    dist=np.mean(np.abs(a[:,:,:3]-b),axis=2)
    good=float(np.mean(dist[core]<=48));median=float(np.median(dist[core]))
    # Reject mismatched framing / different color; this proxy cannot prove pose or identity.
    if good<.65 or median>40:
        raise ValueError("hair-only / original image registration color proxy failed: %.3f / %.2f"%(good,median))
    return dst,{"mask_fraction":float(m.mean()),"matching_color_fraction_proxy":good,"median_color_error_proxy":median,"native_hair_size":list(hair.size),"registered_size":list(reference.size)}
def make_adapter(im,base_boxes,cropdir,out):
    if im.width*1664!=im.height*1536:raise ValueError("extended canvas must have exact 1536:1664 aspect ratio")
    top=im.crop((0,0,im.width,round(im.height*1024/1664)))
    if top.width*2!=top.height*3:raise ValueError("legacy crop must have exact 3:2 aspect")
    root=out/"adapter";dest=root/"hair_only";dest.mkdir(parents=True,exist_ok=True)
    manifest={"version":1,"coordinate_space":"native_hair_crop","source":"dedicated_sheet_cells","views":{},"review_only":True}
    measurements={};errors=[];pics=[]
    for n in N:
        try:
            x0,y0,x1,y1=base_boxes["hair_"+n]
            box=(round(x0*top.width/1536),round(y0*top.height/1024),round(x1*top.width/1536),round(y1*top.height/1024))
            ref=top.crop(box)
            src=Image.open(cropdir/("H_"+n+".png"))
            rgba,record=make_registered(src,ref)
            rgba.save(dest/(n+".png"))
            manifest["views"][n]={"image":n+".png","parts":{}}
            measurements[n]=record
            overlay=ref.copy();t=Image.new("RGBA",ref.size,(30,230,100,0))
            t.putalpha(rgba.getchannel("A").point(lambda x:x//3));overlay.paste(t,mask=t.getchannel("A"))
            pics.append((n,ref,overlay))
        except Exception as e:
            errors.append(n+": "+str(e))
    report={"measurements":measurements,"errors":errors,"all_six_registered":len(measurements)==6,"parts_registered":False,"semantic_checks":"UNVERIFIED","releaseApproved":False}
    (out/"adapter_report.json").write_text(json.dumps(report,indent=2))
    canvas=Image.new("RGB",(360*3,260*2),(30,30,35));d=ImageDraw.Draw(canvas)
    for i,n in enumerate(N):
        x=i%3*360;y=i//3*260;d.text((x+8,y+8),n,fill="white")
        rec=next((p for p in pics if p[0]==n),None)
        if rec:
            for j,img in enumerate(rec[1:]):
                p=img.copy();p.thumbnail((168,225));canvas.paste(p,(x+5+j*178,y+25))
        else:d.text((x+8,y+45),"REGISTRATION FAIL",fill="red")
    canvas.save(out/"adapter_registration_review.jpg",quality=94)
    if errors:raise ValueError("; ".join(errors))
    top.save(root/"face_sheet.png")
    (dest/"manifest.json").write_text(json.dumps(manifest,indent=2))
    return root/"face_sheet.png",report
def self_test():
    # A synthetic geometry-free fixture only checks transport and key handling.
    ref=Image.new("RGB",(180,236),(30,30,32));d=ImageDraw.Draw(ref);d.ellipse((35,20,145,145),fill=(160,157,153))
    src=Image.new("RGB",ref.size,(255,0,255));d=ImageDraw.Draw(src);d.ellipse((35,20,145,145),fill=(160,157,153))
    rgba,rec=make_registered(src,ref)
    assert rgba.mode=="RGBA" and rgba.getpixel((0,0))[3]==0 and rgba.getpixel((90,70))[3]==255
    assert rec["matching_color_fraction_proxy"]>.99
    d.rectangle((0,0,15,15),fill=(160,157,153))
    try:make_registered(src,ref)
    except ValueError:pass
    else:raise AssertionError("edge contact accepted")
if __name__=="__main__":self_test()
