"""V10 hair physical geometry regression tests, independent of image fitting."""
import json,os,unittest
from pathlib import Path
import numpy as np
from hair_formative_v10 import (DEFAULT,LIMITS,profile_values,reconstruct,sections,check_sections)
from local_mannequin_v5 import Model,effective
from local_precision_v8 import Scalp
from semantic_face_v6 import hair_layout

class ProfileTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(profile_values(None),DEFAULT)
        self.assertEqual(profile_values({'root_spread_mm':7.})['root_spread_mm'],7.)
    def test_reject_unknown_nonfinite(self):
        for p in ({'unknown':0},{'root_strength':1.1},{'part_shadow':float('nan')},{'broad_width_ratio':True}):
            with self.assertRaises(ValueError):profile_values(p)

@unittest.skipUnless(os.environ.get('V10_HAIR_FIXTURE'),'Protected editable V9 fixture required')
class GeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=Model(os.environ['V10_HAIR_FIXTURE'])
        cls.scalp=Scalp(effective(cls.m,'ContinuousBody'),cls.m.t['ContinuousBody'])
        cls.hair={n:hair_layout(effective(cls.m,n),cls.m.t[n]) for n in cls.m.mesh if n.startswith('Hair_')}
    def assess(self,p):
        result={}
        for n,a in self.hair.items():
            b=reconstruct(a,self.scalp,p);result[n]=check_sections(a,b,self.m.t[n],self.scalp,n)
        return result
    def test_default_profile(self):
        r=self.assess(DEFAULT)
        self.assertEqual(sum(g['strands'] for g in r.values()),928)
        self.assertLess(max(g['new_root_distance_mm'][-1] for g in r.values()),.001)
        self.assertLess(sum(g['new_broad_rings_gt8'] for g in r.values()),.01*sum(g['old_broad_rings_gt8'] for g in r.values()))
        self.assertGreater(sum(g['guarded_distal_rings'] for g in r.values()),0)
        self.assertGreaterEqual(min(g['min_triangle_area_ratio_vs_original'] for g in r.values()),.32)
        self.assertEqual(sum(g['reversed_triangles_vs_original'] for g in r.values()),0)
        self.assertTrue(all(g['new_zero_area_count']<=g['old_zero_area_count'] for g in r.values()))
    def test_root_spread_profile(self):
        r=self.assess(profile_values({'root_spread_mm':7.}))
        self.assertLess(max(g['new_root_distance_mm'][-1] for g in r.values()),.001)
        self.assertGreaterEqual(min(g['min_triangle_area_ratio_vs_original'] for g in r.values()),.32)
        self.assertEqual(sum(g['reversed_triangles_vs_original'] for g in r.values()),0)
    def test_zero_geometry_strength(self):
        for n,a in self.hair.items():
            q=reconstruct(a,self.scalp,profile_values({'section_strength':0.,'root_strength':0.}))
            np.testing.assert_array_equal(a,q)
    def test_all_default_tip_centers_preserved(self):
        for n,a in self.hair.items():
            b=reconstruct(a,self.scalp,DEFAULT)
            np.testing.assert_allclose(sections(a)[0][:,-1],sections(b)[0][:,-1],atol=2e-12,rtol=0)
if __name__=='__main__':unittest.main()
