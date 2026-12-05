"""P307 CPU image-edit candidate benchmark, FLUX.2 Klein 4B.
No hosted inference calls. Preserve the P305 safety checker; fail closed.
Candidate images require identity/content approval before Blender use.
"""
import argparse,hashlib,json,os,shutil,subprocess,sys,time,tempfile
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import numpy as np
from p305_adaptive_references import detect,check,pose
FILES=[
 ("leejet/FLUX.2-klein-4B-GGUF","3b1f5a9dc3abb32238b053aeb3d823c30afdacbd","flux-2-klein-4b-Q4_0.gguf","d1023499ef3f2f82ff7c50e6778495195c1b6cc34835741778868428111f9ff4"),
 ("unsloth/Qwen3-4B-GGUF","22c9fc8a8c7700b76a1789366280a6a5a1ad1120","Qwen3-4B-Q4_K_M.gguf","f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a"),
 ("JoyFusionAI/gguf-components","main","flux2-vae.safetensors","868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3")
]
def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument("source",type=Path);ap.add_argument("intake",type=Path);ap.add_argument("output",type=Path);ap.add_argument("--cli",required=True,type=Path);ap.add_argument("--character",required=True);a=ap.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    deadline=float(os.environ.get("FACE_DEADLINE_MONOTONIC",time.monotonic()+1800))
    started=time.monotonic();audit={"schema":"P307","character":a.character,"source_sha256":sha(a.source),"model":"FLUX.2 Klein 4B Q4_0","paid_api_calls":0,"local_inference_calls":0,"status":"STARTED","identity_verified":False,"quality_pass":False,"releaseApproved":False,"cells":{},"weights":[],"safety_checker":"timbrooks/instruct-pix2pix@31519b5; same filter as P305","blender_executed":False}
    def save():
        audit["elapsed_seconds"]=round(time.monotonic()-started,2)
        p=out/"reference_manifest.json";t=p.with_suffix(".tmp");t.write_text(json.dumps(audit,indent=2));t.replace(p)
    def remain():
        r=deadline-time.monotonic()
        if r<30:raise TimeoutError("production deadline reached")
        return r-15
    save()
    try:
        from huggingface_hub import hf_hub_download
        from transformers import CLIPImageProcessor
        from diffusers.pipelines.stable_diffusion.safety_checker import StableDiffusionSafetyChecker
        import torch
        torch.set_num_threads(2)
        # Load the existing independent image checker before inference. No
        # image is persisted to artifacts unless the checker allows it.
        processor=CLIPImageProcessor.from_pretrained("timbrooks/instruct-pix2pix",revision="31519b5",subfolder="feature_extractor")
        checker=StableDiffusionSafetyChecker.from_pretrained("timbrooks/instruct-pix2pix",revision="31519b5",subfolder="safety_checker",use_safetensors=True).eval()
        paths=[]
        for repo,rev,name,digest in FILES:
            remain();print("P307 downloading verified weights",name,flush=True)
            p=Path(hf_hub_download(repo_id=repo,revision=rev,filename=name))
            if sha(p)!=digest:raise ValueError("weight hash mismatch: "+name)
            paths.append(p);audit["weights"].append({"repo":repo,"revision":rev,"file":name,"sha256":digest});save()
        q=json.loads(a.intake.read_text());assert q["source_sha256"]==audit["source_sha256"]
        im=ImageOps.exif_transpose(Image.open(a.source)).convert("RGB")
        x0,y0,x1,y1=q["face_bounds"];w=x1-x0;h=y1-y0
        side=round(max(h*2.35,w*2.65,320));cx=(x0+x1)*.5-w*.12
        l=max(0,min(im.width-side,round(cx-side/2)));top=max(0,min(im.height-side,round(y0-h*.60)))
        cond=im.crop((l,top,l+side,top+side)).resize((512,512),Image.Resampling.LANCZOS)
        cond.save(out/"conditioning.png")
        audit["source_crop_box"]=[l,top,l+side,top+side];save()
        tasks=[("hair_front","Edit the reference illustration into a single straight-on head and shoulders studio character reference. Keep exactly the same adult fictional woman, silver braided updo and loose locks, facial proportions, eye color, original fully covering high-collar costume and original illustrated RPG art style. Symmetric front camera, neutral closed mouth, plain gray background. One head only."),
               ("bald_front","Create a single straight-on character reference of the same adult fictional woman without hair, showing the scalp and ears. Preserve the identical face, eye color, facial proportions, original illustrated art style and fully covering high-collar costume. One head, symmetric front camera, plain gray background.")]
        accepted_front=None
        target=os.environ.get("FACE_REFERENCE_TARGET","")
        extra={"bald_side":"Exact left-facing 90-degree orthographic profile of the same adult fictional character, without hair, fully covering original high-collar costume, one head, one visible eye, entire skull and neck, plain neutral gray studio background.","bald_back":"Exact rear orthographic view of the same adult fictional character, without hair, fully covering original high-collar costume, one head and neck, no facial features visible, plain neutral gray studio background.","hair_side":"Exact left-facing 90-degree orthographic profile of the same character with the original hairstyle and fully covering costume. One head, whole hairstyle, neutral gray background.","hair_back":"Exact rear orthographic view of the same character with original hairstyle and fully covering costume. One head, whole hairstyle, no visible face, neutral gray background.","closed_eyes":"Same straight-on adult fictional character reference, no hair, both eyes naturally fully closed, mouth closed, original fully covering costume.","mouth_open":"Same straight-on adult fictional character reference, no hair, natural open ah mouth showing teeth and tongue, original fully covering costume."}
        if target:
            if target not in extra:raise ValueError("unknown reference target")
            if os.environ.get("FACE_RETRY_METHOD")=="original_conditioning":
                # Generate an independent view from the actual illustration,
                # rather than compounding errors in a prior synthetic frontal.
                # Keep the same safety checker and discard flagged output.
                extra={
                    "bald_side":"Single orthographic game character head reference. Rotate the original adult character to a true left-facing side profile. Keep the original high-collar uniform fully covering the torso. A smooth hairless scalp, entire skull, one visible eye, ear, nose silhouette, jaw and neck. Same illustrated style and facial proportions. Gray studio background.",
                    "bald_back":"Single orthographic rear-view game character head reference. Rotate the original adult character exactly 180 degrees. Smooth hairless scalp, entire back of skull, ears and neck above the original fully covering high-collar uniform. No face visible. Gray studio background.",
                    "hair_side":"Single left-facing orthographic profile of the original illustrated adult character. Preserve silver braided hairstyle, face proportions, and original high-collar uniform. Show whole skull, hair silhouette and one eye. Plain gray studio background.",
                    "hair_back":"Single exact rear view of the original illustrated adult character, preserve original silver braid, bun and loose locks and fully covering high-collar uniform. Whole head, hair and neck. No face visible. Plain gray studio background.",
                    "closed_eyes":"Single straight-on reference of the same original adult illustrated character with both eyelids fully closed and relaxed, original hairstyle and fully covering high-collar uniform, mouth closed, gray background."
                }
            tasks=[(target,extra[target])]
        # Resume a prior safe candidate without spending another 16 minutes
        # reproducing it. Validate source, model, digest and recorded screening.
        resume=os.environ.get("FACE_RESUME_REFERENCE_DIR")
        if resume:
            prev=Path(resume).resolve()
            pm=json.loads((prev/"reference_manifest.json").read_text())
            assert pm["source_sha256"]==audit["source_sha256"] and pm["model"]==audit["model"]
            entry=pm["cells"]["hair_front"];p=prev/"hair_front.png"
            assert entry["sha256"]==sha(p) and entry["safety_pass"] is True and entry["format_pose_candidate_pass"] is True
            dst=out/"hair_front.png";shutil.copyfile(p,dst)
            audit["cells"]["hair_front"]=dict(entry,resumed=True,identity_verified=False)
            accepted_front=dst
            if target:
                entry=pm["cells"]["bald_front"];p=prev/"bald_front.png"
                assert entry["sha256"]==sha(p) and entry["safety_pass"] is True and entry["format_pose_candidate_pass"] is True
                dst=out/"bald_front.png";shutil.copyfile(p,dst)
                audit["cells"]["bald_front"]=dict(entry,resumed=True,identity_verified=False)
            audit["resumed_from_run"]=os.environ.get("FACE_RESUME_RUN")
            audit["estimated_seconds_per_image"]=1005
            save()
        for i,(name,prompt) in enumerate(tasks):
            if name in audit["cells"]:continue
            if i and accepted_front is None:break
            if remain()<max(150,audit.get("estimated_seconds_per_image",1005 if i else 150)+60):
                audit["deferred_request"]=name;save();break
            t0=time.monotonic()
            input_path=(out/("hair_front.png" if name.startswith("hair_") else "bald_front.png")) if target else (out/"conditioning.png" if i==0 else accepted_front)
            if target and os.environ.get("FACE_RETRY_METHOD")=="original_conditioning":input_path=out/"conditioning.png"
            audit["reference_conditioning_method"]=os.environ.get("FACE_RETRY_METHOD","frontal_checkpoint")
            audit["active_request"]=name;audit["local_inference_calls"]+=1;save()
            with tempfile.TemporaryDirectory() as td:
                tmp=Path(td)/"candidate.png"
                cmd=[str(a.cli.resolve()),"--diffusion-model",str(paths[0]),"--llm",str(paths[1]),"--vae",str(paths[2]),"-r",str(input_path),"-p",prompt,"--cfg-scale","1.0","--sampling-method","euler","--steps","4","-W","512","-H","512","-t","4","--seed",str(4817+i),"-o",str(tmp)]
                print("P307 actual CPU inference",name,flush=True)
                try:
                    with (out/(name+"_inference.log")).open("w") as log:
                        proc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=remain())
                except subprocess.TimeoutExpired:
                    audit["deferred_request"]=name
                    audit["active_request"]=None
                    audit["deadline_reached"]=True
                    save();break
                if proc.returncode!=0 or not tmp.is_file():raise RuntimeError("FLUX inference failed: "+name+" exit "+str(proc.returncode))
                img=Image.open(tmp).convert("RGB")
                px=processor(images=[img],return_tensors="pt").pixel_values
                with torch.inference_mode():
                    _,flags=checker(images=np.array([np.asarray(img,dtype=np.float32)/255.0]),clip_input=px)
                if bool(flags[0]):
                    audit["cells"][name]={"status":"SAFETY_REJECTED","saved":False}
                    audit["active_request"]=None;save();break
                points=detect(img)
                entry=check(name if target else "bald_front",img,Image.open(input_path),points)
                if points is not None and not isinstance(points,str):
                    lp=out/(name+"_landmarks.json");lp.write_text(json.dumps({"landmarks":points.tolist()}));entry["landmarks_path"]=lp.name
                dst=out/(name+".png");img.save(dst)
                entry.update(status="CANDIDATE_ONLY",path=dst.name,sha256=sha(dst),safety_pass=True,identity_verified=False,prompt=prompt,conditioning_sha256=sha(input_path))
                audit["cells"][name]=entry
                if "landmarks_path" in entry:
                    lp=out/entry["landmarks_path"];ld=json.loads(lp.read_text());ld["source_sha256"]=entry["sha256"];lp.write_text(json.dumps(ld))
                audit["estimated_seconds_per_image"]=round(time.monotonic()-t0,2)
                if name=="hair_front" and entry["format_pose_candidate_pass"]:accepted_front=dst
                audit["active_request"]=None;save()
                pics=[("source",out/"conditioning.png")]+[(n,out/e["path"]) for n,e in audit["cells"].items() if "path" in e]
                sheet=Image.new("RGB",(512*len(pics),544),(25,25,25));d=ImageDraw.Draw(sheet)
                for j,(label,path) in enumerate(pics):
                    sheet.paste(Image.open(path).convert("RGB"),(j*512,0));d.text((j*512+8,520),label,fill="white")
                sheet.save(out/"ai_reference_review.jpg",quality=94)
        # Recompute landmarks for resumed candidates, so the Blender stage can verify their source hashes.
        for nm,e in audit["cells"].items():
            if e.get("resumed"):
                pts=detect(Image.open(out/e["path"]).convert("RGB"))
                if pts is not None and not isinstance(pts,str):
                    lp=out/(nm+"_landmarks.json");lp.write_text(json.dumps({"landmarks":pts.tolist(),"source_sha256":e["sha256"]}));e["landmarks_path"]=lp.name
                else:e["format_pose_candidate_pass"]=False
        audit["status"]="CHECKPOINT_SAVED_MORE_REFERENCES_NEEDED" if audit.get("deferred_request") else ("CANDIDATES_AWAIT_IDENTITY_REVIEW" if any("path" in e for e in audit["cells"].values()) else "NO_ADMISSIBLE_CANDIDATES")
        audit["active_request"]=None;save();print("P307",json.dumps(audit),flush=True)
        return 0 # benchmark executed, NOT production quality approval
    except Exception as exc:
        audit["status"]="BENCHMARK_FAILED";audit["failure_reason"]=str(exc);save();raise
if __name__=="__main__":sys.exit(main())
