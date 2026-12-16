"""Apply only the movement changes to a restored live field snapshot."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
html=p.read_text()
source=Path('silver-reign-field.html').read_text()
def copy_block(old,start,end):
    global html
    i=html.index(start if start in html else old)
    j=html.index(end,i)
    first=source.index(start)
    html=html[:i]+source[first:source.index(end,first)]+html[j:]
copy_block('function stickMove(e)','let stickPointer=null,stickAxis=', 'let stageHP=')
copy_block('const walkSpeed=castleWalkSpeed','const walkSpeed=castleWalkSpeed','playerGroundSpeed=Math.hypot')
for a,b in [["slopeTravel,walkableNormal,movementBudget}","slopeTravel,walkableNormal,movementBudget,readWalkStick,wallTravel,boxContact}"],["const moving=playerActuallyMoving,requested=","const moving=playerActuallyMoving,running=moving&&playerGroundSpeed>(walkAction?.getClip().name===\"run\"?3.15:3.65)&&walkClips.some(a=>a.name===\"run\"),requested="],["(moving?\"combat_walk\":\"combat_idle\"):moving?\"walk\":\"idle\"","(moving?\"combat_walk\":\"combat_idle\"):running?\"run\":moving?\"walk\":\"idle\""],["/^(?:walk|combat_walk|crouch_walk|cover_left|cover_right)$/.test(name)","/^(?:walk|run|combat_walk|crouch_walk|cover_left|cover_right)$/.test(name)"],["const stride=/^(?:combat_)?walk$/.test(name)?1.75","const stride=name===\"run\"?2.95:/^(?:combat_)?walk$/.test(name)?1.75"]]:
    if b in html:continue
    if html.count(a)!=1:raise ValueError('Unexpected field source: '+a)
    html=html.replace(a,b)
p.write_text(html)
