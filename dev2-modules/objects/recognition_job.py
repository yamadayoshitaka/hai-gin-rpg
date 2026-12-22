"""Registered images -> evidence/part volume candidates -> animated preview; no approval."""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
VIEWS = ("front", "right", "back", "left")
ALL_VIEWS = (*VIEWS, "top", "bottom")
ROLES = (*ALL_VIEWS, "sheet", "floorplan", "section", "interior", "detail", "face", "motion")
DOMAINS = ("object", "building", "person")

def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8")

def ident(v):
    if not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",v):
        raise ValueError("invalid ID")
    return v

def vec(v, n=3, positive=False):
    if not isinstance(v,list) or len(v)!=n or any(type(x) not in (int,float) or not np.isfinite(x) or (positive and x<=0) for x in v):
        raise ValueError("invalid vector")
    return v

def validate(req, materials):
    if req.get("schemaVersion")!=1 or req.get("domain") not in DOMAINS:
        raise ValueError("schemaVersion/domain required")
    ident(req["objectId"])
    ids = {m["id"] for m in materials["items"]}
    if req.get("materialId") is not None and req["materialId"] not in ids:
        raise ValueError("unregistered default material")
    if req.get("dimensionsM") is not None: vec(req["dimensionsM"],positive=True)
    if req.get("previewHeightM") is not None:
        vec([req["previewHeightM"]],1,positive=True)
        if req.get("dimensionsM") is not None: raise ValueError("choose dimensionsM or previewHeightM")
    horizontal=req.get("horizontalConstraintViews",[])
    if not isinstance(horizontal,list) or any(v not in ("top","bottom") for v in horizontal) or len(set(horizontal))!=len(horizontal): raise ValueError("invalid horizontalConstraintViews")
    if not req.get("sources"): raise ValueError("sources required")
    for item in req.get("inferredFields",[]):
        if not isinstance(item,dict) or not all(isinstance(item.get(k),str) and item[k].strip() for k in ("field","reason")):
            raise ValueError("inference provenance requires field and reason")
    for s in req["sources"]:
        if s["role"] not in ROLES: raise ValueError("unknown source role")
        if "cropPx" in s:
            b=s["cropPx"]; vec(b,4)
            if s["role"] not in ALL_VIEWS or any(type(x) is not int for x in b) or not (0<=b[0]<b[2] and 0<=b[1]<b[3]):
                raise ValueError("cropPx requires explicit direction and integer pixel bounds")
    parts = req.get("parts",[])
    partids = {ident(p["id"]) for p in parts}
    if len(partids)!=len(parts): raise ValueError("duplicate part ID")
    for p in parts:
        if p.get("materialId",req.get("materialId")) not in ids | {None}: raise ValueError("unregistered material")
        if p.get("parentId") is not None and p["parentId"] not in partids: raise ValueError("unknown parent")
        if p.get("pivotM") is not None: vec(p["pivotM"])
        if not {"front","right"} <= set(p["regions"]): raise ValueError("part needs front/right regions")
        for v,b in p["regions"].items():
            vec(b,4)
            if v not in ALL_VIEWS or not (0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1): raise ValueError("invalid region")
        seen={p["id"]}; parent=p.get("parentId")
        while parent is not None:
            if parent in seen: raise ValueError("cyclic part hierarchy")
            seen.add(parent); parent=next(q for q in parts if q["id"]==parent).get("parentId")
    actions=req.get("actions",[])
    if len({ident(a["id"]) for a in actions})!=len(actions): raise ValueError("duplicate action")
    for a in actions:
        ident(a.get("actionId",a["id"]))
        if type(a["durationSec"]) not in (int,float) or not 0<a["durationSec"]<=120: raise ValueError("invalid duration")
        tracks=a.get("tracks",[])
        if not tracks or len({t["partId"] for t in tracks})!=len(tracks): raise ValueError("missing/duplicate tracks")
        for t in tracks:
            if t["partId"] not in partids: raise ValueError("action target must be a defined part")
            frames=t["keyframes"]
            times=[k["timeSec"] for k in frames]
            if len(times)<2 or times[0]!=0 or times[-1]!=a["durationSec"] or any(y<=x for x,y in zip(times,times[1:])): raise ValueError("invalid frame times")
            for k in frames:
                vec(k.get("translationM",[0,0,0])); vec(k.get("rotationDeg",[0,0,0]))
    return req

