#!/usr/bin/env python3
"""Synthetic atlas regression; never approves candidate materials automatically."""
import json, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from build_terrain_atlas import run, NAMES
with tempfile.TemporaryDirectory() as root:
    root=Path(root)
    src=root/'atlas.png'; out=root/'generated'
    img=Image.new('RGB',(256,256)); d=ImageDraw.Draw(img)
    for i in range(16):
        x,y=(i%4)*64,(i//4)*64
        d.rectangle((x,y,x+63,y+63),fill=((i*19)%256,(i*37)%256,(i*53)%256))
    img.save(src)
    run(src,out,tile_size=64,quality=75,border=2)
    manifest=json.loads((out/'manifest.json').read_text())
    assert len(manifest['tiles'])==16
    assert [t['material'] for t in manifest['tiles']]==NAMES
    assert all(t['approved'] is False for t in manifest['tiles'])
    for tile in manifest['tiles']:
        p=out/tile['texture']; assert p.is_file()
        with Image.open(p) as im:
            assert im.size==(64,64)
            assert im.format=='WEBP'
            assert max(abs(a-b) for a,b in zip(im.getpixel((0,32)),im.getpixel((63,32))))<32
            assert max(abs(a-b) for a,b in zip(im.getpixel((32,0)),im.getpixel((32,63))))<32
    for kwargs in ({'tile_size':31},{'tile_size':63},{'quality':0},{'border':32}):
        try:
            run(src,root/'invalid',**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f'invalid atlas settings accepted: {kwargs}')
    assert not (root/'invalid').exists(), 'invalid settings must not write candidate files'
    print('terrain atlas 16 material generation / unapproved gate / invalid input tests passed')
