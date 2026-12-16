import json,sys,math
from pathlib import Path
sites=json.loads(Path(sys.argv[1]).read_text())
assert len(sites)==34 and len({s['id'] for s in sites})==34
for s in sites:
    w,d=s['size']
    assert w>0 and d>0,s['id']
    floors=s.get('floors') or []
    assert sorted(f['level'] for f in floors)==list(range(len(floors))),s['id']
    for f in floors:
        rooms=f['rooms']; ids={r['id'] for r in rooms}
        assert rooms and len(ids)==len(rooms),s['id']
        graph={i:set() for i in ids}
        for a,b in f['links']:
            assert a in ids and b in ids and a!=b,s['id']
            graph[a].add(b);graph[b].add(a)
        seen=set();todo=[rooms[0]['id']]
        while todo:
            a=todo.pop()
            if a in seen:continue
            seen.add(a);todo.extend(graph[a]-seen)
        assert seen==ids,(s['id'],f['level'],'disconnected rooms')
        for r in rooms:
            x,y,rw,rd=r['rect']
            assert all(math.isfinite(v) for v in (x,y,rw,rd))
            assert x>=0 and y>=0 and rw>=2.5 and rd>=2.5 and x+rw<=w+.01 and y+rd<=d+.01,(s['id'],r['id'])
print('34 regional layouts checked; physical collision and stair traversal remain unverified')
