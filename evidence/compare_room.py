"""Compare embedded assets against the room that preceded the GPU remodel."""
import hashlib
import json
import struct
import subprocess
from pathlib import Path


def room(data):
    magic, version, size, length, kind = struct.unpack_from('<4sIII4s', data)
    assert (magic, version, size, kind) == (b'glTF', 2, len(data), b'JSON')
    doc = json.loads(data[20:20 + length])
    binary = memoryview(data)[28 + length:]

    def digest(index):
        view = doc['bufferViews'][index]
        start = view.get('byteOffset', 0)
        end = start + view['byteLength']
        assert end <= len(binary)
        return hashlib.sha256(binary[start:end]).hexdigest()

    def accessor(index):
        a = doc['accessors'][index]
        return a['type'], a['componentType'], a['count'], a.get('byteOffset', 0), digest(a['bufferView'])

    def mesh(index):
        for p in doc['meshes'][index]['primitives']:
            yield (doc['materials'][p['material']]['name'], accessor(p['indices']),
                   sorted((k, accessor(v)) for k, v in p['attributes'].items()))

    images = {i['name']: digest(i['bufferView']) for i in doc['images']}
    nodes = {}
    for node in doc['nodes']:
        parts = sorted(mesh(node['mesh'])) if 'mesh' in node else []
        children = sorted(doc['nodes'][i]['name'] for i in node.get('children', []))
        pose = {k: v for k, v in node.items() if k not in ('mesh', 'children')}
        nodes[node['name']] = (pose, children, parts)
    triangles = [sum(doc['accessors'][p['indices']]['count'] // 3 for p in m['primitives'])
                 for m in doc['meshes']]
    stats = dict(bytes=size, nodes=len(nodes), meshes=len(doc['meshes']), materials=len(doc['materials']),
                 images=len(images), meshTriangles=sum(triangles),
                 instancedTriangles=sum(triangles[n['mesh']] for n in doc['nodes'] if 'mesh' in n))
    return nodes, images, stats


old, previous, baseline = room(subprocess.check_output(['git', 'show', 'a00a71f:assets/room.glb']))
new, current, exported = room(Path('assets/room.glb').read_bytes())
changed = sorted(name for name in old if new.get(name) != old[name])
textures = sorted(name for name in previous if current.get(name) != previous[name])
print(json.dumps(dict(baseline=baseline, exported=exported, changedNodes=changed, changedImages=textures,
                      addedNodes=sorted(new.keys() - old), addedImages=sorted(current.keys() - previous),
                      starYumeSHA256=current['T_PadYume_BC']), indent=2))
assert changed == ['GPU_RTX5080_Gaming_Trio'], changed
assert old.keys() == new.keys()
assert old[changed[0]][:2] == new[changed[0]][:2]
assert textures == ['T_Aurora_E'] and 'T_Aurora_E' not in current
assert current.keys() - previous.keys() == {'T_GpuEdge_E', 'T_Gpu_BC'}
