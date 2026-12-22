"""Adapt V8's generic parametric geometry to independent meshes, preserving unsupported parts.
No character-specific IDs or overrides; this is a seed route, not image reconstruction.
"""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from engine import write

def frame(path):
    d=np.gradient(path,axis=0); d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-12)
    a=np.eye(3)[np.argmin(np.abs(d[0]))]; A=[]; B=[]
    for v in d:
        a=a-v*np.dot(a,v)
        if np.linalg.norm(a)<1e-8:
            a=np.eye(3)[np.argmin(np.abs(v))]; a-=v*np.dot(v,a)
        a/=np.linalg.norm(a);A.append(a.copy());B.append(np.cross(v,a))
    return np.array(A),np.array(B)
def mesh(r,cap=True):
    n,k,_=r.shape; faces=[]
    for i in range(n-1):
        for j in range(k):
            a=i*k+j;b=i*k+(j+1)%k;faces.append([a,b,b+k,a+k])
    if cap:faces.extend([list(range(k-1,-1,-1)),list(range((n-1)*k,n*k))])
    return r.reshape(-1,3),faces
def curve(points,n):
    p=np.array(points,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if np.any(np.diff(t)<=1e-10):raise ValueError('repeated spline control point')
    u=np.linspace(0,t[-1],n);return PchipInterpolator(t,p)(u),t,u
def sweep(points,widths,thicknesses,n=64,k=12):
    p,t,u=curve(points,n); a,b=frame(p); th=np.arange(k)*2*np.pi/k
    w=PchipInterpolator(t,widths)(u)/2; h=PchipInterpolator(t,thicknesses)(u)/2
    if np.any(w<=0) or np.any(h<=0):raise ValueError('nonpositive sweep radius')
    r=p[:,None,:]+w[:,None,None]*np.cos(th)[None,:,None]*a[:,None,:]+h[:,None,None]*np.sin(th)[None,:,None]*b[:,None,:]
    return mesh(r)
def loft(p):
    s=np.asarray(p['sections'],float);z=np.linspace(s[0,0],s[-1,0],60)
    w,d,y=PchipInterpolator(s[:,0],s[:,1:])(z).T;a=np.arange(64)*2*np.pi/64
    r=np.stack([w[:,None]*np.cos(a),y[:,None]+d[:,None]*np.sin(a),np.broadcast_to(z[:,None],(60,64))],axis=-1)
    for f in p.get('surface_features',[]):
        r[:,:,1]+=f['depth']*np.exp(-.5*((r[:,:,0]-f['x'])/f['sx'])**2-.5*((r[:,:,2]-f['z'])/f['sz'])**2)*np.maximum(0,np.sin(a))[None,:]**4
    return mesh(r)
def ellipsoid(p,shell=False):
    a=np.arange(48)*2*np.pi/48;c=np.array(p['center']);rx,ry,rz=p['radii']
    lim=1.52-.48*np.sin(a) if shell else np.full(48,np.pi-.005)
    u=np.linspace(.005,1,32)[:,None]*lim
    r=np.stack([rx*np.sin(u)*np.cos(a),ry*np.sin(u)*np.sin(a),rz*np.cos(u)],axis=-1)+c
    if shell:
        inner=c+(r-c)*(1-float(p.get('thickness',.006))/min(rx,ry,rz));r=np.concatenate([r,inner[::-1]],axis=0)
    return mesh(r)
def generate(p):
    typ=p['geometry']
    if typ=='spline_sweep':return [(p['id'],*sweep(p['points'],p['widths'],p['thicknesses']))]
    if typ=='loft_path':return [(p['id'],*sweep(p['points'],2*np.array(p['radii']),2*np.array(p['radii'])))]
    if typ in ('loft','neck_loft'):return [(p['id'],*loft(p))]
    if typ in ('face_ellipsoid','ellipsoid_shell'):return [(p['id'],*ellipsoid(p,typ=='ellipsoid_shell'))]
    if typ=='braid_sweep':
        c,t,u=curve(p['points'],70);a,b=frame(c);r=p['strand_radius'];n=p.get('strand_count',3)
        result=[]
        for k in range(n):
            ph=2*np.pi*u/p['pitch']+k*2*np.pi/n
            q=c+r*(np.cos(ph)[:,None]*a+np.sin(ph)[:,None]*b)
            result.append((p['id']+'_'+str(k),*sweep(q,np.full(len(q),r*1.8),np.full(len(q),r*1.8),100)))
        return result
    raise NotImplementedError(typ)
def convert(path,out):
    source=json.loads(path.read_text());out.mkdir(parents=True,exist_ok=True)
    if len(set(p['id'] for p in source['parts']))!=len(source['parts']):raise ValueError('duplicate IDs')
    parts=[];skipped=[]
    for p in source['parts']:
        try:
            for name,verts,faces in generate(p):
                mat=source['materials'][p['material']]
                parts.append({'id':name,'kind':p['geometry'],'vertices':verts.round(7).tolist(),'faces':faces,'material':mat,'source_part':p['id'],'provenance':'legacy_parameter_seed_not_image_observed'})
        except (ValueError,KeyError,NotImplementedError) as e:skipped.append({'id':p['id'],'geometry':p['geometry'],'error':str(e)})
    write(out/'legacy_geometry.json',{'parts':parts,'unsupported':skipped,'auto_register':False})
    return {'mesh_parts':len(parts),'source_parts':len(source['parts']),'unsupported':skipped,'auto_register':False}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('design',type=Path);a.add_argument('--out',type=Path,required=True);a.add_argument('--blender',default='blender');o=a.parse_args()
    result=convert(o.design,o.out);subprocess.run([o.blender,'-b','-t','4','--python-exit-code','1','-P',str(Path(__file__).with_name('legacy_export.py')),'--',str(o.out.resolve())],check=True,timeout=180)
    write(o.out/'legacy_status.json',result);print(json.dumps(result))
