"""Adaptive AI reference acquisition, local inference only by default.
All generated images are candidates, never measured ground truth.
Run outside Blender to isolate model dependencies; invoked by common batch.
"""
import argparse,hashlib,json,os,time,sys
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import numpy as np

MODEL="timbrooks/instruct-pix2pix"
REVISION="31519b5"
REQUESTS={
 "bald_front":"Turn the head toward the camera, straight-on front portrait, remove all hair to reveal a clean bald scalp and both ears, keep the exact same woman, facial proportions, eye color and skin. Neutral closed mouth. Plain gray studio background.",
 "bald_side":"Change the camera to an exact 90 degree side profile of this same bald character. Nose points to the left, show only one eye, show whole skull, ear, chin and neck. Neutral closed mouth, plain gray background.",
 "bald_back":"Show the same bald head from directly behind, 180 degree rear view. No facial features visible. Entire skull, both ears and neck, plain gray background.",
 "hair_side":"Show the same original braided hairstyle and head in exact 90 degree side profile, entire crown and hair, no change to hair color or style.",
 "hair_back":"Show the same original braided hairstyle and head from directly behind, entire crown, braid, bun and loose locks, no facial features visible.",
 "closed_eyes":"Same frontal bald face, eyes fully and naturally closed, neutral mouth.",
 "mouth_open":"Same frontal bald face, natural open ah mouth, show lips teeth and tongue, no exaggerated expression."
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
    t=p.with_suffix(".tmp");t.write_text(json.dumps(d,indent=2));t.replace(p)
def crop_source(src,intake,dst):
    im=ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    q=json.loads(intake.read_text())
    x0,y0,x1,y1=q["face_bounds"];w=x1-x0;h=y1-y0
    side=max(w*2.65,h*2.3,512)
    cx=(x0+x1)/2-w*.12;cy=(y0+y1)/2-h*.19
    box=(round(cx-side/2),round(cy-side/2),round(cx+side/2),round(cy+side/2))
    canvas=Image.new("RGB",(box[2]-box[0],box[3]-box[1]),(174,172,173))
    clip=(max(0,box[0]),max(0,box[1]),min(im.width,box[2]),min(im.height,box[3]))
    canvas.paste(im.crop(clip),(clip[0]-box[0],clip[1]-box[1]))
    canvas=canvas.resize((512,512),Image.Resampling.LANCZOS);canvas.save(dst)
    return canvas,box
def detect(im):
    import mediapipe as mp
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=4,refine_landmarks=True,min_detection_confidence=.35) as fm:
        res=fm.process(np.asarray(im.convert("RGB")))
    if not res.multi_face_landmarks:return None
    if len(res.multi_face_landmarks)!=1:return "MULTIPLE_FACES"
    p=np.asarray([[v.x*im.width,v.y*im.height,v.z*im.width] for v in res.multi_face_landmarks[0].landmark])
    return p if len(p)==478 and np.isfinite(p).all() else None
def pose(p):
    if p is None or isinstance(p,str):return None
    # A coarse yaw proxy, not calibrated camera angle. Normalized nose
    # displacement relative to the two outer eye corners.
    l,r=p[33,:2],p[263,:2];axis=r-l
    d=float(np.linalg.norm(axis))
    if d<5:return None
    yaw=float(np.dot(p[1,:2]-(l+r)/2,axis)/d**2)
    eye=float(np.linalg.norm(p[468,:2]-p[473,:2]))
    height=float(np.linalg.norm(p[10,:2]-p[152,:2]))
    return {"nose_offset_eye_width":yaw,"interiris_face_height_ratio":eye/max(height,1),"face_height_px":height}
