#!/usr/bin/env python3
"""DEV2-only ZIP import: verify all assets before publishing them in registry."""
import json, pathlib, re, shutil, sys, zipfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
INBOX=ROOT/'dev2-modules/objects/upload-inbox'
OUT=ROOT/'dev2-modules/objects/map-tiles'
REG=ROOT/'dev2-modules/objects/registry.json'
NAMES={'grass':'草原','soil':'土','cobblestone':'石畳','rock':'岩','sand':'砂','snow':'雪','ice':'氷','mud':'泥','river':'川','waterfall':'滝','shallows':'浅瀬','forest_floor':'森林地面','flower_meadow':'花畑','wasteland':'荒地','lava':'溶岩','cliff':'崖'}
def fail(message): raise SystemExit('ERROR: '+message)
def validate(z):
    if 'manifest.json' not in z.namelist(): fail('manifest.json missing')
    m=json.loads(z.read('manifest.json'))
    tiles=m.get('tiles')
    if not isinstance(tiles,list) or len(tiles)!=16: fail('expected exactly 16 tiles')
    found=set()
    for tile in tiles:
        slug=tile.get('name','')
        if slug not in NAMES or slug in found: fail('unexpected or duplicate tile '+slug)
        found.add(slug)
        if tile.get('id')!='MAP_TILE_SEAMLESS_'+slug.upper(): fail('bad ID '+slug)
        for field,prefix,ext,magic in [('glb','glb','.glb',b'glTF'),('texture','generated','.webp',b'RIFF')]:
            name=prefix+'/'+slug+ext
            if tile.get(field)!=name or name not in z.namelist(): fail('missing '+name)
            info=z.getinfo(name)
            if info.file_size==0 or info.file_size>15_000_000: fail('invalid size '+name)
            head=z.read(name)[:12]
            if head[:4]!=magic or (ext=='.webp' and head[8:12]!=b'WEBP'): fail('invalid binary '+name)
    return tiles
def main():
    archives=sorted(INBOX.glob('*.zip'))
    if not archives: print('No ZIP uploaded.');return
    reg=json.loads(REG.read_text(encoding='utf-8'))
    if not isinstance(reg.get('items'),list): fail('registry format invalid')
    existing={x['id'] for x in reg['items']}
    prepared=[]
    for archive in archives:
        with zipfile.ZipFile(archive) as z:
            tiles=validate(z)
            for tile in tiles:
                slug=tile['name'];ident=tile['id']
                if ident in existing: fail('ID already registered '+ident)
                existing.add(ident)
                for source in ('glb/'+slug+'.glb','generated/'+slug+'.webp'):
                    dest=OUT/source
                    if dest.exists(): fail('file already exists '+str(dest))
                    prepared.append((dest,z.read(source)))
                prepared.append((None,{'id':ident,'name':NAMES[slug],'categoryId':'map_tile','domain':'map_tile','tileId':slug,'status':'registered','active':True,'approved':True,'surface':{'static':True,'repoPath':'dev2-modules/objects/map-tiles/glb/'+slug+'.glb'},'texture':{'repoPath':'dev2-modules/objects/map-tiles/generated/'+slug+'.webp'},'dimensions':{'width':4,'height':2.5 if slug=='cliff' else 2 if slug=='waterfall' else 0.1,'depth':4},'collision':{'type':'mesh','walkable':slug not in ('lava','cliff','waterfall')},'viewerEnabled':True}))
    for dest,data in prepared:
        if dest is None: reg['items'].append(data)
        else: dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    REG.write_text(json.dumps(reg,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for archive in archives: archive.unlink()
    print('Registered',len([x for x in prepared if x[0] is None]),'tiles, binary assets',len([x for x in prepared if x[0] is not None]))
if __name__=='__main__':main()