def registered_sources(req, module):
    manifest=json.loads((module/"asset-transfer.json").read_text())
    indexed={e["path"]:e for e in manifest["files"] if e["assetId"]==req["objectId"] and e["role"]=="reference-primary"}
    result=[]
    for s in req["sources"]:
        rel=s["path"]; e=indexed.get(rel)
        if not e: raise ValueError("unregistered source: "+rel)
        p=(module/rel).resolve()
        if (module/"references"/req["objectId"]).resolve() not in p.parents: raise ValueError("source outside object references")
        payload=p.read_bytes()
        if len(payload)!=e["sizeBytes"] or hashlib.sha256(payload).hexdigest()!=e["sha256"]: raise ValueError("source digest mismatch")
        result.append((s,p,e["sha256"]))
    return result

def extract(req, output, module):
    from prepare_reference import prepare
    selected={}; lineage=[]; sheetdirs=[]
    for i,(s,p,digest) in enumerate(registered_sources(req,module)):
        role=s["role"]
        lineage.append({"role":role,"path":s["path"],"sha256":digest,**({"cropPx":s["cropPx"]} if "cropPx" in s else {})})
        if "cropPx" in s:
            b=s["cropPx"]; image=Image.open(p)
            if b[2]>image.width or b[3]>image.height: raise ValueError("cropPx outside source bounds")
            cropped=output/"crops"/(str(i)+".png")
            cropped.parent.mkdir(exist_ok=True)
            image.crop(tuple(b)).save(cropped)
            p=cropped
        if role=="sheet":
            d=output/"sheets"/str(i); d.mkdir(parents=True)
            for script in ("split_reference_sheet.py","classify_reference_panels.py"):
                args=[sys.executable,str(module/script)]
                args.extend([str(p),str(d)] if script.startswith("split") else [str(d)])
                subprocess.run(args,check=True)
            report=json.loads((d/"classified-panels.json").read_text())
            sheetdirs.append(d)
            for v in ALL_VIEWS:
                matches=[q for q in report["panels"] if q.get("view")==v and not q.get("documentRoles")]
                if len(matches)>1: raise ValueError("ambiguous sheet direction "+v)
                if matches:
                    if v in selected: raise ValueError("duplicate view "+v)
                    selected[v]=d/matches[0]["file"]
        elif role in ALL_VIEWS:
            if role in selected: raise ValueError("duplicate view "+role)
            selected[role]=p
    if not {"front","right"}<=selected.keys(): raise ValueError("front and right required; no synthetic fallback")
    for v,p in selected.items():
        prepare(p,output/v)
        im=Image.open(output/v/"reference.png").convert("RGBA")
        # Existing alpha needs no additional segmentation; opaque sheets reuse CPU analysis.
        if im.getchannel("A").getextrema()[0]<128:
            im.save(output/v/"foreground.png")
        else:
            from analyze_reference import analyze
            analyze(output/v)
    evidence={"dimensions":[],"parts":[],"materialAndProcessNotes":[],"conflicts":[]}
    if sheetdirs:
        from structure_reference_text import extract as ocr_extract
        evidence=ocr_extract(output/"sheets")
    write(output/"structured-evidence.json",evidence)
    write(output/"source-lineage.json",lineage)
    return evidence,lineage

def foreground(path):
    im=Image.open(path).convert("RGBA")
    alpha=im.getchannel("A").point(lambda a:255 if a>=128 else 0)
    box=alpha.getbbox()
    if box is None or alpha.getextrema()==(255,255): raise ValueError("empty or unsegmented foreground")
    im.putalpha(alpha)
    return im.crop(box)

