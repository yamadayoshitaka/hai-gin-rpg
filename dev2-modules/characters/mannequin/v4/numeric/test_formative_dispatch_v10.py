import os,unittest,json
from pathlib import Path
import numpy as np
from formative_dispatch_v10 import new_registry,catalog,partition
from projection_probe_v10 import focus_for,image_rmse
from material_depth_v10 import iris_geometry
from PIL import Image

class Contract(unittest.TestCase):
    def test_new_keys(self):
        spec={'controls':{k:s for d in new_registry().values() for k,s in d.items()}}
        self.assertEqual(len(spec['controls']),50)
        for k,s in spec['controls'].items():
            for v in (s['minimum'],s['default'],(s['minimum']+s['maximum'])/2,s['maximum']):
                self.assertEqual(partition({k:v},spec),{s['stage']:{s['native_id']:v}})
    def test_invalid(self):
        s={'controls':{k:s for d in new_registry().values() for k,s in d.items()}}
        k=next(iter(s['controls']))
        for v in (True,float('nan'),float('inf'),1e12,'0'):
            with self.assertRaises(ValueError):partition({k:v},s)
    def test_unknown(self):
        with self.assertRaises(ValueError):partition({'not_a_control':0},{'controls':{}})
    def test_projection_focus(self):
        for name,f in [('eye_lip:eye_left_section','eyes'),('nose_brow:nose.root','face'),('depth_material:L.iris.limbus','eyes'),
                       ('hair_section:root_spread_mm','head'),('local:leg.width','body')]:
            self.assertEqual(focus_for(name,{}),f)
    def test_iris_island_reject(self):
        with self.assertRaises(ValueError):iris_geometry(np.ones((100,100,3),np.uint8)*155)
@unittest.skipUnless(os.environ.get('V10_V9_INPUTS'),'requires actual protected V9 inputs')
class RealCatalog(unittest.TestCase):
    def test_all_inputs_have_numeric_route(self):
        p=Path(os.environ['V10_V9_INPUTS'])
        s=catalog(p/'neutral_v8_editable.glb',p/'dense_common.glb',p/'v7_master.json')
        self.assertEqual(s['active_count'],6421)
        for k,r in s['controls'].items():
            for v in (r['minimum'],r['default'],(r['minimum']+r['maximum'])/2,r['maximum']):
                self.assertEqual(partition({k:v},s),{r['stage']:{r['native_id']:v}})
        self.assertFalse(s['full_image_regression_connected'])
if __name__=='__main__':unittest.main()
