"""Apply validated numeric changes to a R12 neutral GLB; export real GLB and actual settings."""
import sys,json,io,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label,gaussian_filter1d,map_coordinates
from audit_anatomy_glb_v4 import glb,read
from numeric_core import pack,directions
import appearance_materials
from check_oral_r10 import inspect_meshes
def image_from(d,b,index):
 v=d['bufferViews'][d['images'][index]['bufferView']];o=v.get('byteOffset',0);return Image.open(io.BytesIO(bytes(b[o:o+v['byteLength']]))).convert('RGB')
def add_image(d,b,i,im,name="R12_numeric_iris_atlas"):
 stream=io.BytesIO();im.save(stream,format='PNG',compress_level=4);by=stream.getvalue();b.extend(b'\0'*(-len(b)%4));offset=len(b);b.extend(by);vi=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(by)});d['images'][i]['bufferView']=vi;d['images'][i]['name']=name
def eye_atlas(d,b,buf,values):
 mat=next(m for m in d['materials'] if m['name']=='Eye_PhotoTexture');i=d['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']]['source'];im=image_from(d,b,i);rgb=np.asarray(im,float);a=rgb.copy();h,w=rgb.shape[:2];Y,X=np.mgrid[:h,:w];lum=rgb.mean(-1);report={}
 for side in ['L','R']:
  # Anatomical eye identity from actual UV bounds + the embedded iris atlas.
  # The R11 eye atlas has separated eye islands; sample the darkest connected
  # pupil inside the middle of each eye's UV box.
  node=next(n for n in d['nodes'] if n['name']=='Eyeball_'+side);p=d['meshes'][node['mesh']]['primitives'][0];uv=read(d,b,p['attributes']['TEXCOORD_0']);lo=uv.min(0)*[w,h];hi=uv.max(0)*[w,h];mid=(lo+hi)/2;span=(hi-lo)*.37
  roi=(abs(X-mid[0])<span[0])&(abs(Y-mid[1])<span[1]);dark=roi&(lum<26)
  lab,n=label(dark);counts=np.bincount(lab.ravel());counts[0]=0
  if counts.max()<10:raise ValueError('Pupil segmentation failed for '+side)
  yy,xx=np.nonzero(lab==counts.argmax());cx=float(xx.mean());cy=float(yy.mean());rp=float(np.sqrt(len(xx)/np.pi))
  rad=np.hypot(X-cx,Y-cy);bins=np.rint(rad).astype(int);bc=np.bincount(bins.ravel());profile=np.bincount(bins.ravel(),weights=lum.ravel())/np.maximum(bc,1);profile=gaussian_filter1d(profile,2.)
  low=int(rp*1.7);high=int(min(span)*.95);grad=np.gradient(profile);ri=float(low+np.argmax(grad[low:high])) if high>low else rp*3.1
  if not (1.6*rp<ri<5.5*rp):raise ValueError('Iris radius unreliable '+side+': '+str((rp,ri)))
  rs=ri*values['iris_scale_'+side];ps=min(rs*.70,rp*values['pupil_scale_'+side]);dx=values['iris_x_'+side]*w;dy=values['iris_y_'+side]*h
  newrad=np.hypot(X-(cx+dx),Y-(cy+dy));sa=np.maximum(newrad,1e-9);ux=(X-cx-dx)/sa;uy=(Y-cy-dy)/sa
  outer=ri*1.50+max(abs(dx),abs(dy));rr=np.interp(newrad,[0,ps,rs,outer],[0,rp,ri,outer])
  strength=np.clip((outer-newrad)/max(outer-rs,1e-9),0,1);sx=(cx+ux*rr)*strength+X*(1-strength);sy=(cy+uy*rr)*strength+Y*(1-strength)
  # For the whole iris/pupil center and size adjustment use the complete radial map;
  # outside the iris taper the shift back to untouched sclera.
  mask=newrad<outer
  pix=np.stack([map_coordinates(rgb[:,:,k],[sy[mask],sx[mask]],order=1,mode='nearest') for k in range(3)],axis=-1)
  qrad=newrad[mask];tone=np.clip((qrad-ps)/max(.10*rs,1),0,1)*np.clip((rs-qrad)/max(.12*rs,1),0,1)
  f=np.array([values['iris_red_'+side],values['iris_green_'+side],values['iris_blue_'+side]])*values['iris_light_'+side];pix*=1+tone[:,None]*(f-1)
  a[mask]=np.clip(pix,0,255);report[side]={'center_px':[cx,cy],'iris_radius_px':ri,'pupil_radius_px':rp,'applied_iris_radius_px':rs,'applied_pupil_radius_px':ps,'center_offset_uv':[values['iris_x_'+side],values['iris_y_'+side]]}
 add_image(d,buf,i,Image.fromarray(a.astype(np.uint8)));return report
