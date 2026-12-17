import json,tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
from engine import (VIEWS,validate,segment,auto_views,analyze,regress,raster,iou,volume,surface_nets,nonmanifold_count,tetra_surface)
from legacy_v8 import sweep
from features import extract

class Tests(unittest.TestCase):
    def test_duplicate_and_cycle(self):
        m={'schema':'silver-reign.character-engine.v1','character_id':'test','source':{'image':'x'},'parts':[{'id':'a','kind':'hair','parent_id':'b'},{'id':'b','kind':'hair','parent_id':'a'}]}
        with self.assertRaises(ValueError):validate(m)
        m['parts'][1]['id']='a'
        with self.assertRaises(ValueError):validate(m)
    def test_pixel_features(self):
        im=np.full((64,64,3),220,np.uint8); im[8:55,21:42]=40
        mask,_=segment(im)
        self.assertGreater(iou(mask,im[:,:,0]==40),.95)
        pts,dense=extract(im,mask)
        self.assertEqual(dense['tangent_1.0'].shape,mask.shape)
    def test_two_unseen_synthetic_shapes(self):
        for widths in ((14,8),(11,13)):
            with tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp);h=104;w=4*70
                img=np.full((h,w,3),230,np.uint8)
                yy,xx=np.mgrid[:h,:70]
                for i,r in enumerate([widths[0],widths[1],widths[0],widths[1]]):
                    mask=((xx-35)/r)**2+((yy-51)/43)**2<=1
                    img[:,i*70:(i+1)*70][mask]=[30,45,65]
                Image.fromarray(img).save(out/'sheet.png')
                self.assertEqual(len(auto_views(img)),4)
                m={'schema':'silver-reign.character-engine.v1','character_id':'synthetic','source':{'image':'sheet.png'}}
                fields,masks,_,_=analyze(m,out,out,64)
                points,faces=regress(fields,masks,64,4,out)
                self.assertGreater(min(iou(raster(points,faces,64,v),masks[v]) for v in VIEWS),.90)
                self.assertEqual(nonmanifold_count(faces),0)
    def test_tetra_closed(self):
        z,y,x=np.mgrid[:9,:9,:9];phi=8.2-((z-4)**2+(y-4)**2+(x-4)**2)
        pts,faces=tetra_surface(phi);self.assertEqual(nonmanifold_count(faces),0);self.assertTrue(np.isfinite(pts).all())
    def test_vertical_sweep(self):
        v,f=sweep([[0,0,0],[0,0,.3],[0,0,.5]],[.08,.05,.01],[.04,.03,.01])
        self.assertTrue(np.isfinite(v).all());self.assertEqual(len(f),63*12+2)
if __name__=='__main__':unittest.main()
