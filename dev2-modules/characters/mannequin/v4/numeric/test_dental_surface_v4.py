import unittest
import numpy as np
from dental_surface_v4 import place,probe

class DentalSurfaceTests(unittest.TestCase):
    def test_sampled_skin_clearance_rigid_row(self):
        body=np.array([[-.1,1.45,.14],[.1,1.45,.14],[0,1.55,.14]])
        tooth=np.array([[.025,1.49,.1405],[.026,1.49,.1405],[.025,1.491,.1405]])
        tr=np.array([[0,1,2]])
        def mesh(n):return (body if n=="ContinuousBody" else tooth),tr
        result=place(mesh,["Lower_Tooth_L4"])
        self.assertAlmostEqual(result["row_translation_posterior_m"]["Lower"],.00068)
        self.assertFalse(result["after"])
        self.assertTrue(result["before"])
    def test_excessive_interference_rejected(self):
        body=np.array([[-.1,1.45,.14],[.1,1.45,.14],[0,1.55,.14]])
        tooth=np.array([[.025,1.49,.145],[.026,1.49,.145],[.025,1.491,.145]])
        tr=np.array([[0,1,2]])
        with self.assertRaisesRegex(ValueError,"2.5 mm"):
            place(lambda n:(body if n=="ContinuousBody" else tooth,tr),["Lower_Tooth_L4"])
if __name__=="__main__":unittest.main()
