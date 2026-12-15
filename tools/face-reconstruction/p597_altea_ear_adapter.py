"""P597 Altea ear attachment and hair edge repair, after P596 adapters.
Preserve head/jaw fit and source inputs; no changes to Lucia.
"""
from pathlib import Path
import ast
R=Path(__file__).resolve().parent
def patch(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
def save(p,s):
    ast.parse(s);p.write_text(s)
p=R/"p562_head.py";s=p.read_text()
# The source detector's convex hull includes surrounding cheek/neck pixels.
# Round and constrain that envelope in normalized source coordinates.
s=patch(s,'        mid=np.asarray(profile["ears"][label]["center"],float)','''        mid=np.asarray(profile["ears"][label]["center"],float)
        # The hull is an upper bound, not the actual pinna outline. Use
        # a periodic radial contour with tapered lower lobe and retain
        # independent left/right dimensions and source position.
        raw=poly-mid
        theta=np.arctan2(raw[:,1],raw[:,0])
        order=np.argsort(theta)
        aa=theta[order];rr=np.linalg.norm(raw[order],axis=1)
        t=np.linspace(-np.pi,np.pi,len(poly),endpoint=False)
        radii=np.interp(t,aa,rr,period=2*np.pi)
        radii=ndi.gaussian_filter1d(radii,2.,mode="wrap")
        # Smooth corners without replacing the subject with a stock ear.
        direction=np.column_stack((np.cos(t),np.sin(t)))
        taper=1-.12*np.clip(np.sin(t),0,1)**2
        poly=mid+direction*radii[:,None]*taper[:,None]*.88''')
# Eliminate the detached plate: hinge is a narrow rooted band and free
# tissue follows a smooth coherent carrier, not the whole side of skull.
s=patch(s,'    root=smooth_root(side,yy,zz);exact=exact_root(side,yy,zz)','''    root=smooth_root(side,yy,zz);exact=exact_root(side,yy,zz)
    # Use actual stock BVH ray intersections where available. The voxel
    # field can disagree with the regressed head near the ear attachment.
    for i in range(len(qgrid)):
        hit,_,_,_=stock_tree.ray_cast(Vector((side*2.,float(yy[i]),float(zz[i]))),Vector((-side,0.,0.)),4.)
        if hit is not None:exact[i]=hit.x
    root=exact.copy()''')
s=patch(s,'    attach=(1-ease((free-.06)/.21))*(1-lobe)','''    attach=(1-ease((free-.12)/.31))*(1-.85*lobe)
    # Lock the anterior edge below the skin, taper smoothly to free helix.
    attach=np.maximum(attach,(1-ease(free/.16))*.94)''')
s=patch(s,'    thickness=.006+.005*lobe+.003*(1-tgrid*tgrid)','''    thickness=.0035+.004*lobe+.003*(1-tgrid*tgrid)
    thickness*=.35+.65*np.sqrt(np.clip(1-tgrid**4,0,1))''')
s=patch(s,'    clearance=.0025+.0015*lobe','    clearance=.0015+.001*lobe')
s=patch(s,'        attached=side*root+.002','        attached=side*root-.0025')
# Bound the tilt and shifts which previously pushed the entire rim away
# from the head. Maintain measured frontal/diagonal evaluation.
s=patch(s,'for a0 in np.arange(-8,49,4) for s0 in (0,.006,.012) for l0 in (0,.005,.010)','for a0 in np.arange(-8,29,4) for s0 in (0,.003,.006) for l0 in (0,.003,.006)')
s=patch(s,'min(48,ang+4)','min(28,ang+4)')
# Use a dedicated neutral skin texture on the inner surface, not the
# external photograph (which otherwise duplicates the ear shadow).
s=patch(s,'    for surface in (outer,inner):','''    # Keep the outer photo, but remove isolated strongly red edge pixels
    # only at the outermost crop band (not natural concha color).
    rim=(ndi.distance_transform_edt(mask)<64)&(mask>0)
    rgbf=tex.astype(np.float32)
    red=rim&(rgbf[:,:,0]-rgbf[:,:,1]>65)&(rgbf[:,:,0]-rgbf[:,:,2]>50)
    if red.any():
        med=ndi.median_filter(tex,size=(9,9,1))
        tex[red]=med[red]
        Image.fromarray(tex).save(path)
        for node in m.node_tree.nodes:
            if node.type=="TEX_IMAGE":node.image.reload();node.image.pack()
    for surface in (outer,inner):''')
s=patch(s,'    add(ob,col)\n    part_stats["ear_"+label]', '''    # The ear back and rim are separate material regions, not duplicate
    # copies of the external ear photograph. Use neutral nearby skin.
    ear_back=bpy.data.materials.new("P597_ear_back_"+label)
    ear_back.use_nodes=True
    bs=ear_back.node_tree.nodes.get("Principled BSDF")
    tone=np.clip(np.asarray(neutral,float),0,1)
    linear=np.where(tone<=.04045,tone/12.92,((tone+.055)/1.055)**2.4)
    bs.inputs["Base Color"].default_value=(*linear.tolist(),1.)
    bs.inputs["Roughness"].default_value=.72
    ob.data.materials.append(ear_back)
    # BMesh preserves vertex order here only through original construction;
    # classify polygons from their vertex-index set before reordering is
    # unnecessary: the outer and inner rings are spatially paired.
    outer_tree=__import__("scipy.spatial",fromlist=["cKDTree"]).cKDTree(outer_xyz)
    inner_tree=__import__("scipy.spatial",fromlist=["cKDTree"]).cKDTree(inner_xyz)
    pp_poly=np.array([tuple(f.center) for f in ob.data.polygons])
    od,_=outer_tree.query(pp_poly);idist,_=inner_tree.query(pp_poly)
    for f,backside in zip(ob.data.polygons,idist<od):
        if backside:f.material_index=1
    add(ob,col)
    part_stats["ear_"+label]''')
# Avoid rear seam sampling wrap artifacts by keeping UV within one period:
# glTF texture default repeat handles the existing duplicated UVs.
save(p,s)
# Hair: preserve all existing volume and expand source-supported side/nape
# shell modestly, avoiding the actual ear. Preserve brow/face clearance.
p=R/"p562_hair.py";s=p.read_text()
s=patch(s,'(distance<=.019*H)','(distance<=.028*H)')
s=patch(s,'np.minimum(.019*H-distance.ravel()[ix],distance.ravel()[ix])','np.minimum(.028*H-distance.ravel()[ix],distance.ravel()[ix])')
s=patch(s,'(z>ec[2]+.045*H)','(z>ec[2]-.055*H)')
s=patch(s,'(gap<=.028*H)','(gap<=.036*H)')
# Keep sharper side/nape boundaries; less blanket smoothing.
s=patch(s,'rounded=ndi.gaussian_filter(field,2.5)','rounded=ndi.gaussian_filter(field,1.65)')
save(p,s)
print("P597_EAR_HAIR_READY",flush=True)
