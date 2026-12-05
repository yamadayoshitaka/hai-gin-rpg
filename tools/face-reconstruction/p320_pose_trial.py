"""Image-driven facial motion experiment on the initial hull, not an anatomical rig."""
import json,math
import numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
from mathutils import Vector
from p314_hull_math import SCALE
import bpy
STABLE=[33,263,133,362,6,168,197,195,4]
MOUTH=[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146,78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95,152,199]
FACE=MOUTH+[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7,362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382,70,63,105,66,107,55,65,52,53,46,336,296,334,293,300,276,283,282,295,285,50,101,118,119,330,347,348,349]
def align(x,y,ids=STABLE):
    a=x[ids];b=y[ids];ac=a.mean(0);bc=b.mean(0);A=a-ac;B=b-bc;u,s,v=np.linalg.svd(A.T@B);R=u@v
    if np.linalg.det(R)<0:u[:,-1]*=-1;R=u@v
    scale=np.sum((A@R)*B)/max(np.sum(A*A),1e-9)
    return (x-ac)@R*scale+bc
def apply(head,verts,normals,cal,cut,m,root,out,sc,cam,center,audit,save):
    report={'status':'REVIEW_ONLY','missing':[],'target_motion':{},'independent_eye_mouth_anatomy':False,'voice_sync':False}
    audit['pose_trial']=report
    def points(e):
        if not e.get('landmarks_path'):return None
        return np.asarray(json.loads((root/e['landmarks_path']).read_text())['points'])[:468,:2]
    neutral=points(m['cells']['bald_front']);hair=points(m['cells']['hair_front'])
    if neutral is None or hair is None:report['status']='NO_NEUTRAL_LANDMARKS';save();return
    base=head.shape_key_add(name='Basis');keys=[]
    xy=np.stack([cal['cx']+cal['pixels_per_unit']*verts[:,0],cal['top']-cal['pixels_per_unit']*verts[:,2]],axis=1)
    front=np.clip(-normals[:,1],0,1)**2
    # Limit deformation to frontal face; the rear and independent hair are untouched.
    for name,e in m['pose_targets'].items():
        p=points(e)
        if p is None:report['missing'].append(name);continue
        pp=align(p,hair);pp=align(pp,neutral);baseline=align(hair,neutral);delta=pp-baseline
        ids=MOUTH if name in ('A','I','U','E','O') else FACE
        dist,idx=cKDTree(neutral[ids]).query(xy,k=4);w=1/np.maximum(dist,1.)**2
        dd=(delta[np.asarray(ids)[idx]]*w[:,:,None]).sum(1)/w.sum(1)[:,None]
        influence=np.exp(-(dist[:,0]/24.)**2)*front
        move=np.clip(dd,-35,35)*influence[:,None]/cal['pixels_per_unit']*SCALE
        if np.max(np.linalg.norm(move,axis=1))<.0001:report['missing'].append(name);continue
        k=head.shape_key_add(name=name);keys.append((name,k))
        for i,v in enumerate(k.data):
            v.co=base.data[i].co+Vector((float(move[i,0]),0.,-float(move[i,1])))
        report['target_motion'][name]={'max_displacement_m':float(np.max(np.linalg.norm(move,axis=1))),'source_sha256':e['sha256'],'estimated_2d_target':True}
    if keys:
        sheet=Image.new('RGB',(2048,512*math.ceil(len(keys)/4)),(32,32,32));draw=ImageDraw.Draw(sheet)
        cam.location=center+Vector((0,-1.5,0));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        for i,(name,k) in enumerate(keys):
            for _,other in keys:other.value=0
            k.value=1;bpy.context.view_layer.update()
            path=out/('pose_'+name+'.jpg');sc.render.filepath=str(path);bpy.ops.render.render(write_still=True);sheet.paste(Image.open(path),(i%4*512,i//4*512));draw.text((i%4*512+12,i//4*512+12),name+' / trial',fill='white')
            sheet.save(out/'pose_review.jpg',quality=94);k.value=0
        owner=head.data.shape_keys;owner.animation_data_create()
        for name,k in keys:
            act=bpy.data.actions.new(name);owner.animation_data.action=act
            for frame,val in [(1,0),(8,1),(16,0)]:k.value=val;k.keyframe_insert(data_path='value',frame=frame)
            owner.animation_data.action=None;track=owner.animation_data.nla_tracks.new();track.name=name;track.strips.new(name,1,act);k.value=0
    report['created_count']=len(keys);report['status']='LANDMARK_MORPH_TRIAL_ONLY';save()
