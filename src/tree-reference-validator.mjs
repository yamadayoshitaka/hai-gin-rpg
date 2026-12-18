export function validateTreeReference(d){
 const errors=[],pending=[];
 if(!d?.id)errors.push('id');
 if(!d?.source?.id)errors.push('source.id');
 for(const direction of ['front','back','left','right','top']){
 const v=d?.views?.[direction];if(!v?.image||!Array.isArray(v.outline)||v.outline.length<3)pending.push(direction);
 else if(v.outline.some(p=>!Array.isArray(p)||p.length!==2||p.some(n=>!Number.isFinite(n)||n<0||n>1)))errors.push(direction+'.outline');
 }
 for(const k of ['height','crownWidth','trunkDiameter']){
 const m=d?.dimensions?.[k];if(!m||!Number.isFinite(m.value)||m.value<=0)pending.push(k);
 else if(m.kind!=='measured'||!m.evidence)pending.push(k+'.evidence');
 }
 for(const k of ['branches','foliage','materials'])if(!Array.isArray(d?.[k])||!d[k].length)pending.push(k);
 return {errors,pending,ready:!errors.length&&!pending.length};
}
