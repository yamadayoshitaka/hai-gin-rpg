from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py");s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b,1)
replace('        Image.fromarray(np.uint8(pm)*255).save(O/(n+"_registered_mask.png"))','''        polar[n]["rgb"]=cv2.warpAffine(g,tf,(b.shape[1],b.shape[0]),flags=cv2.INTER_LINEAR)
        polar[n]["ribbon"]=cv2.warpAffine((blue(g)&gm).astype(np.uint8),tf,(b.shape[1],b.shape[0]),flags=cv2.INTER_NEAREST)>0
        Image.fromarray(np.uint8(pm)*255).save(O/(n+"_registered_mask.png"))''')
# Do not serialize added image arrays into the registration audit.
replace('if k not in ("mask","distance")','if k not in ("mask","distance","rgb","ribbon")')
replace('    flow=runpy.run_path("tools/face-reconstruction/p440_curve_groom.py")','''    projection=runpy.run_path("tools/face-reconstruction/p441_projection.py")
    projector=projection["Projector"](views,polar)
    refob=projector.reference(scene,skin,O,A)
    p440["render"](scene,O,montage,"projected_scalp",[refob])
    refob.hide_render=True;refob.hide_set(True)
    flow=runpy.run_path("tools/face-reconstruction/p441_card_groom.py")''')
replace('flow["build"](scene,head,neutral,views,polar,load,mask,blue,O,A,save)','flow["build"](scene,head,neutral,views,polar,load,mask,blue,O,A,save,projector)')
replace('    p440["render"](scene,O,montage,"hair_only",parts)','''    projector.finish(parts,O,A)
    p440["render"](scene,O,montage,"hair_only",parts)
    p440["render"](scene,O,montage,"assembly")''')
replace('A["p440_outputs"]=["p440_face_review.jpg","p440_hair_only_review.jpg"]','A["p441_outputs"]=["p440_face_review.jpg","p440_projected_scalp_review.jpg","p440_hair_only_review.jpg","p440_assembly_review.jpg"]')
replace('"p440_visual_candidate_INCOMPLETE.blend"','"p441_visual_candidate_INCOMPLETE.blend"')
p.write_text(s)
for f in (p,Path("tools/face-reconstruction/p441_projection.py"),Path("tools/face-reconstruction/p441_card_groom.py")):py_compile.compile(str(f),doraise=True)
print("P441 six-view projected scalp and Bezier quad-card visual trial installed")
