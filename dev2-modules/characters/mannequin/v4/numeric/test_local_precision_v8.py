"""Run with V8_FIXTURE set to the protected fixed V7 review GLB.
No portrait input and no original regression allocation.
"""
import json, os, unittest
from pathlib import Path
import numpy as np
from local_precision_v8 import FormativeModel, REGISTRY, compact, validate, projected_response
from part_material_v8 import REGISTRY as MATERIAL_REGISTRY
from audit_anatomy_glb_v4 import glb

class TestNumericContract(unittest.TestCase):
    def test_registry_names_distinct(self):
        self.assertEqual(len(REGISTRY),25)
        self.assertEqual(len(MATERIAL_REGISTRY),18)
        self.assertFalse(set(REGISTRY)&set(MATERIAL_REGISTRY))
    def test_compact_support(self):
        np.testing.assert_array_equal(compact([-2,-1,0,1,2]),[0,0,1,0,0])
    def test_nonfinite(self):
        for value in (float('nan'),float('inf'),True,999.):
            with self.assertRaises(ValueError):validate({'L.eye.inner_taper':value})
    def test_unknown(self):
        with self.assertRaises(KeyError):validate({'unregistered':0})
    def test_bounds(self):
        for k,r in REGISTRY.items():
            validate({k:r['minimum']});validate({k:r['maximum']})
    def test_depth_not_front(self):
        r=projected_response(np.array([[0.,0.,.002]]))
        self.assertEqual(r['front'],0.);self.assertAlmostEqual(r['side'],2.)

@unittest.skipUnless(os.environ.get('V8_FIXTURE'),'protected local GLB fixture required')
class TestPhysicalControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.f=FormativeModel(os.environ['V8_FIXTURE'])
    def test_zero_identity(self):
        self.assertEqual(self.f.fields({k:0. for k in REGISTRY}),{})
    def test_all_left_right_controls_isolated(self):
        body=self.f.old['ContinuousBody']
        for k,r in REGISTRY.items():
            if not k.startswith(('L.','R.')):continue
            s=k[0];opp='R' if s=='L' else 'L'
            ds=self.f.fields({k:r['maximum']})
            for n,d in ds.items():
                self.assertFalse(n.endswith('_'+opp),k)
                if n=='ContinuousBody':
                    other=body[:,0]<0 if s=='L' else body[:,0]>0
                    self.assertEqual(float(abs(d[other]).max()),0.,k)
    def test_symmetric_parts_distinct(self):
        self.assertNotEqual(set(self.f.fields({'L.brow.arch':.001})),set(self.f.fields({'R.brow.arch':.001})))
    def test_mesh_preservation_and_material(self):
        if not all(os.environ.get(k) for k in ('V8_SHAPE_GLB','V8_MATERIAL_GLB')):self.skipTest('output fixtures required')
        a,ab=glb(os.environ['V8_SHAPE_GLB']);b,bb=glb(os.environ['V8_MATERIAL_GLB'])
        self.assertEqual(bytes(ab),bytes(bb[:len(ab)]))
        self.assertEqual(a['skins'],b['skins']);self.assertEqual(a['nodes'],b['nodes'])
        self.assertEqual(a['accessors'],b['accessors'])
        for aa,ba in zip(a['meshes'],b['meshes']):
            am,bm=aa.copy(),ba.copy();am.pop('primitives');bm.pop('primitives');self.assertEqual(am,bm)
            for x,y in zip(aa['primitives'],ba['primitives']):
                self.assertEqual({k:v for k,v in x.items() if k!='material'},{k:v for k,v in y.items() if k!='material'})
    def test_reject_too_large(self):
        with self.assertRaises(ValueError):self.f.inspect({'L.hairline.forward':.08})

if __name__=='__main__':unittest.main()
