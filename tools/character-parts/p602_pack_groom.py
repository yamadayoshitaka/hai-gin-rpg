"""Pack P602 measured scalp / collision table / 100k roots for browser groom.
The full uncut NPZ remains independently available. No facial change.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
def main():
    p=argparse.ArgumentParser();p.add_argument("--master",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    o=a.out
    with np.load(a.master) as m:
        pts=m["points"];v=m["scalp_vertices"];n=m["scalp_normals"];f=m["scalp_triangles"];ids=m["root_triangle"];w=m["barycentric"];center=m["center"];H=float(m["head_height"]);env=m["envelope"];z=m["heights"];ears=m["ear_angles"]
        assert pts.shape==(100000,17,3) and v.shape==(7681,3)
        ix=f[ids];rings=np.maximum((ix-1)//160+1,0)/48;theta=((ix-1)%160)*2*np.pi/160
        # The crown pole has no preferred angle. Omit its angular weight.
        aw=w*(ix!=0)
        angle=np.arctan2((np.sin(theta)*aw).sum(1),(np.cos(theta)*aw).sum(1))
        r=(rings*w).sum(1)
        conv=lambda x:x[..., [0,2,1]]*np.array([1,1,-1])
        roots=np.column_stack((conv(pts[:,0]),angle,r))
        # Shuffle deterministically once; smaller density is an exact subset.
        roots=roots[np.random.default_rng(602).permutation(len(roots))]
        arrays=[conv(v),conv(n),env,roots];names=["surface","normals","envelope","roots"];layout={};off=0;buf=[]
        for name,x in zip(names,arrays):
            x=np.ascontiguousarray(x,dtype="<f4");assert np.isfinite(x).all()
            layout[name]={"offset":off,"length":x.size,"shape":list(x.shape)};off+=x.size;buf.append(x.tobytes())
        b=b"".join(buf);(o/"groom.bin").write_bytes(b)
        meta={"revision":"P602","character":"lucia","strand_count":100000,"head_height":H,"center":conv(center).tolist(),"azimuth_count":160,"rings":48,"envelope_azimuth":360,"envelope_y_min":float(z[0]),"envelope_y_max":float(z[-1]),"ear_angles":ears.tolist(),"layout":layout,"sha256":hashlib.sha256(b).hexdigest(),"width":float(np.ptp(v[:,0])),"root_encoding":"exact master position plus barycentric scalp coordinates","parts":["fringe","antenna","side","rear"],"review_only":True}
        (o/"groom.json").write_text(json.dumps(meta,indent=2))
        print("P602_PACK",json.dumps(meta),flush=True)
if __name__=="__main__":main()
