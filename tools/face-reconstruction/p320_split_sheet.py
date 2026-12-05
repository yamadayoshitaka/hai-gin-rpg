"""P320 one-sheet experiment. Crop native pixels, preserve aspect ratio, record provenance."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
VIEWS=['front','oblique_left','side_left','back','side_right','oblique_right']
ANGLES=[0,45,90,180,270,315]
POSES=['joy','anger','sad','fun','surprise','confused','shy','determined']
VOWELS=['A','I','U','E','O']
DETAILS=['eye','closed_lid','ear','nose','lips','oral_cavity','braid','ornament']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def boxes():
    b={}
    def row(names,xs,y0,y1):
        for name,x0,x1 in zip(names,xs,xs[1:]):b[name]=(x0+2,y0,x1-2,y1)
    row(['hair_'+v for v in VIEWS],[378,567,763,958,1152,1345,1536],33,269)
    row(['bald_'+v for v in VIEWS],[378,495,611,728,844,960,1075],342,493)
    row(POSES[:4],[1076,1190,1305,1420,1536],342,483)
    row(POSES[4:],[1076,1190,1305,1420,1536],516,659)
    row(VOWELS,[378,518,658,797,936,1075],566,690)
    row(DETAILS[:4],[3,116,226,332,442],763,864)
    row(DETAILS[4:],[3,116,226,332,442],896,989)
    b['identity']=(1,0,376,550)
    return b
def main(src,out):
    out.mkdir(parents=True,exist_ok=True)
    im=Image.open(src).convert('RGB');assert im.size==(1536,1024),'exact P320 sheet layout required'
    a={'schema':'P320','source_sha256':sha(src),'source_dimensions':list(im.size),'only_input':src.name,'additional_generated_images':0,'releaseApproved':False,'native_resolution_gate':False,'cells':{}}
    for name,box in boxes().items():
        crop=im.crop(box);raw=out/(name+'_native.png');crop.save(raw)
        hi=ImageOps.contain(crop,(1024,1024),Image.Resampling.LANCZOS);hp=out/(name+'_1024.png');hi.save(hp)
        e={'box':list(box),'native_size':list(crop.size),'native_sha256':sha(raw),'upscaled_size':list(hi.size),'upscaled_sha256':sha(hp),'native_512_pass':min(crop.size)>=512,'review_only':True}
        if name.startswith(('hair_','bald_')):e['angle']=ANGLES[VIEWS.index(name.split('_',1)[1])]
        a['cells'][name]=e
    a['native_resolution_gate']=all(x['native_512_pass'] for x in a['cells'].values());a['count']=len(a['cells']);a['status']='SPLIT_READY_EXPERIMENT_ONLY'
    (out/'sheet_audit.json').write_text(json.dumps(a,indent=2))
    names=[n for n in boxes() if n!='identity'];sheet=Image.new('RGB',(1320,1560),(42,42,42));d=ImageDraw.Draw(sheet)
    for i,n in enumerate(names):
        p=Image.open(out/(n+'_native.png'));p.thumbnail((210,228));x=i%6*220;y=i//6*260;sheet.paste(p,(x+(220-p.width)//2,y+(230-p.height)//2));d.text((x+5,y+232),n+' '+str(a['cells'][n]['native_size']),fill='white')
    sheet.save(out/'split_review.jpg',quality=94);return a
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
