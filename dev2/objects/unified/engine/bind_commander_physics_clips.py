#!/usr/bin/env python3
"""D2-04: append real, candidate-only glTF animation tracks to a copy of the
registered commander GLB. Preserve source meshes, skins, existing animations,
materials and binary buffer prefix. No runtime-synthetic poses or new model.
"""
import argparse, copy, hashlib, json, math, struct
from collections import defaultdict
from pathlib import Path

def unpack(data):
    magic, version, size = struct.unpack_from('<4sII',data)
    if magic!=b'glTF' or version!=2 or size!=len(data): raise ValueError('invalid GLB')
    off=12; chunks={}
    while off<len(data):
        n,typ=struct.unpack_from('<I4s',data,off);off+=8
        if off+n>len(data) or typ in chunks: raise ValueError('invalid chunk')
        chunks[typ]=data[off:off+n];off+=n
    doc=json.loads(chunks[b'JSON']); blob=chunks[b'BIN\0']
    if len(doc.get('buffers',[]))!=1 or doc['buffers'][0].get('uri'): raise ValueError('embedded single buffer required')
    return doc,blob[:doc['buffers'][0]['byteLength']]

def mul(a,b):
    x,y,z,w=a;u,v,q,r=b
    return [w*u+x*r+y*q-z*v,w*v-x*q+y*r+z*u,w*q+x*v-y*u+z*r,w*r-x*u-y*v-z*q]
def norm(q):
    n=math.sqrt(sum(x*x for x in q));return [x/n for x in q]
def euler(a):
    x,y,z=(v/2 for v in a)
    return norm(mul(mul([math.sin(x),0,0,math.cos(x)],[0,math.sin(y),0,math.cos(y)]),[0,0,math.sin(z),math.cos(z)]))

def pack(doc,blob):
    doc['buffers'][0]['byteLength']=len(blob)
    j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode()
    j+=b' '*((-len(j))%4);blob+=b'\0'*((-len(blob))%4)
    return struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(blob))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\0')+blob

# Existing action-master rig contract: exact joint names, including duplicate
# skin instances. Preserve any existing exact clip and never replace it.
BONES=('root','neck02','spine03','spine04','upperarm01L','upperarm01R','lowerarm01L','lowerarm01R','upperleg01L','upperleg01R','lowerleg01L','lowerleg01R')
DURATIONS={'fall':.8,'land':.6,'down':1.4,'recover':.9,'swim':1.2,'swim_tread':1.4,'dive':1.2,'drown':1.5}
def pose(action,t):
    # t in [0,1]. Authored distinct left/right kick, knee flex and arm recovery.
    wave=math.sin(2*math.pi*t); reverse=-wave
    if action in ('swim','swim_tread','dive'):
        pitch=.34 if action=='dive' else (.06 if action=='swim_tread' else .22)
        if action=='swim_tread':
            return {'root':(.08,0,0),'neck02':(-.04,0,0),'spine03':(.06,0,.03*wave),'spine04':(.04,0,0),
              'upperarm01L':(-.35+.25*wave,0,-.28),'upperarm01R':(-.35-.25*wave,0,.28),
              'lowerarm01L':(.22+.10*wave,0,0),'lowerarm01R':(.22-.10*wave,0,0),
              'upperleg01L':(.26*wave,0,0),'upperleg01R':(-.26*wave,0,0),
              'lowerleg01L':(-.18+.12*wave,0,0),'lowerleg01R':(-.18-.12*wave,0,0)}
        return {
          'root':(1.18 if action=='swim' else 1.37,0,0),'neck02':(-.62 if action=='swim' else -.30,0,0),'spine03':(pitch,0,.04*wave),'spine04':(.12,0,-.04*wave),
          'upperarm01L':(-.88+.44*wave,0,-.20),'upperarm01R':(-.88+.44*reverse,0,.20),
          'lowerarm01L':(.30+.20*wave,0,0),'lowerarm01R':(.30+.20*reverse,0,0),
          'upperleg01L':(.35*wave,0,0),'upperleg01R':(.35*reverse,0,0),
          'lowerleg01L':(.24+.20*max(0,-wave),0,0),'lowerleg01R':(.24+.20*max(0,wave),0,0)}
    if action=='fall':
        f=.35+.65*math.sin(math.pi*t)
        return {'spine03':(.16*f,0,0),'spine04':(.12*f,0,0),'upperarm01L':(-.6*f,0,.4*f),'upperarm01R':(-.6*f,0,-.4*f),'upperleg01L':(.12*f,0,0),'upperleg01R':(-.12*f,0,0)}
    if action=='land':
        f=math.sin(math.pi*t)
        return {'spine03':(.3*f,0,0),'spine04':(.2*f,0,0),'upperleg01L':(-.4*f,0,0),'upperleg01R':(-.4*f,0,0),'lowerleg01L':(.6*f,0,0),'lowerleg01R':(.6*f,0,0)}
    if action in ('down','recover','drown'):
        f=(1-t) if action=='recover' else min(1,t*1.5)
        struggle=(1-t)*wave if action=='drown' else 0
        return {'root':(1.35*f,0,0),'spine03':(.55*f,0,.18*f),'spine04':(.35*f,0,.08*f),'upperarm01L':(-.84*f+.3*struggle,0,.28*f),'upperarm01R':(-.84*f-.3*struggle,0,-.28*f),'upperleg01L':(-.45*f+.15*struggle,0,0),'upperleg01R':(-.45*f-.15*struggle,0,0),'lowerleg01L':(.65*f,0,0),'lowerleg01R':(.65*f,0,0)}
    raise ValueError(action)

