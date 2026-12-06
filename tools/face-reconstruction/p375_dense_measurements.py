"""P375 shared native-image measurement and transparent Assy inspection.
Runs inside Blender. Native image evidence, inferred boundaries, and actual
mesh measurements are kept separate. No assumed metric scale or unseen depth.
"""
import bpy, os, json, math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy.ndimage import gaussian_filter, binary_erosion, distance_transform_edt
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p361"); E=O/"p375"; E.mkdir(parents=True,exist_ok=True)
NATIVE=Path("work/p360/native"); MASK=O/"part_masks"
VIEWS={"front":0,"left45":45,"left90":90,"back":180,"right90":270}
def dump(name,obj): (E/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False))
def rgb(path):return Image.open(path).convert("RGB")
def mask(path):return np.asarray(Image.open(path).convert("L"))>127
def montage(items,path,cols=3,cell=420):
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(30,30,33));d=ImageDraw.Draw(im)
    for i,(pic,label) in enumerate(items):
        pic=ImageOps.contain(pic.convert("RGB"),(cell-6,cell-6));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(pic,(x+(cell-pic.width)//2,y+(cell-pic.height)//2));d.text((x+5,y+cell+4),label,fill="white")
    im.save(path,quality=96)
def rowcols(m):
    rows=[];cols=[]
    for y in range(m.shape[0]):
        x=np.flatnonzero(m[y])
        if len(x):rows.append([y,int(x[0]),int(x[-1]),int(x[-1]-x[0]+1),int(len(x))])
    for x in range(m.shape[1]):
        y=np.flatnonzero(m[:,x])
        if len(y):cols.append([x,int(y[0]),int(y[-1]),int(y[-1]-y[0]+1),int(len(y))])
    yy,xx=np.where(m)
    return {"row_schema":["y","left","right","span","occupied"],"col_schema":["x","top","bottom","span","occupied"],"rows":rows,"columns":cols,
            "bbox":[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())] if len(xx) else None,
            "area_px":int(len(xx))}
def candidate_edges(im,m):
    # Candidate image features only. Contrast is not an anatomical contour.
    a=np.asarray(im,dtype=np.float32).mean(axis=2);s=gaussian_filter(a,.7)
    gy,gx=np.gradient(s);g=np.hypot(gx,gy)
    ok=m & (g>=max(2.,float(np.percentile(g[m],80)))) if m.any() else m
    ys,xs=np.where(ok)
    return {"method":"native luminance gradient, candidate not anatomical truth","points":[[int(x),int(y),round(float(g[y,x]),3)] for y,x in zip(ys,xs)]},ok
def registration(n,im,base):
    # Exactly the existing P374 camera registration. Use original bald
    # foreground mask routine, not a fit to the model. Independent of model.
    from scipy import ndimage as ndi
    a=np.asarray(im,dtype=np.float32);m=(a[:,:,0]-a[:,:,2]>15)&(a[:,:,0]-a[:,:,1]>4)&(a[:,:,0]>83)
    m=ndi.binary_fill_holes(ndi.binary_closing(m,iterations=1))
    lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0;m=lab==cnt.argmax()
    yy,xx=np.where(m);top,bottom=int(yy.min()),int(yy.max());h=bottom-top;assert h>40
    lr=[]
    for r in range(top,bottom+1):
        ids=np.flatnonzero(m[r]);lr.append([float(ids.min()),float(ids.max())] if len(ids) else [np.nan,np.nan])
    a=np.array(lr);t=np.arange(len(a));ok=np.isfinite(a[:,0])
    l=ndi.gaussian_filter1d(np.interp(t,t[ok],a[ok,0]),2);r=ndi.gaussian_filter1d(np.interp(t,t[ok],a[ok,1]),2)
    center=np.interp(np.linspace(top,bottom,1024),top+t,(l+r)/2);cx=float(np.median(center[145:365]))
    k=1.24*h/512;tr=(k,0,cx-k*256,0,k,top+h/2-k*256)
    return m,{"top":top,"bottom":bottom,"h":h,"cx":cx,"transform":list(tr),"units":"native px, normalized crown-to-crop-bottom height"}
def pre():
    result={"revision":"P375","character":os.environ["CHARACTER_ID"],"input":os.environ["FACE_SHEET"],"views":{},"details":{},"limitations":["Native pixels are independent samples; interpolated 4K does not supply new detail.","Part masks and contrast edges are estimated, not certified anatomical traces.","No calibrated source depth or metric scale."]}
    items=[];part_items=[]
    for n,a in VIEWS.items():
        im=rgb(NATIVE/("bald_"+n+".png"));b=mask(MASK/(n+"_base_shape.png"));raw,reg=registration(n,im,b)
        entry={"native_size":list(im.size),"registration":reg,"raw_head_outline":rowcols(raw),"separated_head_outline":rowcols(b),"parts":{}}
        vis=im.resize((im.width*4,im.height*4),Image.Resampling.NEAREST);d=ImageDraw.Draw(vis)
        for y,l,r,span,occ in entry["separated_head_outline"]["rows"]:
            d.line((l*4,y*4,r*4,y*4),fill=(65,210,180),width=1)
            d.point((l*4,y*4),fill=(255,190,40));d.point((r*4,y*4),fill=(255,190,40))
        items.append((vis,n+" native all occupied rows"))
        for path in sorted(MASK.glob(n+"_*.png")):
            part=path.stem[len(n)+1:]
            if part in ("base_shape","head_skin","jaw_target"):continue
            m=mask(path);stats=rowcols(m);edges,edge_mask=candidate_edges(im,m)
            entry["parts"][part]={"region_type":"estimated separation mask; dimensions are ROI not exact part outline","region":stats,"feature_candidates":edges}
            if stats["bbox"]:
                l,t,r,b0=stats["bbox"];crop=im.crop((max(0,l-2),max(0,t-2),min(im.width,r+3),min(im.height,b0+3)))
                overlay=np.array(im);overlay[edge_mask]=[255,175,50]
                part_items.extend([(crop,n+" "+part+" source"),(Image.fromarray(overlay).crop((max(0,l-2),max(0,t-2),min(im.width,r+3),min(im.height,b0+3))),"contrast candidates, not confirmed rim")])
        result["views"][n]=entry
    # Detail cells are measured separately, never used as if they shared the
    # scale of the full head. Preserve the whole native cell and edge candidates.
    for name in ("eye","eyelid","ear","nose","lips","mouth","braid","ornament"):
        im=rgb(NATIVE/("detail_"+name+".png"));m=np.ones((im.height,im.width),bool);ed,em=candidate_edges(im,m)
        result["details"][name]={"native_size":list(im.size),"feature_candidates":ed,"scale_relative_to_head":"unknown","contour_status":"unverified"}
        ar=np.asarray(im).copy();ar[em]=[255,175,50];part_items.extend([(im,name+" detail original"),(Image.fromarray(ar),name+" contrast candidates")])
    montage(items,E/"dense_source_measurements.jpg",cols=3,cell=520)
    montage(part_items,E/"part_source_measurements.jpg",cols=4,cell=300)
    dump("source_measurements.json",result)
def post():
    P=O/"p374";a=json.loads((P/"audit.json").read_text());source=json.loads((E/"source_measurements.json").read_text())
    bpy.ops.wm.open_mainfile(filepath=str((P/"head_with_eyes_INCOMPLETE.blend").resolve()))
    objs=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.name.startswith("Character_")]
    assert len(objs)==8, [o.name for o in objs]
    vv=[];ff=[];parts={}
    for o in objs:
        verts=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices]);offset=len(vv)
        vv.extend([Vector(v) for v in verts]);ff.extend([tuple(offset+i for i in f.vertices) for f in o.data.polygons])
        parts[o.name]={"vertices":len(verts),"bbox_min":verts.min(axis=0).tolist(),"bbox_max":verts.max(axis=0).tolist(),"size_xyz":np.ptp(verts,axis=0).tolist(),"projected_by_view":{}}
        for n,ang in VIEWS.items():
            t=math.radians(ang);pr=verts@np.array([math.cos(t),math.sin(t),0])
            parts[o.name]["projected_by_view"][n]={"width":float(np.ptp(pr)),"height":float(np.ptp(verts[:,2]))}
    tree=BVHTree.FromPolygons(vv,ff,all_triangles=False)
    result={"revision":"P375","character":source["character"],"opacity_levels":[.25,.5,.75],"views":{},"actual_mesh_parts":parts,"source_only_unassembled":["nose","lips","mouth interior","teeth","ears","brows","lashes","hair"],"source_depth":"unknown","identity_verified":False}
    overlay_items=[];depth_items=[]
    for n,ang in VIEWS.items():
        r=source["views"][n];reg=r["registration"];tr=tuple(reg["transform"]);h=reg["h"];k=tr[0]
        original=rgb(NATIVE/("bald_"+n+".png"));ref=original.transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC)
        target=np.asarray(Image.open(MASK/(n+"_base_shape.png")).convert("L").transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        actual=mask(P/("assy_head_mask_"+n+".png"))
        model=rgb(P/("skin_after_"+n+".png"))
        clay=rgb(P/("clay_"+n+".jpg"))
        for opacity in (.25,.50,.75):
            Image.blend(ref,model,opacity).save(E/("transparent_"+n+"_"+str(int(opacity*100))+".jpg"),quality=96)
            Image.blend(ref,clay,opacity).save(E/("transparent_clay_"+n+"_"+str(int(opacity*100))+".jpg"),quality=96)
        over=Image.blend(ref,model,.5);v=np.array(over)
        v[target&~actual]=(v[target&~actual]*.5+np.array([255,65,65])*.5).astype(np.uint8)
        v[actual&~target]=(v[actual&~target]*.5+np.array([65,160,255])*.5).astype(np.uint8)
        over=Image.fromarray(v);d=ImageDraw.Draw(over);rows=[]
        # Every independent original row, without pretending 512 samples
        # of a 120px source are independent observations.
        for y,l,rgt,width,occ in r["separated_head_outline"]["rows"]:
            row=int(round((y-tr[5])/k))
            if not 0<=row<512:continue
            xs=np.flatnonzero(actual[row]);rs=np.flatnonzero(target[row])
            if not len(rs):continue
            if not len(xs):
                rows.append({"native_y":y,"present":False,"passed":False});continue
            target_left=float(rs[0]*k+tr[2]);target_right=float(rs[-1]*k+tr[2])
            ml=float(xs[0]*k+tr[2]);mr=float(xs[-1]*k+tr[2])
            err=max(abs(ml-target_left),abs(mr-target_right));werr=abs((mr-ml)-(target_right-target_left))/max(1.,target_right-target_left)
            passed=err<=max(1.0,.03*width) and werr<=.10
            rows.append({"native_y":y,"source_left":l,"source_right":rgt,"registered_source_left":target_left,"registered_source_right":target_right,"model_left_native":ml,"model_right_native":mr,"max_edge_error_native_px":err,"width_relative_error":werr,"present":True,"passed":bool(passed)})
            col=(75,245,170) if passed else (255,125,55)
            d.line((int(rs[0]),row,int(xs[0]),row),fill=col,width=1)
            d.line((int(rs[-1]),row,int(xs[-1]),row),fill=col,width=1)
        over.save(E/("dense_overlay_"+n+".jpg"),quality=96)
        # Actual 3D ray sampling, recording model depth and normals separately.
        # Source images do not measure internal depth.
        angle=math.radians(ang);out=Vector((math.sin(angle),-math.cos(angle),0));right=Vector((math.cos(angle),math.sin(angle),0))
        rays=[];dep=np.zeros((128,128),np.float32);good=np.zeros_like(dep,dtype=bool)
        for iy in range(128):
            z=.5+(64-(iy+.5))*1.24/128
            for ix in range(128):
                u=(ix+.5-64)*1.24/128
                if not actual[min(511,iy*4+2),min(511,ix*4+2)]:continue
                loc,normal,idx,dist=tree.ray_cast(Vector((0,0,z))+right*u+out*3,-out,6)
                if loc is None:continue
                depth=float(loc.dot(out));dep[iy,ix]=depth;good[iy,ix]=True
                rays.append({"screen_xy":[ix,iy],"xyz":list(loc),"normal":list(normal),"depth":depth})
        assert rays
        outim=np.zeros((128,128,3),np.uint8);vals=dep[good];norm=(vals-vals.min())/max(1e-8,float(np.ptp(vals)))
        outim[good]=np.stack([norm*255,100+norm*100,(1-norm)*255],axis=1).astype(np.uint8)
        depth_items.append((Image.fromarray(outim),n+" actual mesh depth (not source depth)"))
        result["views"][n]={"native_row_checks":rows,"row_pass_fraction":sum(x["passed"] for x in rows)/max(1,len(rows)),"mesh_depth_samples":rays,"source_depth_comparison":"unavailable"}
        overlay_items.extend([(ref,n+" original"),(model,n+" actual textured"),(Image.blend(ref,model,.25),"model 25%"),(Image.blend(ref,model,.50),"model 50%"),(Image.blend(ref,model,.75),"model 75%"),(over,n+" measured edge differences")])
    montage(overlay_items,E/"transparent_face_review.jpg",cols=6,cell=384)
    montage(depth_items,E/"actual_mesh_depth_review.jpg",cols=3)
    # Eye aperture is independently checked against original native eye
    # contrast candidates, rather than the fitted procedural lid target alone.
    gm=mask(P/"visible_eye_mask.png");front=source["views"]["front"];tr=front["registration"]["transform"];k=tr[0]
    eye_review=[];eye_parts={}
    for side,sl in (("L",slice(0,256)),("R",slice(256,512))):
        offset=0 if side=="L" else 256;ys,xs=np.where(gm[:,sl]);xs=xs+offset
        roi=front["parts"].get("eye_"+side,{})
        actual_native=[[int(round(y*k+tr[5])),int(round(x*k+tr[2]))] for y,x in zip(ys,xs)]
        actual_native=list(map(list,sorted(set(map(tuple,actual_native)))))
        eye_parts[side]={"visible_aperture":rowcols(gm[:,sl]),"aperture_native_yx":actual_native,"reference_region":roi,"procedural_fit_metrics":a["actual_visible_eye_test"][side],"anatomical_reference_verified":False}
        orig=rgb(NATIVE/"bald_front.png").transform((512,512),Image.Transform.AFFINE,tuple(tr),Image.Resampling.BICUBIC)
        model=rgb(P/"skin_after_front.png");ov=Image.blend(orig,model,.5);dr=ImageDraw.Draw(ov)
        for y,x in zip(ys,xs):
            if y>0 and y<511 and x>0 and x<511 and not (gm[y-1,x] and gm[y+1,x] and gm[y,x-1] and gm[y,x+1]):dr.point((int(x),int(y)),fill=(60,240,195))
        if len(xs):
            rect=(max(0,int(xs.min())-25),max(0,int(ys.min())-25),min(512,int(xs.max())+26),min(512,int(ys.max())+26))
            eye_review.extend([(orig.crop(rect),side+" source"),(model.crop(rect),side+" model"),(ov.crop(rect),side+" 50% + actual aperture")])
    result["eye_parts"]=eye_parts
    montage(eye_review,E/"transparent_eye_review.jpg",cols=3,cell=400)
    result["dense_outline_passed"]=all(v["row_pass_fraction"]>=.90 for v in result["views"].values())
    result["measurement_completed"]=True
    dump("assy_dense_measurements.json",result)
    print("P375 dense native row checks", {n:round(v["row_pass_fraction"],4) for n,v in result["views"].items()},flush=True)
    # No claim of finished identity; parts not built are not checked off.
    assert result["dense_outline_passed"],"dense per-native-row outline inspection failed"
if os.environ.get("MEASURE_STAGE")=="source":pre()
elif os.environ.get("MEASURE_STAGE")=="assy":post()
else:raise RuntimeError("MEASURE_STAGE must be source or assy")
