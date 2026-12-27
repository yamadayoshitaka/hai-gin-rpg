from pathlib import Path
import argparse
from model_data import get_cfg
from texture_v4 import make_skin,make_eye
a=argparse.ArgumentParser();a.add_argument('--assets',required=True);a.add_argument('--preset',required=True);a.add_argument('--out',required=True);a.add_argument('--skin');p=a.parse_args()
cfg=get_cfg(p.preset)
make_skin(p.assets,p.out,lip_options=cfg.get('lips',{})); 
if p.skin:make_skin(p.assets,p.out,p.skin)
make_eye(p.assets,p.out,cfg.get('eye',{}))
