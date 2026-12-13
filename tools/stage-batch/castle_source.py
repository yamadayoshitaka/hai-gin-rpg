import sys,json,zipfile,io,hashlib
from pathlib import Path
from PIL import Image
src,out=map(Path,sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
rows=[]
with zipfile.ZipFile(src) as z:
    if z.testzip():raise ValueError("Corrupt castle archive")
    for name in z.namelist():
        if Path(name).suffix.lower() not in (".png",".jpg",".jpeg"):continue
        data=z.read(name)
        with Image.open(io.BytesIO(data)) as raw:
            im=raw.convert("RGB")
        w,h=im.size
        if min(w,h)<512:raise ValueError("Insufficient sheet resolution: "+name)
        key=f"sheet-{len(rows)+1}"
        im.save(out/(key+".png"))
        scale=4096/max(w,h)
        im.resize((round(w*scale),round(h*scale)),Image.Resampling.LANCZOS).save(out/(key+"-4k.jpg"),quality=95)
        regions=[]
        # Identify the two layouts by their visual composition, not ZIP order.
        # First sheet has a cutaway across the central 74 percent.
        # Second sheet has a central exterior and narrow side panels.
        regionspec={"central_design":(.205,0,.81,.65),"left_details":(0,0,.20,.65),"right_details":(.82,0,1,.65),"lower_details":(0,.80,1,1)}
        for label,rect in regionspec.items():
            crop=im.crop(tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(rect)))
            dest=out/(key+"-"+label+".png");crop.save(dest)
            regions.append({"file":dest.name,"native_size":list(crop.size),"status":"manual_review_required","texture_eligible":False})
        rows.append({"regions":regions,"source":name,"native_size":[w,h],"sha256":hashlib.sha256(data).hexdigest(),"reference":key+".png","enhanced":key+"-4k.jpg","usage":"concept_only","camera_aligned":False})
if len(rows)<2:raise ValueError("Expected two castle concept sheets")
(out/"source-audit.json").write_text(json.dumps(rows,indent=2))
