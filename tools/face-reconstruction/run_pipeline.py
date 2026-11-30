"""Restore and execute the tested four-view P22 pipeline from its standalone archive.
python tools/face-reconstruction/run_pipeline.py P22_face_reconstruction_tool.zip WORKDIR
Requires numpy scipy scikit-image opencv-python pillow trimesh numba.
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import zipfile

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=pathlib.Path)
    p.add_argument("workdir",type=pathlib.Path)
    p.add_argument("--refine-only",action="store_true",help="Reuse existing P21 GLBs in workdir")
    args=p.parse_args()
    root=args.workdir.resolve()
    root.mkdir(parents=True,exist_ok=True)
    required=("P19_four_view_reference_master.zip","p20_reconstruct.py","P21/refine_p21.py","P22/refine_p22.py")
    with zipfile.ZipFile(args.archive) as z:
        for name in required:
            target=root/name
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(name) as source, target.open("wb") as out:
                shutil.copyfileobj(source,out)
    stages=[]
    if not args.refine_only:
        stages += [[root/"p20_reconstruct.py",root/"P19_four_view_reference_master.zip",root/"P20"],[root/"P21/refine_p21.py",root]]
    stages.append([root/"P22/refine_p22.py",root])
    for command in stages:
        subprocess.run([sys.executable,*map(str,command)],cwd=root,check=True)
    report=json.loads((root/"P22/audit.json").read_text(encoding="utf-8"))
    for name in ("commander-male","garan","shion"):
        row=report[name]
        assert row["watertight"] and len(row["iterations"])==10
        assert row["final_roughness_px"]<=row["initial_roughness_px"]
        assert all(row["final_iou"][k]>=v-.018-1e-8 for k,v in row["initial_iou"].items())
        assert (root/"P22"/(name+"_P22_refined.glb")).is_file()
    print("P22 structural/geometry checks complete; visual approval remains required.")
if __name__=="__main__":
    main()
