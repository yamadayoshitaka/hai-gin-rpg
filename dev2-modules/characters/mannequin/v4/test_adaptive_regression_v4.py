import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import adaptive_regression_v4 as a

class AdaptiveRegressionTests(unittest.TestCase):
    def test_authorized_exact_generation(self):
        row=json.loads(a.AUTH.read_text())["generations"][0]
        self.assertEqual(a.authorization(row["source_sha256"],row["base_sha256"])["max_rounds"],10)
        self.assertIsNone(a.authorization(row["source_sha256"],"different"))
        self.assertIsNone(a.authorization("unrelated"))
    def test_consumed_and_stagnant_generation(self):
        row=json.loads(a.AUTH.read_text())["generations"][0]
        with tempfile.TemporaryDirectory() as tmp,patch.object(a,"ROOT",Path(tmp)):
            p=Path(tmp)/f'authorized-{row["id"]}-evidence.json'
            d={"generation_id":row["id"],"source_sha256":row["source_sha256"],"base_sha256":row["base_sha256"],"cumulative_rounds":2,"rounds":[{"round":1,"trials":[]},{"round":2,"trials":[]}]}
            p.write_text(json.dumps(d));self.assertEqual(a.generation_receipt(row)["cumulative_rounds"],2)
            d['stop_reason']='two_ineffective_rounds';p.write_text(json.dumps(d))
            with self.assertRaises(ValueError):a.generation_receipt(row)
            d.pop('stop_reason');d['rounds']=[{"round":i,"trials":[]} for i in range(1,11)];d['cumulative_rounds']=10;p.write_text(json.dumps(d))
            with self.assertRaises(ValueError):a.generation_receipt(row)
    def test_objective_guards(self):
        def metric(shape,pixel):return {"score":shape,"appearance":{"score":pixel,"group_scores":{"eyes":pixel,"mouth":pixel}},"region_scores":{"eyes":shape,"mouth":shape},"worst_point_error":.08}
        self.assertTrue(a.admissible(metric(.61,.42),metric(.60,.40)))
        self.assertFalse(a.admissible(metric(.55,.80),metric(.60,.40)))
        self.assertFalse(a.admissible(metric(.60,.40),metric(.60,.40)))
    def test_surface_proposal_bounded_observed_only(self):
        response={"ids":["1","2"],"idgroup":{"1":"mouth","2":"brows"},"keys":["lip"],"groups":["mouth"],"neg":np.array([[[-.1],[0]],[[-.1],[0]]]),"pos":np.array([[[.1],[0]],[[.1],[0]]])}
        definitions={"lip":{"default":0.,"min":-1.,"max":1.}}
        m={"dense_boundary":{"local_residual_ipd":{"1":[.2,0.],"2":[-10,0.]}}}
        v=a.surface_proposal({},definitions,m,response,.35);self.assertGreater(v['lip'],0);self.assertLessEqual(v['lip'],.35)
        self.assertIsNone(a.surface_proposal({},definitions,m,response,.35,"nose"))
    def test_under_eye_brow_visible_hypothesis_bounded(self):
        defs={k:{"default":0.,"min":-1.,"max":1.} for k in ("detail_tearbag_R_center_volume","detail_tearbag_R_center_crease","detail_brow_L_arch_thickness","detail_brow_L_tail_thickness")}
        metric={"appearance":{"regions":{"tearbag_anatomical_R":{"state":"measured","score":.3},"tearbag_anatomical_L":{"state":"measured","score":.6},"brow_anatomical_L":{"state":"measured","score":.7},"brow_anatomical_R":{"state":"unobservable"}}}}
        out=a.visible_detail_trial({},defs,metric,None,.12,1)
        self.assertEqual(set(out),set(defs));self.assertTrue(all(0<x<=.12 for x in out.values()))
        metric["appearance"]["regions"]["tearbag_anatomical_R"]["state"]="unobservable"
        out=a.visible_detail_trial({},defs,metric,None,.12,-1)
        self.assertTrue(all(k.startswith("detail_brow") for k in out))
    def test_exact_routing_does_not_reset_other_history(self):
        import image_to_glb as entry
        auth={"base_sha256":"dense_sha"}
        with patch.object(entry,"digest",side_effect=["source","dense_sha"]),patch.object(entry,"authorization",return_value=auth),patch.object(entry,"precision_base",return_value="p"),patch.object(entry,"dense_base",return_value="dense"),patch.object(entry,"load_prior") as old:
            self.assertEqual(entry.select_common("image","v3","cache"),"dense");old.assert_not_called()

if __name__=='__main__':unittest.main()
