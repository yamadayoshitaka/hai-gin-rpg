"""Trace-based analysis; original pixels retained; no claim of automatic landmarks."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,gaussian_filter
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
im=Image.open(src).convert('RGB')
crop=im.crop((20,87,243,330)); rgb=np.array(crop)/255.; h,w=rgb.shape[:2]
# manually traced skin-visible polygon on 2x original crop; exclude hair, eyebrows, eyes, lips.
mask=Image.new('L',(w,h));draw=ImageDraw.Draw(mask)
def polygon(points,fill=255):draw.polygon([(x/2,y/2) for x,y in points],fill=fill)
polygon([(125,243),(147,221),(197,224),(209,179),(246,143),(259,112),(281,111),(319,150),(334,206),(341,252),(330,292),(319,339),(292,374),(262,393),(235,400),(207,391),(178,372),(153,347),(137,313),(124,279)])
for poly in [[(144,199),(198,196),(206,226),(146,234)],[(264,191),(322,195),(328,232),(264,232)],[(153,177),(206,173),(212,195),(151,197)],[(267,171),(322,172),(330,193),(265,195)],[(191,319),(276,319),(280,349),(192,350)],[(105,240),(128,240),(135,290),(113,284)]]:
    polygon(poly,0)
valid=np.array(mask)>127
# fill obscured regions with closest sampled skin; blur broadly to reduce baked shadow and small texture noise.
idx=distance_transform_edt(~valid,return_distances=False,return_indices=True); filled=rgb[tuple(idx)]
filled=gaussian_filter(filled,[2.2,2.2,0])
linear=np.where(filled<=.04045,filled/12.92,((filled+.055)/1.055)**2.4)
np.save(out/'skin_observed.npy',linear.astype('float32'))
np.save(out/'front_observed.npy',np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4).astype('float32'))
crop.save(out/'front_native.png');mask.save(out/'skin_observed_mask.png')
def sample(bounds):
    a=np.asarray(im.crop(bounds))/255;v=np.median(a.reshape(-1,3),axis=0);return v.round(4).tolist()
record={'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'native_px':im.size,'crop_px':[20,87,243,330],'observed_skin_pixel_count':int(valid.sum()),'skin_sample_srgb':np.median(rgb[valid],axis=0).round(4).tolist(),'hair_palette_sample_srgb':sample((996,670,1044,699)),'iris_palette_sample_srgb':sample((1064,670,1110,698)),'method':'manual native pixel trace, nearest fill, low-pass; not physically delighted. Hidden regions inferred.'}
(out/'reference_analysis.json').write_text(json.dumps(record,indent=2))
print(record)
