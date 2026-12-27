from pathlib import Path
import argparse
from model_data import get_cfg
from texture_v4 import make_skin,make_eye
a=argparse.ArgumentParser();a.add_argument('--assets',required=True);a.add_argument('--preset',required=True);a.add_argument('--out',required=True);a.add_argument('--skin');p=a.parse_args()
make_skin(p.assets,p.out); 
if p.skin:make_skin(p.assets,p.out,p.skin)
make_eye(p.assets,p.out,get_cfg(p.preset).get('eye',{}))
