"""Install 4K final review into the existing P456 Blender pipeline.
The calibrated baseline reconstruction is retained, not relabeled as 4K.
"""
from pathlib import Path
import py_compile
d=Path("tools/face-reconstruction")
p=d/"p417_groom_trial.py";s=p.read_text()
anchor='        polar[n]["rgb"]=cv2.warpAffine(g,tf,(b.shape[1],b.shape[0]),flags=cv2.INTER_LINEAR)'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n        polar[n]["p457_native_groom_affine"]=tf.tolist()')
p.write_text(s);py_compile.compile(str(p),doraise=True)
p=d/"p449_independent_planes.py";s=p.read_text()
anchor='    results=[];hair=[];overlays=[];compare=[];metrics={}'
assert s.count(anchor)==1
s=s.replace(anchor,'''    runpy.run_path("tools/face-reconstruction/p457_4k_blender_review.py")["run"](scene,parts,records,faces,tree,H,sources,original_sources,views,polar,bow,render,white,black,O,A,montage,save)
'''+anchor)
p.write_text(s);py_compile.compile(str(p),doraise=True)
py_compile.compile(str(d/"p457_4k_blender_review.py"),doraise=True)
print("P457: 4K registered source, actual native 4K Blender render and corrective candidate enabled")
