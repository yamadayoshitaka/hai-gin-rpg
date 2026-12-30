"""Local section contract and optional actual protected neutral GLB geometry tests."""
import os,unittest
from pathlib import Path
import numpy as np
from eye_lip_formative_v10 import section_map,eye_section,mouth_section,mouth_opening,REGISTRY
from local_mannequin_v5 import Model,effective
from anatomical_precision_v4 import aperture
from semantic_face_v6 import check

class Sections(unittest.TestCase):
    def test_positive_section(self):
        y=np.linspace(-.02,.02,401);lo=np.full(len(y),-.001);hi=np.full(len(y),.001)
        dy=section_map(y,lo,hi,lo*.25,hi*.25,.01,.01)
        self.assertTrue(np.all(np.diff(y+dy)>0))
        self.assertEqual(float(dy[0]),0.0)
        self.assertEqual(float(dy[-1]),0.0)
    def test_invalid(self):
        x=np.zeros(1)
        with self.assertRaises(ValueError):section_map(x,x,x,x,x,.01,.01)
    def test_controls(self):
        self.assertEqual(len(REGISTRY),4)
        for lo,hi,df in REGISTRY.values():self.assertTrue(lo<=df<=hi)

@unittest.skipUnless(os.environ.get('V10_EYE_LIP_FIXTURE'),'Actual editable neutral GLB fixture required')
class ActualSections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m=Model(os.environ['V10_EYE_LIP_FIXTURE']);cls.m=m;cls.body=effective(m,'ContinuousBody');cls.t=m.t['ContinuousBody']
        cls.aps={s:aperture(cls.body,cls.t,effective(m,'Eyeball_'+s),m.t['Eyeball_'+s]) for s in ('L','R')}
        cls.mouth=mouth_opening(cls.body,cls.t)
    def test_eye_axes_samples(self):
        for s,ap in self.aps.items():
            self.assertTrue(np.array_equal(eye_section(self.body,ap,s,0.),np.zeros_like(self.body)))
            for a in (.5,1.):
                d=eye_section(self.body,ap,s,a)
                self.assertTrue(np.any(d))
                self.assertTrue(np.all(d[self.body[:,0]*(1 if s=='L' else -1)<=0]==0))
                check('ContinuousBody',self.body,self.body+d,self.t)
    def test_mouth_axes_samples(self):
        self.assertTrue(np.array_equal(mouth_section(self.body,self.mouth,0.,0.),np.zeros_like(self.body)))
        for x in ((.5,0),(1.,0),(0,.5),(0,1.),(.5,.5),(1.,1.)):
            d=mouth_section(self.body,self.mouth,*x);self.assertTrue(np.any(d));check('ContinuousBody',self.body,self.body+d,self.t)
    def test_combination(self):
        d=sum((eye_section(self.body,ap,s,1.) for s,ap in self.aps.items()),np.zeros_like(self.body))+mouth_section(self.body,self.mouth,1.,1.)
        check('ContinuousBody',self.body,self.body+d,self.t)

if __name__=='__main__':unittest.main()
