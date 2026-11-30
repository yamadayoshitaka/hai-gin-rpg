"""Execute the self-contained P26 archive. Python dependencies: numpy scipy scikit-image opencv-python pillow trimesh numba.
Usage: python run_p26.py P26_face_pipeline_master.zip WORKDIR
This does not deploy or certify appearance.
"""
import json,sys,zipfile,pathlib,subprocess,shutil
def main():
    archive,work=map(pathlib.Path,sys.argv[1:])
    work=work.resolve()
    work.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for member in z.infolist():
            dest=(work/member.filename).resolve()
            if not dest.is_relative_to(work): raise ValueError("Unsafe path")
            if member.is_dir(): dest.mkdir(parents=True,exist_ok=True); continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(member) as src,dest.open("wb") as out: shutil.copyfileobj(src,out)
    for name in ("commander-male","garan","shion"):
        subprocess.run([sys.executable,str(work/"P26/build_p26.py"),str(work),name],check=True)
        audit=json.loads((work/"P26"/(name+"_audit.json")).read_text())
        assert len(audit["iterations"])==100
        assert audit["hair_parts"]>=8 and audit["animations"]==12
        assert audit["neck_crossing_edges"]>=6
        assert all(a>=b-.006-1e-8 for a,b in zip(audit["final_iou"],audit["initial_iou"]))
        assert (work/"P26"/(name+"_P26_talk.glb")).is_file()
    print("Structural checks complete; browser and visual verification still required.")
if __name__=="__main__": main()