def bind(source):
    original,base=unpack(source);doc=copy.deepcopy(original);binary=bytearray(base)
    joints=set(j for skin in doc.get('skins',[]) for j in skin['joints'])
    if not joints or not any('skin' in n for n in doc['nodes']): raise ValueError('registered commander skin absent')
    by_name=defaultdict(list)
    key=lambda n:n.casefold().replace('.','').replace('_','')
    for i in sorted(joints):by_name[key(doc['nodes'][i].get('name',''))].append(i)
    def append_accessor(values,kind,count,width):
        binary.extend(b'\0'*((-len(binary))%4))
        offset=len(binary);binary.extend(struct.pack('<'+'f'*len(values),*values))
        view=len(doc.setdefault('bufferViews',[]));doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(values)*4})
        a={'bufferView':view,'componentType':5126,'count':count,'type':kind}
        if width==1:a.update(min=[min(values)],max=[max(values)])
        idx=len(doc.setdefault('accessors',[]));doc['accessors'].append(a);return idx
    animations=doc.setdefault('animations',[]);names={a.get('name','').casefold() for a in animations};report={}
    for name,duration in DURATIONS.items():
        if name in names:
            a=next(a for a in animations if a.get('name','').casefold()==name)
            if not a.get('channels') or not any(c['target'].get('node') in joints for c in a['channels']):raise ValueError('existing clip not joint-backed: '+name)
            report[name]={'origin':'existing','channels':len(a['channels'])};continue
        tracks=pose(name,0);missing=[k for k in tracks if not by_name[key(k)] and not k.startswith('lowerarm')]
        if missing:raise ValueError('required registered joints absent: '+','.join(missing))
        frames=math.ceil(duration*30);times=[duration*i/frames for i in range(frames+1)]
        time_accessor=append_accessor(times,'SCALAR',len(times),1); channels=[];samplers=[]
        for bone in tracks:
            for index in by_name[key(bone)]:
                node=doc['nodes'][index]
                if 'matrix' in node:raise ValueError('animated joint requires TRS: '+bone)
                baseq=node.get('rotation',[0,0,0,1]);values=[];previous=None
                for i in range(frames+1):
                    q=norm(mul(baseq,euler(pose(name,i/frames)[bone])))
                    if previous and sum(a*b for a,b in zip(q,previous))<0:q=[-v for v in q]
                    values.extend(q);previous=q
                out=append_accessor(values,'VEC4',len(times),4)
                channels.append({'sampler':len(samplers),'target':{'node':index,'path':'rotation'}})
                samplers.append({'input':time_accessor,'output':out,'interpolation':'LINEAR'})
        if len(channels)<4:raise ValueError('insufficient joint channels: '+name)
        animations.append({'name':name,'channels':channels,'samplers':samplers,'extras':{'status':'temporary_inspection_not_quality_approved','source':'DEV2 D2-04 candidate clip'}})
        report[name]={'origin':'appended','channels':len(channels),'duration':duration}
    result=pack(doc,bytes(binary))
    verified,payload=unpack(result)
    for key in ('nodes','meshes','skins','materials','textures','images'):
        if verified.get(key)!=original.get(key):raise ValueError('protected GLB section changed: '+key)
    if verified['animations'][:len(original.get('animations',[]))]!=original.get('animations',[]):raise ValueError('existing animations changed')
    if payload[:len(base)]!=base:raise ValueError('source binary modified')
    return result,{'status':'candidate_not_quality_approved','sourceSHA256':hashlib.sha256(source).hexdigest(),'outputSHA256':hashlib.sha256(result).hexdigest(),'jointCount':len(joints),'motions':report}

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    if a.source.resolve()==a.output.resolve():raise ValueError('do not overwrite source')
    data,report=bind(a.source.read_bytes());a.output.parent.mkdir(parents=True,exist_ok=True)
    temporary=a.output.with_suffix('.tmp');temporary.write_bytes(data);temporary.replace(a.output)
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
