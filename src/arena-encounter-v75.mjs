export function encounterSpecs(mode){
 const n=mode==='army50'?50:mode==='army25'?25:mode==='army10'?10:mode==='duel'?1:3;
 return Array.from({length:n},(_,i)=>{const role=n===1?'boss':n===3?(i===0?'boss':'mob'):i===n-1?'boss':i===Math.floor(n*.45)||i===Math.floor(n*.75)?'midboss':'mob';return {index:i,role,maxHP:role==='mob'?10:100,name:role==='mob'?'雑兵':role==='midboss'?'中ボス':'大ボス'}})
}
export function spawnFormation(specs,passable,ground,origin=[116,116],extent=232){
 const positions=[];const valid=(x,z)=>x+origin[0]>2&&z+origin[1]>2&&x+origin[0]<extent-2&&z+origin[1]<extent-2&&passable(x,z)&&!positions.some(p=>Math.hypot(x-p.x,z-p.z)<2.2);
 for(const spec of specs){const i=spec.index,angle=i*2.399963;let p=null;if(i<3){const x=i===0?0:i===1?2.2:-2.2,z=i===0?1.4:2;if(valid(x,z))p={x,z}}
  const radius=spec.role==='boss'&&specs.length>3?65:spec.role==='midboss'?37:9+Math.floor(i/5)*7;
  for(let attempt=0;!p&&attempt<360;attempt++){const a=angle+attempt*.43,r=radius+(attempt%11-5)*1.9+Math.floor(attempt/55)*8,x=Math.round(Math.cos(a)*r),z=Math.round(Math.sin(a)*r);if(valid(x,z))p={x,z}}
  for(let z=3;!p&&z<extent-3;z+=3)for(let x=3;!p&&x<extent-3;x+=3){const xx=x-origin[0],zz=z-origin[1];if(valid(xx,zz))p={x:xx,z:zz}}
  if(!p)throw Error('敵配置に必要な通行可能地点が不足');positions.push({...p,y:ground(p.x,p.z),role:spec.role})
 }return positions;
}
export function supportLift(points,ground){let correction=0;for(const p of points){const y=ground(p.x,p.z);if(Number.isFinite(y)&&Number.isFinite(p.y))correction=Math.max(correction,y+(p.radius||0)-p.y)}return Math.max(0,Math.min(2.8,correction))}
export function usableItem(type){return !!type&&['heal','mp_restore','squad_buff'].includes(type.kind)}
export function itemEffect(type,{hp,sp},buffs,clock){if(!usableItem(type))return null;const result={hp,sp,buffs:{...buffs}};if(type.kind==='heal'){if(hp>=100)return null;result.hp=Math.min(100,hp+type.healHp)}else if(type.kind==='mp_restore'){if(sp>=100)return null;result.sp=Math.min(100,sp+type.restoreMp)}else for(const stat of ['attack','defense','speed'])if(type[stat]>0){const old=result.buffs[stat];result.buffs[stat]={amount:Math.max(old?.until>clock?old.amount:0,type[stat]),until:clock+type.duration}}return result}
