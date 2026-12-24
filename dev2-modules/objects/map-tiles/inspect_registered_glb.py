"""Read-only audit of PBR images embedded in approved registered GLBs.

Usage: python inspect_registered_glb.py [--root REPO] [--output report.json]
No asset or registry files are modified.
"""
import argparse
import json
import struct
import hashlib
from pathlib import Path

def inspect_glb(path):
    data = path.read_bytes()
    if len(data) < 20 or data[:4] != b'glTF':
        raise ValueError('not a GLB')
    version, length = struct.unpack_from('<II', data, 4)
    if version != 2 or length != len(data):
        raise ValueError('invalid GLB header/length')
    chunks = []
    offset = 12
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError('truncated chunk header')
        size, kind = struct.unpack_from('<I4s', data, offset)
        offset += 8
        if size % 4 or offset + size > len(data):
            raise ValueError('invalid chunk size')
        chunks.append((kind, data[offset:offset + size]))
        offset += size
    if not chunks or chunks[0][0] != b'JSON':
        raise ValueError('missing JSON chunk')
    doc = json.loads(chunks[0][1].decode('utf-8').rstrip(' \x00'))
    binary = next((payload for kind, payload in chunks if kind == b'BIN\x00'), b'')
    views = doc.get('bufferViews', [])
    images = []
    for i, img in enumerate(doc.get('images', [])):
        item = {'index': i, 'mimeType': img.get('mimeType'), 'uri': img.get('uri')}
        if 'bufferView' in img:
            view = views[img['bufferView']]
            start = view.get('byteOffset', 0)
            end = start + view['byteLength']
            if end > len(binary):
                raise ValueError('image bufferView exceeds binary chunk')
            payload = binary[start:end]
            item.update(bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
            if payload.startswith(b'\xff\xd8'):
                item['detectedFormat'] = 'jpeg'
            elif payload.startswith(b'\x89PNG\r\n\x1a\n'):
                item['detectedFormat'] = 'png'
            elif payload.startswith(b'RIFF') and payload[8:12] == b'WEBP':
                item['detectedFormat'] = 'webp'
            else:
                item['detectedFormat'] = 'unknown'
        images.append(item)
    textures = doc.get('textures', [])
    def texture_info(slot):
        if not isinstance(slot, dict) or 'index' not in slot:
            return None
        index = slot['index']
        if index >= len(textures):
            raise ValueError('texture index out of bounds')
        return textures[index].get('source')
    materials = []
    for mat in doc.get('materials', []):
        pbr = mat.get('pbrMetallicRoughness', {})
        materials.append({
            'baseColorImage': texture_info(pbr.get('baseColorTexture')),
            'normalImage': texture_info(mat.get('normalTexture')),
            'metallicRoughnessImage': texture_info(pbr.get('metallicRoughnessTexture')),
            'roughnessFactor': pbr.get('roughnessFactor', 1),
            'metallicFactor': pbr.get('metallicFactor', 1)
        })
    warnings = []
    for material_index, material in enumerate(materials):
        for channel in ('baseColorImage', 'normalImage', 'metallicRoughnessImage'):
            image_index = material[channel]
            if image_index is None:
                warnings.append(f'material[{material_index}] missing {channel}')
            elif image_index < 0 or image_index >= len(images):
                raise ValueError(f'material[{material_index}] invalid {channel} index')
            elif images[image_index].get('detectedFormat') == 'unknown':
                warnings.append(f'material[{material_index}] unsupported embedded {channel} format')
        if not 0 <= material['roughnessFactor'] <= 1:
            warnings.append(f'material[{material_index}] roughnessFactor outside 0..1')
    if not materials:
        warnings.append('no GLB materials')
    return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
            'images': images, 'materials': materials, 'meshCount': len(doc.get('meshes', [])),
            'warnings': warnings}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    registry = json.loads((root / 'dev2-modules/objects/registry.json').read_text())
    results = []
    for row in registry['items']:
        if row.get('categoryId') != 'map_tile' or row.get('active') is not True or row.get('approved') is not True:
            continue
        repo_path = (row.get('surface') or {}).get('repoPath')
        result = {'id': row.get('id'), 'tileId': row.get('tileId'), 'repoPath': repo_path}
        try:
            if not repo_path:
                raise ValueError('missing registered surface path')
            target = (root / repo_path).resolve()
            if not target.is_relative_to(root):
                raise ValueError('path escapes repository')
            result.update(inspect_glb(target))
            result['status'] = 'inspected'
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            result.update(status='error', error=str(exc))
        results.append(result)
    report = {'registeredCount': len(results),
              'inspectedCount': sum(r['status'] == 'inspected' for r in results),
              'results': results}
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(serialized + '\n')
    else:
        print(serialized)
    if report['inspectedCount'] != report['registeredCount']:
        raise SystemExit(1)

if __name__ == '__main__':
    main()