def build(req, output, evidence, lineage, materials, resolution=64):
    images={v:foreground(output/v/"foreground.png") for v in ALL_VIEWS if (output/v/"foreground.png").exists()}
    # OCR geometry only when unique; supplied dimensions are always a reviewable assertion.
    dims=req.get("dimensionsM")
    dimension_conflicts=[]
    candidates={}
    for label,axis in (("全幅",0),("奥行",1),("全高",2)):
        vals=sorted({round(float(d["meters"]),6) for d in evidence.get("dimensions",[]) if d.get("normalizedLabel")==label})
        candidates[label]=vals
        if len(vals)>1: dimension_conflicts.append(label)
        if dims and any(abs(dims[axis]-v)/v>0.10 for v in vals if v>0): dimension_conflicts.append(label)
    dimension_source="request" if dims else "ocr"
    if dims is None and req.get("previewHeightM") is not None:
        height=req["previewHeightM"]
        dims=[height*images["front"].width/images["front"].height,height*images["right"].width/images["right"].height,height]
        dimension_source="provisional_preview_height_and_image_ratios"
    if dims is None:
        if dimension_conflicts or any(len(v)!=1 for v in candidates.values()): raise ValueError("absolute dimensions unresolved; supply dimensionsM or unique OCR dimensions")
        dims=[candidates[k][0] for k in ("全幅","奥行","全高")]
    vec(dims,positive=True)
    # One voxel grid across all parts retains shared coordinates and intersections.
    shape=tuple(max(4,round(resolution*d/max(dims))) for d in dims)
    x,y,z=np.indices(shape)
    uvs={"front":(x,z),"right":(y,z),"back":(shape[0]-1-x,z),"left":(shape[1]-1-y,z),"top":(x,y),"bottom":(x,shape[1]-1-y)}
    active_views=set(VIEWS)|set(req.get("horizontalConstraintViews",[]))
    if not set(req.get("horizontalConstraintViews",[]))<=images.keys(): raise ValueError("horizontal constraint view unavailable")
    def grid_size(v): return (shape[0],shape[1]) if v in ("top","bottom") else (shape[0 if v in ("front","back") else 1],shape[2])
    grids={}; view_masks={}
    for v,im in images.items():
        u,w=uvs[v]; nu,nw=grid_size(v)
        m=np.asarray(im.getchannel("A").resize((nu,nw),Image.Resampling.NEAREST))>=128
        view_masks[v]=m
        if v in active_views: grids[v]=m[nw-1-w,u]
    base=np.logical_and.reduce(list(grids.values()))
    if not base.any(): raise ValueError("inconsistent silhouettes")
    parts=req.get("parts") or [{"id":"unsegmented","regions":{v:[0,0,1,1] for v in images}}]
    arrays={}; rows=[]; combined=np.zeros(shape,bool)
    materialmap={m["id"]:m for m in materials["items"]}
    for p in parts:
        region=base.copy()
        for v,b in p["regions"].items():
            if v not in images: raise ValueError("region view unavailable "+v)
            u,w=uvs[v]; nu,nw=grid_size(v)
            U=(u+.5)/nu; W=1-(w+.5)/nw
            region &= (U>=b[0])&(U<=b[2])&(W>=b[1])&(W<=b[3])
        if not region.any(): raise ValueError("part contains no recognized volume: "+p["id"])
        coords=np.argwhere(region)
        lo=coords.min(axis=0); hi=coords.max(axis=0)+1
        def world(a): return [(float(a[i])/shape[i]-(.5 if i<2 else 0))*dims[i] for i in range(3)]
        low,high=world(lo),world(hi)
        center=[(a+b)/2 for a,b in zip(low,high)]
        material=p.get("materialId",req.get("materialId"))
        rows.append({"id":p["id"],"parentId":p.get("parentId"),"sizeM":[b-a for a,b in zip(low,high)],"centerM":center,
                     "pivotM":p.get("pivotM",center),"materialId":material,"material":materialmap.get(material),"regions":p["regions"],
                     "volumeM3":float(region.sum())*float(np.prod(np.array(dims)/shape)),
                     "overlapVoxels":int((combined&region).sum()),"geometrySource":"multi_view_silhouette_intersection"})
        combined |= region; arrays[p["id"]]=region
    np.savez_compressed(output/"volumes.npz",**arrays)
    # 512px atlas: four 256px tiles. Missing side and top/bottom are explicit approximations.
    atlas=Image.new("RGB",(512,512))
    for i,v in enumerate(VIEWS):
        im=images.get(v,images["front"])
        rgb=Image.new("RGB",im.size,tuple(np.median(np.asarray(im)[np.asarray(im)[:,:,3]>=128,:3],axis=0).astype(int)))
        rgb.paste(im.convert("RGB"),mask=im.getchannel("A"))
        atlas.paste(rgb.resize((256,256),Image.Resampling.LANCZOS),((i%2)*256,(i//2)*256))
    atlas.save(output/"reference-atlas.jpg",quality=90)
    comparisons={}
    for v,m in view_masks.items():
        if v in ("top","bottom"):
            pred=combined.any(axis=2).T[::-1,:]
            if v=="bottom": pred=pred[::-1,:]
        else:
            pred=combined.any(axis=1 if v in ("front","back") else 0).T[::-1,:]
            if v in ("back","left"): pred=pred[:,::-1]
        comparisons[v]={"iou":float((pred&m).sum()/(pred|m).sum()),"missingPixels":int((m&~pred).sum()),"excessPixels":int((pred&~m).sum())}
    blockers=["human_geometry_material_review","physical_validation_pending"]
    if not req.get("parts"): blockers.append("semantic_parts_unresolved")
    if any(p["materialId"] is None for p in rows): blockers.append("material_unresolved")
    if dimension_conflicts: blockers.append("dimension_conflict")
    if any(x["iou"]<.85 for x in comparisons.values()): blockers.append("silhouette_mismatch")
    if any(p["overlapVoxels"] for p in rows): blockers.append("part_overlap_review")
    if not set(VIEWS)<=set(images): blockers.append("missing_directional_views")
    if dimension_source.startswith("provisional"): blockers.append("provisional_dimensions")
    if req.get("inferredFields"): blockers.append("inferred_information_review")
    if req["domain"]=="building": blockers.append("interior_structural_review")
    if req["domain"]=="person": blockers.append("deformable_skin_and_face_review")
    plan={"objectId":req["objectId"],"domain":req["domain"],"dimensionsM":dims,"dimensionSource":dimension_source,"horizontalConstraintViews":req.get("horizontalConstraintViews",[]),
          "ocrDimensions":candidates,"dimensionConflicts":dimension_conflicts,"gridShape":shape,"parts":rows,"actions":req.get("actions",[]),
          "sourceLineage":lineage,"inferredFields":req.get("inferredFields",[]),"quality":{"projectionComparison":comparisons,"method":"voxel projection, not rendered image comparison","blockingIssues":blockers},
          "status":"candidate","registrationReady":False,"reviewRequired":True}
    write(output/"recognition-plan.json",plan)
    return plan

def candidate_structure(plan, output):
    """Reuse the registration graph validator; candidate only, no persistent registry."""
    if any(p["materialId"] is None for p in plan["parts"]):
        return
    from registration.structure import run as make_structure
    oid=plan["objectId"]; rows=plan["parts"]; by_id={p["id"]:p for p in rows}
    def diff(a,b): return [x-y for x,y in zip(a,b)]
    measurement={"status":"candidate","structure_ready":True,"objectId":oid,"parts":[
        {"id":p["id"],"dimensions":dict(zip(("width","depth","height"),p["sizeM"])),
         "center":dict(zip(("x","y","z"),p["centerM"])),"source":p["regions"],"provenance":"image_volume_candidate"} for p in rows]}
    definitions=[{"id":"P_"+p["id"],"measurementId":p["id"],"materialId":p["materialId"],"process":[]} for p in rows]
    assemblies=[]
    root_id="A_ROOT"
    for p in rows:
        children=[{"instanceId":"I_"+p["id"],"kind":"PART","refId":"P_"+p["id"],"position":diff(p["centerM"],p["pivotM"])}]
        children.extend({"instanceId":"I_A_"+q["id"],"kind":"ASSY","refId":"A_"+q["id"],
                         "position":diff(q["pivotM"],p["pivotM"])} for q in rows if q["parentId"]==p["id"])
        assemblies.append({"id":"A_"+p["id"],"children":children})
    if any(a["id"]==root_id for a in assemblies): raise ValueError("reserved part ID ROOT")
    assemblies.append({"id":root_id,"children":[{"instanceId":"I_A_"+p["id"],"kind":"ASSY","refId":"A_"+p["id"],"position":p["pivotM"]} for p in rows if p["parentId"] is None]})
    spec={"rootAssemblyId":root_id,"parts":definitions,"assemblies":assemblies}
    write(output/"structure-candidate.json",make_structure(measurement,spec))

def run(request,output,module=ROOT,blender="blender"):
    req=json.loads(Path(request).read_text())
    materials=json.loads((module/"materials.json").read_text())
    validate(req,materials)
    output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=False)
    evidence,lineage=extract(req,output,module)
    plan=build(req,output,evidence,lineage,materials)
    candidate_structure(plan,output)
    subprocess.run([blender,"-b","--python-exit-code","1","--python",str(module/"recognition_blender.py"),"--",str(output)],check=True)
    import struct
    data=(output/"candidate.glb").read_bytes()
    magic,version,size=struct.unpack_from("<4sII",data)
    if (magic,version,size)!=(b"glTF",2,len(data)): raise ValueError("invalid GLB")
    length,kind=struct.unpack_from("<I4s",data,12)
    if kind!=b"JSON": raise ValueError("invalid GLB JSON")
    gltf=json.loads(data[20:20+length])
    if not gltf.get("meshes") or not gltf.get("materials") or not gltf.get("images"): raise ValueError("missing mesh/material/texture")
    clips={a.get("name") for a in gltf.get("animations",[])}
    expected={a["id"] for a in plan["actions"]}
    if not expected<=clips: raise ValueError("missing action clips: "+str(expected-clips))
    from registration.action_binding import run as bind_actions
    master=json.loads((module/"action-master.json").read_text())
    known={a["id"] for a in master["actions"]}
    bindings=[]; pending=[]
    for a in plan["actions"]:
        aid=a.get("actionId",a["id"])
        for t in a["tracks"]:
            item={"actionId":aid,"motionClip":a["id"],"durationSec":a["durationSec"],"loop":a.get("loop",False),
                  "target":{"kind":"assembly","assemblyId":"A_"+t["partId"]},"source":"explicit_request"}
            if aid in known: bindings.append(item)
            else: pending.append(item)
    graph=output/"structure-candidate.json"
    if bindings and graph.exists():
        resolved=bind_actions(json.loads(graph.read_text()),master,{"objectId":plan["objectId"],"bindings":bindings})
    else:
        pending+=bindings
        resolved={"objectId":plan["objectId"],"status":"candidate","bindings":[],"review_required":True}
    resolved["pendingBindings"]=pending
    if pending: plan["quality"]["blockingIssues"].append("action_master_or_structure_unresolved")
    write(output/"action-bindings.json",resolved)
    write(output/"quality-report.json",dict(plan["quality"],glbSha256=hashlib.sha256(data).hexdigest(),meshCount=len(gltf["meshes"]),
            clipNames=sorted(clips),embeddedImageCount=len(gltf["images"]),registrationReady=False,reviewRequired=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("request"); p.add_argument("output")
    p.add_argument("--blender",default="blender")
    a=p.parse_args(); run(a.request,a.output,blender=a.blender)

