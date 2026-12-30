"""Export actual effective GLB positions and indices for independent Blender BVH."""
import argparse
from pathlib import Path
import numpy as np
from local_mannequin_v5 import Model,effective
from complete_face_controls import digest
def run(old,new,output):
    if Path(output).exists():raise ValueError('Fresh output')
    a,b=Model(old),Model(new);files={'source_sha':np.array(digest(old)),'candidate_sha':np.array(digest(new))}
    for n in a.mesh:
        if n!='ContinuousBody' and not n.startswith('Hair_'):continue
        x,y=effective(a,n),effective(b,n);t=a.t[n]
        assert np.array_equal(t,b.t[n])
        if n=='ContinuousBody':
            include=np.any(x[t,1]>1.438,axis=1)
            t=t[include] # whole head and upper neck; not just changed features
        files[n+'__old']=x.astype('f4');files[n+'__new']=y.astype('f4');files[n+'__tri']=t.astype('i4')
    np.savez_compressed(output,**files)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('old','new','output'):p.add_argument(k)
    run(**vars(p.parse_args()))
