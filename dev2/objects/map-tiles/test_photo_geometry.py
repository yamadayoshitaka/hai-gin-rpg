"""Structural fixture only: never presented as visual-quality evidence."""
import unittest,tempfile,json,struct
from pathlib import Path
from PIL import Image
import build_photo_glb as builder

class MeshTests(unittest.TestCase):
    def test_all_registered_surfaces(self):
        prior=builder.ROOT
        with tempfile.TemporaryDirectory() as tmp:
            builder.ROOT=Path(tmp)
            reg=json.loads(builder.REGISTRY.read_text())
            rows=[r for r in reg['items'] if r.get('categoryId')=='map_tile' and r.get('active') is True and r.get('approved') is True]
            self.assertEqual(len(rows),16)
            for r in rows:
                tile=r['tileId'];folder=Path(tmp)/tile;folder.mkdir()
                maps={}
                for k in ('basecolor','normal','roughness','height'):
                    im=Image.new('RGB' if k in ('basecolor','normal') else 'L',(64,64),(128,128,255) if k in ('basecolor','normal') else 200)
                    im.save(folder/(k+'.jpg'))
                    maps[k]={'path':tile+'/'+k+'.jpg'}
                res=builder.build({'tileId':tile,'maps':maps})
                self.assertGreater(res['vertices'],4)
                self.assertGreater(res['triangles'],2)
                self.assertFalse(res['geometryQualityApproved'])
                raw=(Path(tmp)/res['path']).read_bytes()
                magic,version,size,n,kind=struct.unpack_from('<4sIIII',raw)
                self.assertEqual((magic,version,size,kind),(b'glTF',2,len(raw),0x4e4f534a))
                doc=json.loads(raw[20:20+n]);a=doc['accessors'][0]
                self.assertGreater(a['max'][0]-a['min'][0],0)
                if r['dimensions']['height']>1:self.assertGreater(a['max'][1]-a['min'][1],1)
            builder.ROOT=prior

if __name__=='__main__':unittest.main()
