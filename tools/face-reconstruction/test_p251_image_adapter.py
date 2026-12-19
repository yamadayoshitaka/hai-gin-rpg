import hashlib,json,tempfile,unittest
from pathlib import Path
from PIL import Image
from p243_image_intake import SPECS
from p251_batch_controller import inspect_group
from p251_image_adapter import import_sheet,api_sheet
def sheet(path, size=512, duplicate=False):
    im=Image.new("RGB",(3*size,2*size),(110,110,110))
    for i in range(6):
        tile=Image.new("RGB",(size,size),(110,110,110))
        tile.paste((30 if duplicate else 30+i*15,65,190),(10,10,size//2,size//2))
        im.paste(tile,(i%3*size,i//3*size))
    im.save(path)
class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.src=self.root/"lucia";self.src.mkdir()
        self.group="03_groom";self.p=self.root/"sheet.png"
    def tearDown(self):self.tmp.cleanup()
    def req(self):
        spec=SPECS[self.group];good,bad=inspect_group(self.src,self.group,spec)
        return {"character":"lucia","group":self.group,"grid":list(spec[:2]),"cell_order":spec[2],"min_native_px":512,"input_dir":str(self.src),"existing_valid":good,"missing_or_invalid":bad}
    def test_import_and_preserve(self):
        sheet(self.p);folder=self.src/self.group;folder.mkdir()
        with Image.open(self.p) as im:im.crop((0,0,512,512)).save(folder/"front.png")
        original=(folder/"front.png").read_bytes();r=import_sheet(self.req(),self.p)
        self.assertEqual(len(r["imported"]),5);self.assertEqual(r["format_cells"],6)
        self.assertFalse(r["generation_allowed"]);self.assertEqual(original,(folder/"front.png").read_bytes())
    def test_invalid_native_dimensions(self):
        sheet(self.p,256)
        with self.assertRaises(ValueError):import_sheet(self.req(),self.p)
        self.assertFalse((self.src/self.group).exists())
    def test_duplicate(self):
        sheet(self.p,duplicate=True)
        with self.assertRaises(ValueError):import_sheet(self.req(),self.p)
        self.assertFalse((self.src/self.group).exists())
    def test_stale(self):
        q=self.req();sheet(self.p);import_sheet(q,self.p)
        with self.assertRaises(ValueError):import_sheet(q,self.p)
    def test_no_paid_calls_by_default(self):
        from unittest.mock import patch
        with patch.dict("os.environ",{"P251_ALLOW_PAID_IMAGE_API":"NO"}):
            with self.assertRaises(RuntimeError):api_sheet(self.req(),None,None,self.root/"ledger",1)
        self.assertFalse((self.root/"ledger").exists())
if __name__=="__main__":unittest.main()
