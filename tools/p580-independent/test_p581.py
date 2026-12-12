import unittest
import numpy as np
from calibration import calibrate
from common_registration import register
from p581_fit import fit
from p581_gate import verify

class Tests(unittest.TestCase):
    def test_projection(self):
        for direction in ("front","back","left","right","top","bottom","front_left","front_right"):
            p,d=calibrate(direction,[100,200],500)
            np.testing.assert_allclose(p[:,:3]@d,0,atol=1e-10)
            np.testing.assert_allclose(p[:,:3]@p[:,:3].T,np.eye(2)*250000,atol=1e-8)
    def test_registration(self):
        xyz=dict(zip("abcdef",[[.02,.01,.03],[-.04,.01,.03],[.01,.03,-.02],[-.01,-.02,-.03],[.03,.02,.01],[0,-.03,.04]]))
        rows=[]
        for i,d in enumerate(("front","front_left","front_right")):
            p,_=calibrate(d,[200+i*30,300],2000+i*200)
            uv={n:(p[:,:3]@v+p[:,3]).tolist() for n,v in xyz.items()}
            self.assertTrue(register(d,uv,xyz)["calibration_gate"])
            rows.append({"id":d,"group":"bald","direction":d,"anchors":uv})
        result=fit(rows)
        self.assertTrue(result["facial_fit_gate"],str(result))
        self.assertFalse(result["calibration_gate"])
    def test_release_rejects_incomplete(self):
        self.assertFalse(verify([{"character":str(i)} for i in range(4)])["releaseApproved"])
    def test_degenerate(self):
        with self.assertRaises(ValueError):
            register("front",{str(i):[i,i] for i in range(4)},{str(i):[i,0,i] for i in range(4)})

if __name__=="__main__":
    unittest.main(argv=["test_p581"])
