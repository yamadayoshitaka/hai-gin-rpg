import json, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image
from appearance_metric_v4 import measure, local_ssim, gradient, rgb_luma, color_proposal
from fit_front_image import rank,accept,search_goal
from regression_history import load_prior
import sys
sys.path.insert(0,str(Path(__file__).parent/"numeric"))
from appearance_materials import texture_adjust

class PixelTests(unittest.TestCase):
    def test_identical_and_rgb_structure_degradation(self):
        a=np.tile(np.linspace(.15,.85,80,dtype=np.float32),(80,1))
        a=np.stack([a,a,a],-1);b=np.roll(a,15,axis=1)
        mas=np.ones(a.shape[:2],bool)
        def score(x,y):
            a,b=rgb_luma(x),rgb_luma(y)
            return measure(x,y,mas,local_ssim(a,b),gradient(a),gradient(b),mas)
        same=score(a,a);changed=score(a,b)
        self.assertAlmostEqual(same["score"],1.,places=5)
        self.assertGreater(changed["rgb_mae"],0)
        self.assertLess(changed["ssim"],same["ssim"])
        self.assertLess(changed["score"],same["score"])
    def test_invalid_coverage(self):
        a=np.ones((80,80,3),np.float32)*.5;m=np.ones((80,80),bool);z=np.zeros_like(m)
        r=measure(a,a,m,np.ones_like(m),np.zeros((80,80,2)),np.zeros((80,80,2)),z)
        self.assertEqual(r["state"],"unobservable")
    def test_appearance_rank_prefers_better_pixels_same_shape(self):
        def m(p):return {"target_met":False,"score":.90,"worst_point_error":.08,"appearance":{"score":p,"unobservable_groups":[]}}
        self.assertGreater(rank(m(.8)),rank(m(.5)));self.assertTrue(accept(m(.8),m(.5)))
        bad=m(.9);bad["score"]=.85;self.assertFalse(accept(bad,m(.5)))
    def test_search_goal_requires_pixel_and_observability(self):
        m={"target_met":True,"score":.99,"appearance":{"score":.97,"unobservable_groups":["hair"]}}
        self.assertFalse(search_goal(m));m["appearance"]["unobservable_groups"]=[];self.assertTrue(search_goal(m))
    def test_material_lip_mask_and_alpha(self):
        x=np.zeros((64,64,4),np.uint8);x[:,:,:3]=128;x[:,:,3]=200
        mask=np.zeros((64,64),np.float32);mask[18:34,25:40]=1
        y=np.asarray(texture_adjust(Image.fromarray(x),[1,1,1],1,mask,[.65,1.2,.9]))
        self.assertTrue(np.array_equal(y[mask==0],x[mask==0]))
        self.assertTrue(np.all(y[:,:,3]==200))
        self.assertLess(y[20,30,0],128);self.assertGreater(y[20,30,1],128)
    def test_color_proposal_uses_image_pixels_not_constant(self):
        metrics={"appearance":{"regions":{"skin":{"state":"measured","reference_rgb_median":[.4,.5,.6],"render_rgb_median":[.6,.5,.4]}}}}
        defs={"appearance_skin_"+c:{"min":.55,"max":1.55,"default":1.} for c in ["red","green","blue"]}
        p=color_proposal(metrics,{},defs)
        self.assertLess(p["appearance_skin_red"],1);self.assertGreater(p["appearance_skin_blue"],1)
        self.assertNotIn("appearance_skin_green",p)
class HistoryTests(unittest.TestCase):
    def test_exhausted(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"image-regression-ledger.json").write_text(json.dumps({"a":{"completed_rounds":5}}))
            with self.assertRaisesRegex(ValueError,"five"):load_prior("a","b",p)
    def test_resume_exact_base(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"image-x-fit-evidence.json").write_text(json.dumps({"source_sha256":"a","v3_common_sha256":"b","cumulative_rounds":1,"rounds":[{"round":1,"trials":[]}],"best_params_internal":{"values":{"x":.1}}}))
            self.assertEqual(load_prior("a","b",p)["best_values"],{"x":.1})
            with self.assertRaisesRegex(ValueError,"base SHA"):load_prior("a","c",p)
if __name__=="__main__":unittest.main()
