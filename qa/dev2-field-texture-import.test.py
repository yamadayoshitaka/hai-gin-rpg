#!/usr/bin/env python3
"""Offline contract test for optional photo texture import; never edits registry."""
import hashlib,json,pathlib,struct,subprocess,sys,tempfile,zlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
GEN=ROOT/"dev2-modules/objects/unified/engine/build_field_candidates.py"

def png():
    raw=b"\x00\xff\x80\x40\xff"
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")

with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp);tex=root/"textures";tex.mkdir()
    data=png();(tex/"bark.png").write_bytes(data)
    manifest={"license":"CC0-1.0","sourceUrl":"https://example.org/test-fixture","materials":{"bark":{"baseColor":"bark.png","sha256":hashlib.sha256(data).hexdigest(),"normal":"bark.png","normalSha256":hashlib.sha256(data).hexdigest(),"metallicRoughness":"bark.png","metallicRoughnessSha256":hashlib.sha256(data).hexdigest()}}}
    cfg=root/"textures.json";cfg.write_text(json.dumps(manifest))
    cmd=[sys.executable,str(GEN),str(root/"out"),"--texture-root",str(tex),"--texture-manifest",str(cfg)]
    subprocess.run(cmd,check=True,capture_output=True,text=True)
    generated=json.loads((root/"out"/"manifest.json").read_text())
    assert generated["registryMutation"] is False
    assert generated["textureProvenance"]==manifest
    assert all(value is False for value in generated["qualityGates"].values())
    for name in ("broadleaf_tree","conifer_tree","shrub","boulder","fallen_log"):
        b=(root/"out"/(name+".glb")).read_bytes()
        jlen,kind=struct.unpack_from("<I4s",b,12)
        assert kind==b"JSON"
        doc=json.loads(b[20:20+jlen])
        assert len(doc["images"])==3
        assert doc["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]==0
        assert doc["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"]==[1,1,1,1]
        assert doc["materials"][0]["normalTexture"]["index"]==1
        assert doc["materials"][0]["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]==2
        assert all("TEXCOORD_0" in x["attributes"] for x in doc["meshes"][0]["primitives"])
        assert doc["images"][0]["mimeType"]=="image/png"
    manifest["materials"]["bark"]["sha256"]="0"*64
    cfg.write_text(json.dumps(manifest))
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode!=0 and "checksum mismatch" in result.stderr
    manifest["materials"]["bark"]["baseColor"]="../escape.png"
    cfg.write_text(json.dumps(manifest))
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode!=0 and "invalid texture path" in result.stderr
    manifest["materials"]["bark"]["baseColor"]="bark.png"
    (tex/"bark.png").write_bytes(b"not a png")
    manifest["materials"]["bark"]["sha256"]=hashlib.sha256(b"not a png").hexdigest()
    cfg.write_text(json.dumps(manifest))
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode!=0 and "invalid PNG texture header" in result.stderr
    # A syntactically signed PNG with zero dimensions must still be rejected.
    malformed=bytearray(png())
    struct.pack_into(">I",malformed,16,0)
    (tex/"bark.png").write_bytes(malformed)
    manifest["materials"]["bark"]["sha256"]=hashlib.sha256(malformed).hexdigest()
    cfg.write_text(json.dumps(manifest))
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode!=0 and "texture dimensions out of range" in result.stderr
    # A file with a .jpg extension and matching digest is not necessarily JPEG.
    (tex/"bark.jpg").write_bytes(b"not a jpeg")
    manifest["materials"]["bark"]["baseColor"]="bark.jpg"
    manifest["materials"]["bark"]["sha256"]=hashlib.sha256(b"not a jpeg").hexdigest()
    cfg.write_text(json.dumps(manifest))
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode!=0 and "invalid JPEG texture header" in result.stderr
print("PASS: verified PBR PNG embedding; checksum, traversal, invalid signatures and zero dimensions rejected")
