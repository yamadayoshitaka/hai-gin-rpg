import unittest
from anatomical_v2_contract import MeshAudit,validate_candidate,REQUIRED_REGIONS
class ContractTests(unittest.TestCase):
    def sample(self,**kwargs):
        data=dict(vertices=2000,faces=1900,components=1,boundary_edges=0,nonmanifold_edges=0,quad_faces=1850,regions=tuple(REQUIRED_REGIONS),method="EXPLICIT_ANATOMICAL_QUADS",rigged=True,uv_valid=True,weight_valid=True,morph_valid=True,render_views=("front","side","back"))
        data.update(kwargs)
        return MeshAudit(**data)
    def test_structural_pass_still_not_approved(self):
        result=validate_candidate(self.sample())
        self.assertTrue(result["structural_pass"])
        self.assertFalse(result["approved"])
        self.assertFalse(result["placementAllowed"])
    def test_skin_is_rejected(self):
        self.assertIn("forbidden_final_method",validate_candidate(self.sample(method="BLENDER_SKIN"))["failures"])
    def test_missing_fingers_rejected(self):
        self.assertIn("missing_anatomical_regions",validate_candidate(self.sample(regions=("torso",)))["failures"])
    def test_missing_render_rejected(self):
        self.assertIn("missing_views",validate_candidate(self.sample(render_views=("front",)))["failures"])
    def test_nonmanifold_rejected(self):
        self.assertIn("nonmanifold_or_disconnected",validate_candidate(self.sample(boundary_edges=1))["failures"])
if __name__=="__main__":unittest.main()
