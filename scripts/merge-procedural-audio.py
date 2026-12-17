"""Merge generated ambience into the build inventory without claiming license approval."""
import json
import pathlib
import shutil
import subprocess
import tempfile
import math

def main():
    out = pathlib.Path("generated/audio")
    index = out / "audio-assets.json"
    approved = json.loads(index.read_text())
    specs = json.loads(pathlib.Path("data/procedural-ambience-master.json").read_text())
    with tempfile.TemporaryDirectory() as temp:
        temp = pathlib.Path(temp)
        subprocess.run(["python3","scripts/generate-procedural-ambience.py","data/procedural-ambience-master.json",str(temp)],check=True)
        inventory = json.loads((temp/"procedural-inventory.json").read_text())
        by_id = {x["id"]:x for x in inventory}
        pending = {}
        for spec in specs:
            ident = spec["id"]
            if ident in approved or ident in pending or (out/(ident+".ogg")).exists():
                raise ValueError("Duplicate audio ID: "+ident)
            item = by_id[ident]
            target = temp/(ident+".ogg")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(temp/item["file"]),"-c:a","libvorbis","-q:a","4","-ar","22050","-ac","1",str(target)],check=True)
            duration = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(target)],text=True))
            if not math.isfinite(duration) or abs(duration-item["durationSeconds"])>=0.1 or target.stat().st_size<=0:
                raise ValueError("Invalid audio: "+ident)
            pending[ident] = {"url":(out/target.name).as_posix(),"category":spec["category"],"duration":duration,"loop":item["loop"],"loopStart":0,"loopEnd":duration,"volume":1,"source":"procedural","licenseStatus":"project_generated_pending_policy_review","scope":spec["scope"],"event":spec["event"]}
        for ident in pending:
            shutil.copyfile(temp/(ident+".ogg"),out/(ident+".ogg"))
        combined = {**approved,**pending}
        staged = out/"audio-build-inventory.tmp"
        staged.write_text(json.dumps(combined,ensure_ascii=False,indent=2))
        staged.replace(out/"audio-build-inventory.json")
        print(f"Combined {len(combined)} assets ({len(approved)} approved, {len(pending)} pending policy review)")

if __name__ == "__main__":
    main()
