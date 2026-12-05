"""Fail-closed artifact validation after the actual Blender process exits zero."""
from pathlib import Path
import json, struct, hashlib
from PIL import Image, ImageOps, ImageDraw
O=Path("work/p320"); audit=O/"audit.json"
a=json.loads(audit.read_text())
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def nonempty(p):
    require(p.is_file() and p.stat().st_size>0,"missing or empty: "+str(p))
def save():
    audit.write_text(json.dumps(a,indent=2),encoding="utf-8")
try:
    stages=["input","split","six_view_input","head_geometry","outline_refinement","texture_projection","trial_morphs","blender_render","blend_save","glb_export"]
    require(all(a["stages"].get(s)=="done" for s in stages),"required stage skipped or incomplete")
    require(a.get("blender_version") and a.get("vertices",0)>0,"missing actual Blender evidence")
    require(len(a["cells"])==34,"missing split cells")
    require(a["review_only"]==any(min(c["native_size"])<512 for c in a["cells"].values()),"incorrect native resolution flag")
    for n in a["cells"]:
        for sub in ("native","split"):
            p=O/sub/(n+".png"); nonempty(p)
            with Image.open(p) as im:
                expected=(1024,1024) if sub=="split" else tuple(a["cells"][n]["native_size"])
                require(im.size==expected,"invalid cell dimensions "+n)
                im.verify()
    require(a.get("vertices",0)>=30000,"dense head vertex count below target")
    require(sum(a["outline_refinement"]["after"])<=sum(a["outline_refinement"]["before"])+1e-7,"outline error regressed")
    p=O/"textures"/"skin_2048.png"; nonempty(p)
    with Image.open(p) as im:
        require(im.size==(2048,2048),"invalid Blender texture size")
        im.verify()
    morphs=["joy","anger","sadness","fun","A","I","U","E","O"]
    require(set(a["morphs"])==set(morphs) and all(v["changed_vertices"]>20 for v in a["morphs"].values()),"missing or unchanged trial morph")
    names=["neutral_"+n for n in ["front","left45","left90","back","right90","right45"]]+["morph_"+n for n in morphs]
    panel=Image.new("RGB",(5*320,3*348),(25,25,25)); d=ImageDraw.Draw(panel)
    for i,n in enumerate(names):
        p=O/"renders"/(n+".jpg"); nonempty(p)
        with Image.open(p) as im:
            require(im.format=="JPEG","invalid Blender render "+n)
            x=i%5*320; y=i//5*348
            panel.paste(ImageOps.contain(im.convert("RGB"),(320,320)),(x,y))
            d.text((x+8,y+325),n,fill="white")
    panel.save(O/"blender_review.jpg",quality=92)
    required=["split_review.jpg","blender_review.jpg","INCOMPLETE.glb","INCOMPLETE.blend","audit.json"]
    for n in required: nonempty(O/n)
    for n in required[:2]:
        with Image.open(O/n) as im:
            require(im.format=="JPEG","invalid review JPG")
            im.verify()
    with (O/"INCOMPLETE.blend").open("rb") as f:
        require(f.read(7)==b"BLENDER","invalid BLEND header")
    blob=(O/"INCOMPLETE.glb").read_bytes()
    magic,ver,total=struct.unpack_from("<4sII",blob)
    require(magic==b"glTF" and ver==2 and total==len(blob),"invalid GLB header")
    size,typ=struct.unpack_from("<I4s",blob,12)
    require(typ==b"JSON" and 20+size<=len(blob),"invalid GLB JSON chunk")
    gltf=json.loads(blob[20:20+size])
    found=set()
    for mesh in gltf.get("meshes",[]):
        keys=mesh.get("extras",{}).get("targetNames",[])
        for prim in mesh.get("primitives",[]):
            if len(prim.get("targets",[]))==len(keys):
                found.update(keys)
    require(set(morphs)<=found,"GLB missing exported shape keys")
    nonempty(O/"run.log")
    a["artifacts"]={n:{"bytes":(O/n).stat().st_size,"sha256":hashlib.sha256((O/n).read_bytes()).hexdigest()} for n in required if n!="audit.json"}
    a["stages"]["artifact_gate"]="done"
    require(bool(gltf.get("textures")) and bool(gltf.get("images")),"GLB texture not exported")
    a["status"]="success"
    a["quality_pass"]=False
    save()
    print("P320 experiment success; quality NOT approved")
except Exception as exc:
    a["status"]="failure"; a["error"]=str(exc); save(); raise
