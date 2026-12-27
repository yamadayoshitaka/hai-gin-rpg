from pathlib import Path
import argparse,json
from model_data import get_cfg
from texture_v4 import make_skin,make_eye
a=argparse.ArgumentParser()
for k in ('assets','preset','out'):a.add_argument('--'+k,required=True)
a.add_argument('--skin',help='Existing UV-layout atlas only; NOT a portrait photo')
a.add_argument('--photo',help='Rights-cleared source portrait for calibrated UV bake')
a.add_argument('--photo-mapping',help='Verified correspondence JSON for --photo')
p=a.parse_args()
if bool(p.photo)!=bool(p.photo_mapping):
    a.error('--photo and --photo-mapping must be supplied together')
if p.skin and p.photo:
    a.error('--skin and --photo are mutually exclusive')
cfg=get_cfg(p.preset)
make_skin(p.assets,p.out,lip_options=cfg.get('lips',{}))
if p.skin:
    # Direct resizing of a portrait is not UV projection; only pre-unwrapped
    # anatomical atlases are accepted by this legacy override.
    make_skin(p.assets,p.out,p.skin)
if p.photo:
    from photo_uv_bake_v4 import bake
    mapping=json.loads(Path(p.photo_mapping).read_text())
    bake(p.photo,Path(p.out)/'skin_albedo.png',
         mapping['correspondences'],mapping['triangles'],p.out)
make_eye(p.assets,p.out,cfg.get('eye',{}))
