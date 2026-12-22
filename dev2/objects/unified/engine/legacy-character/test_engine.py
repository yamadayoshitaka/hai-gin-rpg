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
    def test_part_reconstruction(self):
        from part_reconstruct import reconstruct
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp); yy,xx=np.mgrid[:100,:64]
            rgb=np.full((100,256,3),230,np.uint8); views={};part_masks={}
            for j,k in enumerate(VIEWS):
                outer=((xx-32)/15)**2+((yy-50)/41)**2<=1
                inner=((xx-32)/10)**2+((yy-30)/12)**2<=1
                rgb[:,64*j:64*(j+1)][outer]=40
                views[k]={'rect':[64*j,0,64*(j+1),100]}
                name=f'{k}.png';Image.fromarray(inner.astype(np.uint8)*255).save(out/name);part_masks[k]=name
            Image.fromarray(rgb).save(out/'sheet.png')
            m={'schema':'silver-reign.character-engine.v1','character_id':'synthetic','source':{'image':'sheet.png','views':views},'settings':{'resolution':64},'parts':[{'id':'testpart','kind':'head','source_masks':part_masks}]}
            manifest=out/'manifest.json';manifest.write_text(json.dumps(m));analyze(m,out,out,64)
            self.assertEqual(reconstruct(manifest,out,out/'parts'),1)
            audit=json.loads((out/'parts'/'part_audit.json').read_text())
            self.assertGreater(min(audit['parts'][0]['iou_visible_masks'].values()),.85)
            self.assertFalse(audit['auto_register'])
    def test_tetra_closed(self):
        z,y,x=np.mgrid[:9,:9,:9];phi=8.2-((z-4)**2+(y-4)**2+(x-4)**2)
        pts,faces=tetra_surface(phi);self.assertEqual(nonmanifold_count(faces),0);self.assertTrue(np.isfinite(pts).all())
    def test_motion_primitives(self):
        from motion_primitives import timeline,total_mass,chain_step
        f=timeline([{'phoneme':'m','start_s':0,'end_s':.1},{'phoneme':'a','start_s':.1,'end_s':.25}])
        self.assertEqual(f[0]['weights']['mouthClosed'],1)
        self.assertGreater(max(x['weights']['mouthA'] for x in f),.99)
        self.assertEqual(f[-1]['weights']['mouthClosed'],1)
        self.assertEqual(total_mass(60,[{'id':'head','mass_kg':5,'mass_role':'included_in_body'},{'id':'armor','mass_kg':8,'mass_role':'external'}]),68)
        p=np.array([[0.,0.,0.],[0.,0.,-.1],[0.,0.,-.2]]);prev=p.copy()
        for k in range(120):p,prev,q=chain_step(p,prev,[.01*np.sin(k/10),0,0],[.1,.1])
        self.assertLess(q['max_length_error_m'],.002)
    def test_master_contract(self):
        from master_contract import resolve_parts,can_delete,can_register
        master={'hair':{'kind':'hair','material':{'color':'black','roughness':.6}}}
        instances=[{'id':'one','master_id':'hair','overrides':{'material':{'color':'silver'}}}]
        resolved=resolve_parts(master,instances)
        self.assertEqual(resolved[0]['material'],{'color':'silver','roughness':.6})
        self.assertEqual(master['hair']['material']['color'],'black')
        self.assertFalse(can_delete('hair',instances));self.assertFalse(can_register({'auto_register':True}))
    def test_vertical_sweep(self):
        v,f=sweep([[0,0,0],[0,0,.3],[0,0,.5]],[.08,.05,.01],[.04,.03,.01])
        self.assertTrue(np.isfinite(v).all());self.assertEqual(len(f),63*12+2)
if __name__=='__main__':unittest.main()