def run(src,profile,dst,report):
 d,b=glb(src);buf=bytearray(b);schema=d['extras']['v4_numeric_schema'];defs=dict(schema['controls']);appearance_defs=appearance_materials.specs(d);defs.update(appearance_defs);pp=json.loads(Path(profile).read_text());provided=pp.get('values',pp);base=pp.get('identity_weights',{}) if 'values' in pp else {}
 if set(provided)-set(defs):raise ValueError('Unknown control '+str(set(provided)-set(defs)))
 values={k:a['default'] for k,a in defs.items()}
 for k,v in provided.items():
  a=defs[k]
  if not isinstance(v,(float,int)) or not math.isfinite(v) or not a['min']<=v<=a['max']:raise ValueError('Out of range '+k)
  values[k]=float(v)
 meshes={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n}
 # Validate real target bindings, including finite POSITION deltas.
 for k,a in defs.items():
  if a["type"]!="morph":continue
  if not a.get("nodes") or len(a.get("targets",[]))!=2 or len(set(a["targets"]))!=2:raise ValueError("Invalid morph binding "+k)
  for n in a["nodes"]:
   if n not in meshes:raise ValueError("Missing morph mesh "+k+":"+n)
   m=meshes[n];names=m.get("extras",{}).get("targetNames",[])
   if len(m["primitives"])!=1:raise ValueError("Unsupported multi-primitive morph mesh "+n)
   p=m["primitives"][0]
   for target in a["targets"]:
    if names.count(target)!=1:raise ValueError("Missing or duplicate morph target "+k+":"+n+":"+target)
    j=names.index(target)
    if j>=len(p.get("targets",[])) or "POSITION" not in p["targets"][j]:raise ValueError("Missing POSITION morph "+target)
    acc=d["accessors"][p["targets"][j]["POSITION"]];baseacc=d["accessors"][p["attributes"]["POSITION"]]
    if acc["count"]!=baseacc["count"] or acc["type"]!="VEC3":raise ValueError("Morph topology mismatch "+target)
    if k in provided:
     delta=read(d,b,p["targets"][j]["POSITION"])
     if not np.isfinite(delta).all():raise ValueError("Nonfinite morph "+target)
 allnames=set(k for m in meshes.values() for k in m.get('extras',{}).get('targetNames',[]))
 if set(base)-allnames:raise ValueError('Unknown base identity weights')
 if any(not isinstance(q,(float,int)) or not math.isfinite(q) or not 0<=q<=1 for q in base.values()):raise ValueError('Invalid base weights')
 data={}
 # Preserve the independent requested controls, but keep the lower face/teeth
 # envelope safe by limiting only mouth/contour changes when needed.
 lower_targets=set(t for k,a in defs.items() if k in provided and a['group'] in ('輪郭','口') and a['type']=='morph' for t in a['targets'])
 for n,m in meshes.items():
  p=m['primitives'][0];names=m.get('extras',{}).get('targetNames',[]);weights=np.array([base.get(k,float(m.get('weights',[0.]*len(names))[j])) for j,k in enumerate(names)]);requested=weights.copy()
  for k,v in provided.items():
   a=defs[k]
   if a['type']!='morph' or n not in a['nodes']:continue
   neg,pos=a['targets'];requested[names.index(neg)]=max(-v,0);requested[names.index(pos)]=max(v,0)
  if not len(names):continue
  q=read(d,b,p['attributes']['POSITION']).astype(float);tri=read(d,b,p['indices']).reshape(-1,3).astype(int);q0=q.copy();delta=np.zeros_like(q);lower_delta=np.zeros_like(q);lower_idx=np.array([k in lower_targets for k in names])
  for j,k in enumerate(names):
   if weights[j] or requested[j]!=weights[j]:
    dd=read(d,b,p['targets'][j]['POSITION']);q0+=weights[j]*dd;delta+=(requested[j]-weights[j])*dd
    if lower_idx[j]:lower_delta+=(requested[j]-weights[j])*dd
  cr,ar=directions(tri,q);valid=ar>5e-11;data[n]=(m,names,weights,requested,q0,delta,tri,cr,ar,valid,lower_delta,lower_idx)
 def assess(f,lf):
  bad={};mi=1.
  for n,(m,names,w,r,q0,d0,t,cr,ar,ok,ld,li) in data.items():
   new=q0+(d0+ld*(lf-1))*f;nc,nar=directions(t,new);rev=int(((cr[ok]*nc[ok]).sum(1)<0).sum());ratio=float((nar[ok]/ar[ok]).min()) if ok.any() else 1.;mi=min(mi,ratio)
   if rev or ratio<.32:bad[n]={'reversals':rev,'minimum_area_ratio':ratio}
  return bad,mi
 def effective_mesh(f,lf,n):
  if n in data:
   m,names,w,r,q0,d0,t,cr,ar,ok,ld,li=data[n];return q0+(d0+ld*(lf-1))*f,t
  m=meshes[n];p=m['primitives'][0];return read(d,b,p['attributes']['POSITION']).astype(float),read(d,b,p['indices']).reshape(-1,3)
 def exterior(f,lf):
  return inspect_meshes(lambda n:effective_mesh(f,lf,n),meshes)
 f=1.;lf=1.;bad,mi=assess(f,lf)
 while bad and f>.05:f*=.8;bad,mi=assess(f,lf)
 if bad:raise RuntimeError('Combined morphs violate guard: '+str(bad))
 dental_report=None
 if schema.get("compatibility_extension")=="face-controls-v4-dense":
  from dental_surface_v4 import place
  dental_report=place(lambda n:effective_mesh(f,lf,n),meshes)
  oral=dental_report["after"];trials=[{"lower_face_scale":lf,"external_teeth":oral,"method":"exact_sampled_front_rays_and_rigid_row_attachment"}]
 else:
  oral=exterior(f,lf);trials=[{'lower_face_scale':lf,'external_teeth':oral}]
  while oral and lf>.025:
   lf*=.75;oral=exterior(f,lf);trials.append({'lower_face_scale':lf,'external_teeth':oral})
  if oral:
   lf=0.;oral=exterior(f,lf);trials.append({'lower_face_scale':lf,'external_teeth':oral})
  if oral:raise RuntimeError('Tooth exterior guard failed; cannot safely export')
 bad,mi=assess(f,lf)
 if bad:raise RuntimeError('Combined guard after dental correction failed')
 # DEV2 independent-shape contract: never silently export a model whose
 # actual deformation differs from the requested numeric parameters.
 # Preserve the source and require topology/range repair instead.
 if f < 1.0 - 1e-9 or lf < 1.0 - 1e-9:
  raise RuntimeError('Numeric deformation rejected: requested morph range is unsafe; '
                     'combined_scale='+str(f)+', lower_face_scale='+str(lf)+
                     '; repair topology/control bounds instead of silently shrinking')
 for n,(m,names,w,r,q0,d0,t,cr,ar,ok,ld,li) in data.items():m['weights']=(w+(r-w)*f*np.where(li,lf,1.)).tolist()
 if dental_report:
  from anatomical_precision_v4 import append_accessor
  shifts=dental_report["row_translation_posterior_m"]
  for n,m in meshes.items():
   if n.startswith(("Lower_Tooth_","Upper_Tooth_")) and n.split("_",1)[0] in shifts:
    p=m["primitives"][0];q=read(d,b,p["attributes"]["POSITION"]).astype(float)
    q[:,2]-=shifts[n.split("_",1)[0]]
    p["attributes"]["POSITION"]=append_accessor(d,buf,q)
 # Construct settings actually represented by the final GLB, not merely requested.
 actual=dict(values)
 for k,a in defs.items():
  if a['type']!='morph':continue
  neg,pos=a['targets'];node_values={}
  for n in a['nodes']:
   m=meshes[n];names=m['extras']['targetNames']
   node_values[n]=float(m['weights'][names.index(pos)]-m['weights'][names.index(neg)])
  if max(node_values.values())-min(node_values.values())>1e-6:
   raise ValueError('Inconsistent anatomical morph weights '+k+': '+str(node_values))
  actual[k]=next(iter(node_values.values()))
 ir=eye_atlas(d,b,buf,values) if any(k in provided and defs[k]['type']=='iris_texture' for k in defs) else None
 if 'hair_color_light' in provided:
  hp=next(m for m in d['materials'] if m['name']=='Hair_R9_FiberPBR')['pbrMetallicRoughness'];v=values['hair_color_light'];hp['baseColorFactor']=[min(1.,v),min(1.,v),min(1.,v),1.]
  # Factors >1 cannot be encoded by glTF baseColorFactor (range 0..1).
  # Increase actual embedded hair texture brightness instead.
  if v>1:
   idx=d['textures'][hp['baseColorTexture']['index']]['source'];im=image_from(d,b,idx);add_image(d,buf,idx,Image.fromarray(np.clip(np.asarray(im,float)*v,0,255).astype(np.uint8)),'R12_numeric_hair_atlas')
 material_report=appearance_materials.apply(d,b,buf,values,provided,add_image)
 d['extras']['v4_appearance_parameter_controls']=appearance_defs
 d['extras']['v4_numeric_values']=actual
 d['extras']['v4_numeric_requested']=values
 d['extras']['v4_numeric_identity_weights']=base
 pack(d,buf,dst)
 r={'requested_values':values,'applied_values':actual,'combined_morph_scale':f,'lower_face_safety_scale':lf,'tooth_exterior_probe':oral,'tooth_guard_trials':trials,'dependent_dental_attachment':dental_report,'minimum_triangle_area_ratio':mi,'reversed_triangles':0,'iris_texture':ir,'appearance_materials':material_report,'identity_weights_retained':bool(base),'candidate_sha256':hashlib.sha256(Path(dst).read_bytes()).hexdigest(),'visual_approval':False}
 Path(report).write_text(json.dumps(r,indent=2,ensure_ascii=False));print('applied scale=',f,'lower face=',lf,'area=',mi,'iris=',ir,flush=True)
if __name__=='__main__':run(*sys.argv[1:])

