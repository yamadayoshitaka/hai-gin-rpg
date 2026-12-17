import json,tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
from reconstruct import *

PALETTE={'main':[80,110,160],'detail':[180,72,50]}
def fixture(kind,root):
    n=120;z,y,x=np.indices((n,n,n));cx=cy=n/2
    if kind=='human':
        a=((x-cx)/17)**2+((y-cy)/12)**2+((z-49)/32)**2<1
        b=((x-cx)/12)**2+((y-cy)/10)**2+((z-12)/11)**2<1
        a|=((abs(x-cx)-8)/5)**2+((y-cy)/7)**2+((z-91)/24)**2<1
    elif kind=='monster':
        a=((x-cx)/19)**2+((y-cy)/36)**2+((z-66)/19)**2<1
        b=((abs(x-cx)-24)/29)**2+((y-cy)/13)**2+((z-37)/10)**2<1
        a|=((abs(x-cx)-12)/5)**2+((abs(y-cy)-20)/5)**2+((z-90)/20)**2<1
    else:
        a=(abs(x-cx)<43)&(abs(y-cy)<28)&(z>25)&(z<100)
        b=(z>8)&(z<32)&(abs(x-cx)<45)&(abs(y-cy)<(z-8)*1.4)
    v=a|b;labels=np.where(b,2,np.where(a,1,0))
    paths={}
    for i,name in enumerate(VIEWS):
        axis=1 if i%2==0 else 2;q=np.flip(labels,axis) if i>=2 else labels
        idx=(q>0).argmax(axis);surf=np.take_along_axis(q,np.expand_dims(idx,axis),axis).squeeze(axis)
        rgb=np.zeros((n,n,4),np.uint8);rgb[:,:,:3]=255
        for k,col in enumerate(PALETTE.values(),1):rgb[surf==k,:3]=col;rgb[surf==k,3]=255
        if i>=2:rgb=rgb[:,::-1]
        p=root/(name+'.png');Image.fromarray(rgb).save(p);paths[name]=p
    return paths

class Tests(unittest.TestCase):
    def test_categories(self):
        with tempfile.TemporaryDirectory() as d:
            for kind in ('human','monster','building'):
                root=Path(d)/kind;root.mkdir()
                r=analyze(fixture(kind,root),root/'out',64,palette=PALETTE,category=kind)
                self.assertGreaterEqual(min(r['final_iou'].values()),.95)
                self.assertGreater(r['triangles'],0);self.assertEqual(len(r['parts']),2)
                self.assertGreaterEqual(merit(list(r['final_iou'].values())),merit(list(r['initial_iou'].values())))
                data=(root/'out/candidate.glb').read_bytes();self.assertEqual(data[:4],b'glTF');self.assertEqual(struct.unpack_from('<I',data,8)[0],len(data))
    def test_warp(self):
        source=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1],[1,1,1]],float)
        target=source.copy();target[-1,2]+=.1
        got=deform(source,source,target);np.testing.assert_allclose(got,target,atol=1e-8)
        with self.assertRaises(ValueError):deform(source,source,target+1)
    def test_anchor(self):
        v=np.array([[0,0,0],[0,1,0],[0,0,1]],float);targets=v[:2]+[.01,0,0]
        got,r=join_anchors(v,[0,1],targets);np.testing.assert_allclose(got[:2],targets);self.assertLess(r['after'],1e-9)
        with self.assertRaises(ValueError):join_anchors(v,[0,1],targets+1)
    def test_background(self):
        with self.assertRaises(ValueError):foreground(np.full((40,40,4),255,np.uint8))
    def test_surface(self):
        v=np.zeros((4,4,4),bool);v[1:3,1:3,1:3]=1
        xyz,tri=surface(v)
        edges=np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1)
        _,counts=np.unique(edges,axis=0,return_counts=True);self.assertTrue((counts==2).all())
    def test_conflict(self):
        m=np.zeros((32,32),bool);m[4:20,10:20]=True
        q=np.roll(m,2,axis=1);v,b,a,h=reconstruct([m,m,q,q])
        self.assertGreaterEqual(merit(a),merit(b));self.assertGreaterEqual(min(a),min(b))
if __name__=='__main__':unittest.main()
