from pathlib import Path
import sys
path=Path(sys.argv[1])
s=path.read_text()
def swap(old,new):
    global s
    if new in s:return
    if s.count(old)!=1:raise ValueError('Unexpected field version: '+old)
    s=s.replace(old,new)
swap('function castleSlashVisual(', "import {finishGear,strikeMap,taperArc} from './world-preview/src/world-field-detail.mjs';\nfunction castleSlashVisual(")
swap('walkActor.add(g.scene);','finishGear(g.scene);walkActor.add(g.scene);')
swap('u.actor=actor;u.gameParts=castleCharacterParts(actor);','finishGear(actor);u.actor=actor;u.gameParts=castleCharacterParts(actor);')
swap('Math.PI*1.18);const mat=new T.MeshBasicMaterial({color:i?', 'Math.PI*1.18);if(!hit)taperArc(geo);const mat=new T.MeshBasicMaterial({map:strikeMap(hit),color:i?')
swap('m.scale.setScalar(i?.92:1);g.add(m);','m.scale.setScalar(i?.92:1);m.userData.trailAlpha=i?.82:.64;g.add(m);')
swap('for(const m of f.g.children)m.material.opacity=(1-t)**1.5;', 'for(const m of f.g.children)m.material.opacity=(m.userData.trailAlpha??1)*(1-t)**1.5;')
swap('castleFarView?.65:.68','fps<20?.50:castleFarView?.65:.68')
swap('renderScale+(slowWindows>=3?-.08:.08)','renderScale+(fps<20?-.18:slowWindows>=3?-.08:.08)')
path.write_text(s)
