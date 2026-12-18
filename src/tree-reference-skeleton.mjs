// Assemble independently observed trunk/branch paths. No hidden branches are invented.
export function assembleTreeSkeleton(parts){
 if(!Array.isArray(parts)||!parts.length)throw Error('Missing parts');
 const byId=new Map();for(const p of parts){if(!p.id||byId.has(p.id)||!['trunk','branch'].includes(p.kind)||!Array.isArray(p.points)||p.points.length<2||p.points.some(q=>!Array.isArray(q.position)||q.position.length!==3||!q.position.every(Number.isFinite)||!Number.isFinite(q.radius)||q.radius<=0)||!p.evidence)throw Error('Invalid observed part');byId.set(p.id,p);}
 const roots=parts.filter(p=>p.kind==='trunk'&&!p.parentId);if(roots.length!==1)throw Error('Expected one trunk root');
 for(const p of parts){if(p===roots[0])continue;const parent=byId.get(p.parentId);if(!parent||p.kind!=='branch'||!Number.isInteger(p.parentPoint)||!parent.points[p.parentPoint])throw Error('Invalid attachment');const a=parent.points[p.parentPoint].position,b=p.points[0].position;if(Math.hypot(...a.map((v,i)=>v-b[i]))>parent.points[p.parentPoint].radius)throw Error('Disconnected branch');const seen=new Set([p.id]);let q=parent;while(q){if(seen.has(q.id))throw Error('Cycle');seen.add(q.id);if(q===roots[0])break;q=byId.get(q.parentId);}if(q!==roots[0])throw Error('Unrooted branch');}
 return {parts,rootId:roots[0].id,status:'candidate',foliageStatus:'pending'};
}
