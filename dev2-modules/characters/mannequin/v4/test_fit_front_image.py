import unittest,tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from unittest.mock import patch
from front_metric_v4 import POINT_IDS,compare_front,read_front,pixel_edge_diagnostics,overlay
from landmarks_v4 import LandmarkFailure
from fit_front_image import proposals,choose_batch,rank,run,geometric_seed,AXES,REQUIRED_AXES

class Tests(unittest.TestCase):
    def setUp(self):
        self.ref={k:np.array([100+12*(i%8),100+10*(i//8)],float) for i,k in enumerate(POINT_IDS)}
        self.ref.update(left_eye_inner=[140,130],left_eye_outer=[100,130],
            right_eye_inner=[210,130],right_eye_outer=[250,130],nose_tip=[175,175])
    def test_r14_optional_axes_keep_legacy_contract(self):
        self.assertTrue(set(REQUIRED_AXES).issubset(AXES))
        for group in REQUIRED_AXES:
            self.assertTrue(set(REQUIRED_AXES[group]).issubset(AXES[group]))
        self.assertIn("cage_eye_L_inner_tip", AXES["eyes"])
        self.assertIn("globe_R_radius", AXES["eyes"])
        self.assertIn("cage_nose_tip_height", AXES["nose"])
        self.assertIn("cage_mouth_corner_L", AXES["mouth"])
        self.assertIn("cage_lower_face_jaw_width", AXES["contour"])
        self.assertNotIn("globe_L_offset_y", AXES["eyes"])  # depth-only, not frontal
    def test_similarity(self):
        a=compare_front(self.ref,{k:np.asarray(v)*2.7+[37,-10] for k,v in self.ref.items()})
        self.assertAlmostEqual(a["score"],1)
        self.assertTrue(a["target_met"])
        self.assertFalse(a["approved"])
    def test_regional_and_single_outlier(self):
        p={k:np.asarray(v,dtype=float).copy() for k,v in self.ref.items()}
        p["nose_tip"]+=np.array([50,0])
        a=compare_front(self.ref,p)
        self.assertFalse(a["target_met"])
        self.assertGreater(a["worst_point_error"],.1)
    def test_pixel_aspect(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"a.png";b=Path(td)/"b.png"
            Image.new("RGB",(320,640)).save(a);Image.new("RGB",(640,320)).save(b)
            def points(path,ids):
                scale=[320,640] if Path(path)==a else [640,320]
                return {k:np.asarray(v)/scale for k,v in self.ref.items()}
            with patch("front_metric_v4.detect",side_effect=points):
                self.assertAlmostEqual(compare_front(read_front(a),read_front(b))["score"],1)
    def test_nonfrontal(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"a.png";Image.new("RGB",(320,640)).save(a)
            p=dict(self.ref,nose_tip=[280,175])
            with patch("front_metric_v4.detect",return_value={k:np.asarray(v)/[320,640] for k,v in p.items()}):
                with self.assertRaises(LandmarkFailure):read_front(a)
    def test_bounded_distinct(self):
        defs={"nose_root_height":{"default":0,"min":-1,"max":1}}
        seen=set()
        self.assertEqual(len(list(proposals({},defs,"nose_root_height",.3,seen))),2)
        self.assertEqual(len(list(proposals({},defs,"nose_root_height",.3,seen))),0)
        self.assertEqual(len(list(proposals({"nose_root_height":1},defs,"nose_root_height",.3,set()))),1)
    def test_geometric_seed_width_sign_and_bound(self):
        r={k:np.asarray(v,dtype=float) for k,v in self.ref.items()}
        m=compare_front(r,r)
        m["aligned_render"]["jaw_left"]=(r["jaw_left"]-np.array([30,0])).tolist()
        m["aligned_render"]["jaw_right"]=(r["jaw_right"]+np.array([30,0])).tolist()
        defs={"face_jaw_width":{"min":-0.5,"max":0.5}}
        self.assertEqual(geometric_seed(r,m,defs)["face_jaw_width"],-0.5)
    def test_rank_target_first(self):
        bad={"target_met":False,"score":.97,"worst_point_error":.11,"landmark_mean":.02}
        good={"target_met":True,"score":.95,"worst_point_error":.09,"landmark_mean":.03}
        self.assertGreater(rank(good),rank(bad))
    def test_precision_common_history_routing(self):
        import image_to_glb as entry
        from unittest.mock import patch
        with patch.object(entry,"digest",side_effect=["source","base"]),patch.object(entry,"load_prior",return_value={"cumulative_rounds":2}),patch.object(entry,"precision_base") as build:
            self.assertEqual(entry.select_common("image","v3","cache"),"v3")
            build.assert_not_called()
        with patch.object(entry,"digest",side_effect=["source","base"]),patch.object(entry,"load_prior",return_value=None),patch.object(entry,"precision_base",return_value="v4"),patch.object(entry,"dense_base",return_value="dense") as install:
            self.assertEqual(entry.select_common("image","v3","cache"),"dense")
            install.assert_called_once_with("v4","cache")
        with patch.object(entry,"digest",side_effect=["source","base"]),patch.object(entry,"load_prior",side_effect=ValueError("five scored rounds")),patch.object(entry,"precision_base") as build:
            with self.assertRaises(ValueError):entry.select_common("image","v3","cache")
            build.assert_not_called()
        self.assertIn("lid_L_upper_arch",AXES["eyes"])
        self.assertIn("precision_lip_upper_R_border",AXES["mouth"])
    def test_local_residual_proposal_only_observed(self):
        from fit_front_image import detail_proposal
        defs={
            "detail_eye_L_upper_inner_height":{"default":0.,"min":-1.,"max":1.,"group":"目","dense_observation":{"ids":[10],"axis":1,"signed_effect_ipd":-.03}},
            "detail_nose_middle_projection":{"default":0.,"min":-1.,"max":1.,"group":"鼻"},
            "detail_brow_L_arch_height":{"default":0.,"min":-1.,"max":1.,"group":"眉","dense_observation":{"ids":[11],"axis":1,"signed_effect_ipd":-.03}}}
        m={"dense_boundary":{"local_residual_ipd":{"10":[0.,-.03],"11":[0.,-.1]}}}
        p=detail_proposal({},defs,m)
        self.assertEqual(p,{"detail_eye_L_upper_inner_height":.6})
    def test_local_residual_proposal_bounds(self):
        from fit_front_image import detail_proposal
        d={"detail_lip_upper_center_border_height":{"default":0.,"min":-1.,"max":1.,"group":"口","dense_observation":{"ids":[1],"axis":1,"signed_effect_ipd":-.01}}}
        p=detail_proposal({"detail_lip_upper_center_border_height":.9},d,{"dense_boundary":{"local_residual_ipd":{"1":[0.,-1.]}}})
        self.assertEqual(p["detail_lip_upper_center_border_height"],1.)
    def test_caps(self):
        for rounds,budget,jobs in [(6,100,2),(5,101,2),(5,100,3),(0,1,1)]:
            with self.assertRaises(ValueError):run("x","y","z",rounds,budget,jobs)
    def test_min_region_gate(self):
        p={k:np.asarray(v,dtype=float).copy() for k,v in self.ref.items()}
        for k in p:
            if k.startswith("lip"):p[k]+=np.array([8,0])
        a=compare_front(self.ref,p)
        self.assertEqual(min(a["region_scores"].values()),a["score"])
        self.assertLess(a["score"],.95)
        self.assertFalse(a["target_met"])


    def test_pixel_edges_identical_and_shifted(self):
        from PIL import ImageDraw
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"a.png"; b=Path(td)/"b.png"
            image=Image.new("L",(320,320),40)
            draw=ImageDraw.Draw(image)
            for y in range(100,190,10): draw.line((70,y,280,y),fill=230,width=2)
            image.save(a)
            image.transform(image.size,Image.Transform.AFFINE,(1,0,0,0,1,4)).save(b)
            m=compare_front(self.ref,self.ref)
            same=pixel_edge_diagnostics(a,a,self.ref,m)["regions"]
            moved=pixel_edge_diagnostics(a,b,self.ref,m)["regions"]
            self.assertEqual(same["eyes"]["state"],"measured")
            self.assertAlmostEqual(same["eyes"]["symmetric_edge_error_ipd"],0)
            self.assertGreater(moved["eyes"]["symmetric_edge_error_ipd"],0)

    def test_overlay_has_unblended_render_panel(self):
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"a.png";b=Path(td)/"b.png";out=Path(td)/"overlay.png"
            Image.new("RGB",(320,320),"red").save(a)
            Image.new("RGB",(320,320),"blue").save(b)
            overlay(a,b,self.ref,compare_front(self.ref,self.ref),out)
            with Image.open(out) as im:
                self.assertEqual(im.size,(1280,344))
                self.assertEqual(im.getpixel((330,50)),(0,0,255))

if __name__=="__main__":unittest.main()