def check(name,im,conditioning,points):
    ar=np.asarray(im.convert("RGB"),float);orig=np.asarray(conditioning.convert("RGB").resize(im.size),float)
    change=float(np.mean(np.abs(ar-orig))/255)
    info=pose(points)
    ok=im.size==(512,512) and float(ar.std())>8 and change>.025 and not isinstance(points,str)
    # Explicitly reject a frontal image masquerading as a profile, or a
    # rear image with a detected face. These are conservative proxy gates.
    if name=="bald_front":ok=ok and info is not None and abs(info["nose_offset_eye_width"])<.12 and info["face_height_px"]>=100
    elif name in ("bald_side","hair_side"):ok=ok and info is not None and abs(info["nose_offset_eye_width"])>.30 and info["interiris_face_height_ratio"]<.25
    elif name in ("bald_back","hair_back"):ok=ok and points is None
    elif name in ("closed_eyes","mouth_open"):ok=ok and info is not None
    return {"format_pose_candidate_pass":bool(ok),"pixel_change":change,"pose_proxy":info,"identity_verified":False,"camera_calibrated":False,"human_content_review_required":True,"multiple_faces_detected":isinstance(points,str)}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path);ap.add_argument("intake",type=Path);ap.add_argument("output",type=Path)
    ap.add_argument("--character",required=True);ap.add_argument("--budget",type=int,default=3)
    ap.add_argument("--backend",choices=["local","registered"],default="local")
    a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if not 1<=a.budget<=7:raise ValueError("local image budget 1..7")
    deadline=float(os.environ.get("FACE_DEADLINE_MONOTONIC",time.monotonic()+1800))-180
    manifest={"schema":"P305","character":a.character,"source_sha256":sha(a.source),"backend":a.backend,"paid_api_calls":0,"local_inference_calls":0,"model":MODEL if a.backend=="local" else None,"revision":REVISION if a.backend=="local" else None,"required_geometry":["bald_front","bald_side","bald_back"],"requested_adaptive":["bald_front","bald_side","bald_back","hair_side","hair_back","closed_eyes","mouth_open"],"cells":{},"status":"STARTED","quality_pass":False,"releaseApproved":False}
    mpth=a.output/"reference_manifest.json";save(mpth,manifest)
    crop,box=crop_source(a.source,a.intake,a.output/"conditioning.png");manifest["source_crop_box"]=box;save(mpth,manifest)
    root=Path(__file__).resolve().parents[2]
    cache=root/"assets/face-jobs"/a.character/"references"
    pipe=None;torch=None;device=None;front=None
    # Fixed priority order; additional reference types are acquired only
    # if geometry requires them and time remains, not a fixed 40-cell run.
    queue=list(manifest["requested_adaptive"]);attempts={}
    while queue:
        name=queue.pop(0)
        attempts[name]=attempts.get(name,0)+1
        if time.monotonic()>=deadline:break
        dst=a.output/(name+".png")
        registered=cache/(name+".png")
        reg_manifest=cache/"manifest.json"
        conditioning=front if front is not None and name in ("bald_side","bald_back","closed_eyes","mouth_open") else crop
        provenance="registered_reference"
        if registered.is_file() and reg_manifest.is_file():
            reg=json.loads(reg_manifest.read_text())
            assert reg["source_sha256"]==manifest["source_sha256"] and reg["cells"][name]["sha256"]==sha(registered)
            im=Image.open(registered).convert("RGB")
        elif a.backend=="registered":continue
        else:
            if manifest["local_inference_calls"]>=a.budget:break
            if pipe is None:
                print("P305 loading local diffusion weights (no hosted inference API)",flush=True)
                import torch as T
                from diffusers import StableDiffusionInstructPix2PixPipeline,EulerAncestralDiscreteScheduler
                torch=T;device="cuda" if torch.cuda.is_available() else "cpu"
                torch.set_num_threads(max(1,min(4,os.cpu_count() or 1)))
                dtype=torch.float16 if device=="cuda" else torch.float32
                pipe=StableDiffusionInstructPix2PixPipeline.from_pretrained(MODEL,revision=REVISION,variant="fp16",torch_dtype=dtype,use_safetensors=True,low_cpu_mem_usage=True)
                pipe.scheduler=EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
                pipe.to(device);pipe.enable_attention_slicing()
                manifest["device"]=device;save(mpth,manifest)
            if time.monotonic()>=deadline:break
            manifest["local_inference_calls"]+=1;manifest["active_request"]=name;save(mpth,manifest)
            print("P305 actual diffusion:",name,flush=True)
            def tick(step,timestep,latents):
                print("P305 diffusion step",name,step,flush=True)
                if time.monotonic()>=deadline:raise TimeoutError("reference inference deadline")
            instruction="Edit only the single head in the input illustration. Keep the original drawn anime RPG illustration style, same individual, original fully covering high-collar military costume and plain background. Exactly one head and one character, no collage, no extra faces. "+REQUESTS[name]
            result=pipe(prompt=instruction,image=conditioning,num_inference_steps=20 if device=="cuda" else 16,image_guidance_scale=1.55,guidance_scale=6.5,generator=torch.Generator(device=device).manual_seed(4817+manifest["local_inference_calls"]),callback=tick,callback_steps=1)
            if result.nsfw_content_detected and result.nsfw_content_detected[0]:
                manifest.setdefault("rejected",[]).append({"name":name,"attempt":attempts[name],"reason":"model safety checker rejected; discarded"})
                manifest["active_request"]=None;save(mpth,manifest)
                continue
            im=result.images[0].convert("RGB");provenance="local_diffusion_generated"
        im.save(dst)
        points=detect(im)
        entry=check(name,im,conditioning,points)
        entry.update({"path":dst.name,"sha256":sha(dst),"provenance":provenance,"conditioning_sha256":sha(a.output/"bald_front.png") if conditioning is front and front is not None else sha(a.output/"conditioning.png"),"dimensions":list(im.size),"prompt":REQUESTS[name]})
        if points is not None and not isinstance(points,str):
            lp=a.output/(name+"_landmarks.json");save(lp,{"landmarks":points.tolist(),"source_sha256":entry["sha256"]});entry["landmarks_path"]=lp.name
        manifest.setdefault("candidate_history",[]).append(dict(entry,name=name,attempt=attempts[name]))
        manifest["cells"][name]=entry
        if name=="bald_front" and entry["format_pose_candidate_pass"]:front=im
        if not entry["format_pose_candidate_pass"] and attempts[name]<2 and a.backend=="local":
            failed=a.output/(name+"_rejected_"+str(attempts[name])+".png");failed.write_bytes(dst.read_bytes())
            queue.insert(0,name)
        manifest["active_request"]=None;save(mpth,manifest)
        # Update a contact sheet after every actual result.
        cells=list(manifest["cells"].items());sheet=Image.new("RGB",(512*min(3,len(cells)+1),544*((len(cells)+3)//3)),(25,25,25));d=ImageDraw.Draw(sheet)
        for i,(nm,entry) in enumerate([("conditioning",{"path":"conditioning.png"})]+cells):
            pic=Image.open(a.output/entry["path"]).convert("RGB");pic.thumbnail((512,512))
            xx=(i%3)*512;yy=(i//3)*544;sheet.paste(pic,(xx,yy));d.text((xx+8,yy+514),nm+" "+str(entry.get("format_pose_candidate_pass","source")),fill="white")
        sheet.save(a.output/"ai_reference_review.jpg",quality=94)
    accepted=[n for n,e in manifest["cells"].items() if e["format_pose_candidate_pass"]]
    manifest["candidate_pose_pass"]=accepted
    manifest["missing_geometry_references"]=[n for n in manifest["required_geometry"] if n not in accepted]
    manifest["status"]="CANDIDATE_REFERENCES_READY" if not manifest["missing_geometry_references"] else "REFERENCE_GAPS_REMAIN"
    manifest["identity_content_approval_required"]=True
    save(mpth,manifest)
    print("P305 REFERENCE AUDIT",json.dumps(manifest),flush=True)
if __name__=="__main__":main()
