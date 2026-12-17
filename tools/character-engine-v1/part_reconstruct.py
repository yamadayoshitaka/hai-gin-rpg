"""Build separate provisional part meshes from registered four-view masks.
Visible observations are not complete silhouettes when occluded; no automatic acceptance.
"""
import argparse, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from engine import VIEWS,bbox,volume,surface_nets,tetra_surface,nonmanifold_count,raster,iou,write,validate,digest

def reconstruct(manifest,analysis_dir,out):
    manifest=Path(manifest);analysis_dir=Path(analysis_dir);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    m=json.loads(manifest.read_text());validate(m)
    a=json.loads((analysis_dir/'analysis.json').read_text())
    if a['source_sha256']!=digest(manifest.parent/m['source']['image']):raise ValueError('analysis/source mismatch')
    n=m.get('settings',{}).get('resolution',160);height=m.get('body',{}).get('height_m',1.7)
    span=n-1-2*max(4,round(n*.04));center=(n-1)/2;ground=n-1-max(4,round(n*.04))
    yy,xx=np.mgrid[:n,:n];parts=[];audit=[]
    for p in m.get('parts',[]):
        fields={};masks={};reason=None
        for k in VIEWS:
            v=a['views'][k];proj=v['projection']
            maskpath=None
            if k in p.get('source_masks',{}):maskpath=manifest.parent/p['source_masks'][k]
            elif 'semantic_label' in p:
                label=v['semantic_predictions'].get(p['semantic_label'])
                if label:maskpath=analysis_dir/'analysis'/label['mask_file']
            if maskpath is None:reason=f'{k}: no registered part mask';break
            mask=np.asarray(Image.open(maskpath).convert('L'))>127
            expected=tuple(reversed(v['native_shape_px']))
            if mask.shape!=expected:reason=f'{k}: mask size mismatch';break
            outer=np.asarray(Image.open(analysis_dir/'analysis'/f'{k}_native.png').convert('RGBA'))[:,:,3]>127
            if (mask&~outer).sum()>max(3,.03*mask.sum()):reason=f'{k}: mask outside observed person';break
            sx=(xx-center)/proj['pixels_to_grid']+proj['origin_crop_x'];sy=(yy-ground)/proj['pixels_to_grid']+proj['ground_crop_y']
            norm=ndi.map_coordinates(mask.astype(float),[sy,sx],order=0,mode='constant',cval=0)>0.5
            if norm.sum()<6:reason=f'{k}: insufficient visible support';break
            masks[k]=norm;fields[k]=(ndi.distance_transform_edt(norm)-ndi.distance_transform_edt(~norm)).astype(np.float32)
        if reason:
            audit.append({'id':p['id'],'state':'blocked','reason':reason});continue
        phi=volume(fields,0,.45)
        try:pts,faces=surface_nets(phi)
        except ValueError as e:audit.append({'id':p['id'],'state':'blocked','reason':str(e)});continue
        if nonmanifold_count(faces):pts,faces=tetra_surface(phi)
        z,y,x=pts.T;verts=np.stack([center-x,y-center,ground-z],axis=1)*height/span
        sc={k:iou(raster(pts,faces,n,k),masks[k]) for k in VIEWS}
        material=p.get('material',{'base_color':'#888888'})
        if 'base_color' not in material:material={**material,'base_color':'#888888'}
        parts.append({'id':p['id'],'kind':p['kind'],'parent_id':p.get('parent_id'),'vertices':verts.round(7).tolist(),'faces':faces.tolist(),'material':material,'provenance':'four_visible_part_masks_not_occlusion_complete'})
        audit.append({'id':p['id'],'state':'candidate','iou_visible_masks':sc,'invalid_edges':nonmanifold_count(faces),'occlusion_complete':False})
    write(out/'legacy_geometry.json',{'parts':parts,'unsupported':[],'auto_register':False})
    write(out/'part_audit.json',{'source_sha256':a['source_sha256'],'parts':audit,'generated':len(parts),'auto_register':False})
    return len(parts)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('manifest',type=Path);ap.add_argument('--analysis',required=True,type=Path);ap.add_argument('--out',required=True,type=Path);ap.add_argument('--blender',default='blender');a=ap.parse_args()
    if reconstruct(a.manifest,a.analysis,a.out):
        subprocess.run([a.blender,'-b','-t','4','--python-exit-code','1','-P',str(Path(__file__).with_name('legacy_export.py')),'--',str(a.out.resolve())],check=True,timeout=180)
        (a.out/'legacy_candidate.glb').replace(a.out/'part_candidates.glb')
