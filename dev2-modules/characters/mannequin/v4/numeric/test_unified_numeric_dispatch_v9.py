"""Reference-free unit and integration tests; published neutral inputs required
only for the optional full catalogue cross-check."""
import json,os,tempfile,unittest
from pathlib import Path
from unified_numeric_dispatch_v9 import partition,catalog
from local_precision_v8 import REGISTRY

class DispatchTest(unittest.TestCase):
    def setUp(self):
        self.spec={'controls':{'legacy:a':{'stage':'legacy','native_id':'a','minimum':-1.,'maximum':1.},
                  'material8:a':{'stage':'material8','native_id':'a','minimum':-.18,'maximum':.18}}}
    def test_namespaces(self):
        self.assertEqual(partition(self.spec,{'legacy:a':1.,'material8:a':-.18}),{'legacy':{'a':1.},'material8':{'a':-.18}})
    def test_empty(self):self.assertEqual(partition(self.spec,{}),{})
    def test_invalid(self):
        for v in [True,float('nan'),float('inf'),-1.001,1.001,None,'0']:
            with self.subTest(v=v),self.assertRaises(ValueError):partition(self.spec,{'legacy:a':v})
    def test_unknown_historical(self):
        for k in ['a','local:archived','unknown:a']:
            with self.assertRaises(ValueError):partition(self.spec,{k:0.})
    def test_input_mapping(self):
        with self.assertRaises(ValueError):partition(self.spec,[])
    def test_registry(self):
        self.assertEqual(len(REGISTRY),25)
        self.assertEqual(sum(k.endswith('taper') for k in REGISTRY),6)

@unittest.skipUnless(os.environ.get('V9_TEST_FIXTURES'),'Requires protected Dense and editable derived fixtures')
class FullCatalogueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path(os.environ['V9_TEST_FIXTURES'])
        cls.s=catalog(p/'neutral_v8_editable.glb',p/'dense_common.glb',p/'v7_master.json')
    def test_counts(self):
        self.assertEqual(self.s['active_count'],6371)
        self.assertEqual(self.s['per_stage'],{'curves':30,'legacy':382,'local':5904,'material6':9,'material7':11,'material8':18,'semantic':17})
        self.assertEqual(len(self.s['archived_local_ids']),1188)
        self.assertFalse(self.s['full_image_regression_connected'])
    def test_all_registry_numeric_entry(self):
        # Every registered ID must independently reach its native stage for min,
        # midpoint, default and max; this does not execute all 6371 expensive GLBs.
        for k,r in self.s['controls'].items():
            for value in (r['minimum'],(r['minimum']+r['maximum'])/2,r['default'],r['maximum']):
                self.assertEqual(partition(self.s,{k:value}),{r['stage']:{r['native_id']:value}})
    def test_archived_not_addressable(self):
        for key in self.s['archived_local_ids']:
            with self.assertRaises(ValueError):partition(self.s,{'local:'+key:0.})
    def test_new_v8_axes_and_depth(self):
        for k,v in REGISTRY.items():
            a=self.s['controls']['legacy:v8norm.'+k]
            self.assertEqual(a['observation'],v['observation'])
            self.assertEqual((a['minimum'],a['maximum']),(-1.,1.))
    def test_rebuilt_inputs(self):
        self.assertEqual(self.s['neutral_sha256'],'22ccfd5fdf6435b445beb1263f32b5f8ec3e1539f707382228d81bebf861683f')
        self.assertEqual(self.s['local_master_sha256'],'7662fdd2b6ef2c60d60c02fe2738ff4497be56d725f3ad71fdc4ca93af4c1368')
if __name__=='__main__':unittest.main()
