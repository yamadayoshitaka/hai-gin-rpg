"""Runtime adapters for proven Blender consumers, scoped to this run.
The successful Lucia source files are not modified on GitHub.
"""
from pathlib import Path
import ast

ROOT=Path(__file__).resolve().parent
def change(s,a,b):
    assert s.count(a)==1,("adapter anchor mismatch",a[:100],s.count(a))
    return s.replace(a,b,1)
def write(name,s):
    ast.parse(s)
    p=ROOT/("p562_"+name+".py")
    p.write_text(s)

s=(ROOT/"p516_assy.py").read_text()
# P589 already renamed the lip sampler to avoid shadowing the source profile.
if "def profile(v):" in s:
    s=change(s,"def profile(v):","def mesh_profile(v):")
    s=change(s,"cur=profile(v);m=active>.75","cur=mesh_profile(v);m=active>.75")
else:
    assert s.count("def sampled_lip_profile(v):")==1
    assert s.count("cur=sampled_lip_profile(v);m=active>.75")==1
    print("P562_COMPAT: existing sampled_lip_profile retained",flush=True)
# The old P516 used Lucia-specific cheek carrier dimensions. Keep the
# continuous-section reconstruction, derive its carrier from side evidence.
s=change(s,"carrier=PchipInterpolator(knots,guide,extrapolate=True)(np.clip(zrow,knots[0],knots[-1]))",
"""if profile and profile.get("source_estimated"):
    # Broad cheek carrier from this subject's observed sagittal extrema.
    carrier=np.maximum(yf,gaussian_filter1d(yf,8.,mode="nearest"))
else:
    carrier=PchipInterpolator(knots,guide,extrapolate=True)(np.clip(zrow,knots[0],knots[-1]))""")
s=change(s,"concha=.004*np.exp(-((qgrid[:,0]-199)/9)**2-((qgrid[:,1]-199)/15)**2)",
"""if profile and profile.get("source_estimated"):
        dims=np.maximum(np.ptp(poly,axis=0),1.)
        concha=.004*np.exp(-((qgrid[:,0]-mid[0])/(.26*dims[0]))**2-((qgrid[:,1]-mid[1])/(.24*dims[1]))**2)
    else:
        concha=.004*np.exp(-((qgrid[:,0]-199)/9)**2-((qgrid[:,1]-199)/15)**2)""")
s=change(s,"zq=np.linspace(-.88,-.37,2561)",
"""if profile and profile.get("source_estimated"):
    pp0=np.asarray(nose_outline_px+lip_outline_px,float)
    zz0=.05-pp0[:,1]/383*1.1
    zq=np.linspace(max(-.99,float(zz0.min())-.04),min(-.02,float(zz0.max())+.04),2561)
else:
    zq=np.linspace(-.88,-.37,2561)""")
s=change(s,'"part_traces_manual_from_registered_source":True','"part_traces_manual_from_registered_source":not bool(profile and profile.get("source_estimated"))')
write("head",s)

s=(ROOT/"p527_carve.py").read_text()
s=change(s,'clean_sheet=Image.open(I/"hair_sheet_original.png").convert("RGB")','clean_sheet=None if all("raw_source_path" in v for v in manifest["slots"].values()) else Image.open(I/"hair_sheet_original.png").convert("RGB")')
s=change(s,'alpha=cv2.resize(a[:,:,3],wh,interpolation=cv2.INTER_LINEAR);mask=alpha>=128',
"""if r0.get("working_rgba"):
        ai=np.asarray(Image.open(r0["working_rgba"]).convert("RGBA"))
        assert max(ai.shape[:2])==4096
        wh=(ai.shape[1],ai.shape[0]);alpha=ai[:,:,3]
    else:alpha=cv2.resize(a[:,:,3],wh,interpolation=cv2.INTER_LINEAR)
    mask=alpha>=128""")
s=change(s,'row,col=r0["sheet_cell"];SW,SH=clean_sheet.size\n    cell=clean_sheet.crop((round(col*SW/5),round(row*SH/2),round((col+1)*SW/5),round((row+1)*SH/2)))\n    raw=np.array(cell)',
"""row,col=r0["sheet_cell"]
    if r0.get("raw_source_path"):
        raw=np.asarray(Image.open(r0["raw_source_path"]).convert("RGB")).copy()
    else:
        SW,SH=clean_sheet.size
        cell=clean_sheet.crop((round(col*SW/5),round(row*SH/2),round((col+1)*SW/5),round((row+1)*SH/2)))
        raw=np.array(cell)""")
s=change(s,"ribbon,detail,part_recognition[n]=hair_regions(raw,good)",
"""ribbon,detail,part_recognition[n]=hair_regions(raw,good)
    if "hair/ribbon" in cfg.get("absent_accessories",[]):
        ribbon=np.zeros_like(ribbon,dtype=bool)""")
write("hair",s)

s=(ROOT/"p528_face_motion.py").read_text()
start=s.index('audio=Path(voice_cfg["audio"]')
end=s.index("# Export exactly the neutral basis",start)
old=s[start:end]
s=s[:start]+"""if not voice_cfg.get("audio"):
    # No character-specific speech is registered. Export morph controls
    # and an explicit silent test sequence, never another character's audio.
    audio_sha=None;duration=0.;timings=[]
    (O/"P528_speech_timeline.json").write_text(json.dumps({"audio":None,"mode":"unregistered; no speech sync","frames":[]},indent=2))
else:
"""+''.join("    "+l if l.strip() else l for l in old.splitlines(True))+s[end:]
s=change(s,'"speech_mode":"timed phonemes" if timings else "amplitude only"','"speech_mode":"timed phonemes" if timings else ("amplitude only" if audio_sha else "no registered audio")')
write("face",s)
print("P562_RUNTIME_ADAPTERS_READY",flush=True)
