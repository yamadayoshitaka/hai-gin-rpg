"""DEV2 V4: data-only CC0 MakeHuman topology + morphs. No upstream executable code."""
from pathlib import Path
from collections import defaultdict
import json, math, numpy as np

GROUPS={'nose','mouth','eyes','ears','head','forehead','eyebrows','chin','cheek','neck','torso','hip','stomach','buttocks'}
def obj(path):
    verts=[]; uv=[]; groups=defaultdict(list);g='default'
    for line in Path(path).read_text().splitlines():
        if line.startswith('v '): verts.append(tuple(map(float,line.split()[1:4])))
        elif line.startswith('vt '): uv.append(tuple(map(float,line.split()[1:3])))
        elif line.startswith('g '):g=line[2:].strip()
        elif line.startswith('f '):
            p=[x.split('/') for x in line.split()[1:]]
            groups[g].append((tuple(int(x[0])-1 for x in p),tuple(int(x[1])-1 if len(x)>1 and x[1] else -1 for x in p)))
    return np.array(verts,dtype=np.float64),np.array(uv),dict(groups)
def read_delta(path,n):
    vals=np.zeros((n,3),dtype=np.float32)
    for line in Path(path).read_text().splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        x=line.split()
        if len(x)!=4:raise ValueError(f'Invalid target {path}: {line[:90]}')
        i=int(x[0]); assert 0<=i<n
        vals[i]=tuple(map(float,x[1:]))
    assert np.isfinite(vals).all()
    return vals
def load_controls(data,n):
    controls={}; targets=data/'targets'
    def add(name,group,neg,pos,semantic):
        files=[x for x in (neg,pos) if x is not None]
        if not all((targets/x).exists() for x in files):return
        controls[name]={'group':group,'negative':neg,'positive':pos,'semantics':semantic,'limits':[-1,1] if neg else [0,1]}
    for group in json.loads((data/'modifiers/modeling_modifiers.json').read_text()):
        g=group['group']
        if g not in GROUPS:continue
        for m in group['modifiers']:
            key=m['target'];mn=m.get('min');mx=m.get('max')
            if mn and mx:
                name=key if key not in controls else key+'-'+mn+'-'+mx
                add(name,g,f'{g}/{key}-{mn}.target',f'{g}/{key}-{mx}.target',f'{mn} / {mx}')
            else:add(key,g,None,f'{g}/{key}.target','shape contribution')
    ep=targets/'expression/units/caucasian'
    for p in sorted(ep.glob('*.target')):
        add('expr-'+p.stem,'expression',None,str(p.relative_to(targets)),'expression delta')
    return controls
def get_cfg(path=None):
    return json.loads(Path(path).read_text()) if path else {}
def preset(data,raw,cfg,controls):
    v=raw.copy(); targets=data/'targets';n=len(v)
    # Adult-only macro blend: female/male and neutral combination, same topology.
    sex=float(cfg.get('feminine',.95));height=float(cfg.get('height_m',1.68))
    build=float(cfg.get('body_build',-.16));muscle=float(cfg.get('muscle',.05))
    if not (0<=sex<=1 and 1.45<=height<=2.05 and -1<=build<=1 and -1<=muscle<=1):raise ValueError('adult macro outside permitted range')
    ancestry=cfg.get('macro_blend',[.34,.33,.33])
    if len(ancestry)!=3 or min(ancestry)<0 or abs(sum(ancestry)-1)>.0001:raise ValueError('macro_blend must sum to 1')
    for sex_name,w in [('female',sex),('male',1-sex)]:
        for a,aw in zip(('african','asian','caucasian'),ancestry):
            if w*aw:v+=w*aw*read_delta(targets/f'macrodetails/{a}-{sex_name}-young.target',n)
        for factor,name in [(build,'averagemuscle-'+('maxweight' if build>=0 else 'minweight')),(muscle,('maxmuscle' if muscle>=0 else 'minmuscle')+'-averageweight')]:
            if factor*w:v+=abs(factor)*w*read_delta(targets/f'macrodetails/universal-{sex_name}-young-{name}.target',n)
    values=cfg.get('shape',{})
    for k,x in values.items():
        if k not in controls:raise ValueError('unknown shape: '+k)
        c=controls[k];x=float(x)
        if not c['limits'][0]<=x<=c['limits'][1]:raise ValueError('shape range: '+k)
        if x:
            part=c['positive'] if x>0 else c['negative'];v+=abs(x)*read_delta(targets/part,n)
    return v,height
def to_world(v,ground,scale):
    q=np.asarray(v);return np.stack((q[...,0]*scale,-q[...,2]*scale,(q[...,1]-ground)*scale),axis=-1)
def delta_world(v,scale):
    q=np.asarray(v);return np.stack((q[...,0]*scale,-q[...,2]*scale,q[...,1]*scale),axis=-1)
def subset(groups,selected):
    faces=[item for g in selected for item in groups[g]]
    ids=np.unique(np.array([i for vert,_ in faces for i in vert],dtype=np.int32))
    mp={int(i):j for j,i in enumerate(ids)}
    return ids,[[mp[i] for i in vert] for vert,_ in faces],[uv for _,uv in faces]
def bone_name(name):
    p=name.split('.');a=p[0];side='.'+p[1] if len(p)>1 else ''
    alias={'spine05':'pelvis','spine03':'spine','spine01':'chest','neck01':'neck','upperarm01':'upper_arm','lowerarm01':'forearm','wrist':'hand','upperleg01':'thigh','lowerleg01':'shin','toe1-1':'toe'}
    if a.startswith('finger') and a.endswith('-1'):a=a[:-2]
    else:a=alias.get(a,a)
    return a+side
