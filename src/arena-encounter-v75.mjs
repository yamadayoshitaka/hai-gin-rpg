export function enemyAppearance(role,index){if(role==='mob')return {heightM:1.66+(index%5)*.025,width:.92+(index%3)*.035,depth:.94,bald:true,build:'標準'};if(role==='midboss')return index%2?{heightM:1.91,width:1.13,depth:1.06,bald:false,build:'長身'}:{heightM:1.78,width:1.27,depth:1.20,bald:false,build:'がっしり'};return {heightM:1.98,width:1.25,depth:1.16,bald:false,build:'大柄'}}
export function openingDialogue(role,count){const name=role==='mob'?'警備兵':role==='midboss'?'隊長':'敵将';return [{speaker:name,text:'止まれ。ここから先へ進むつもりか？'},{speaker:'主人公',text:'道を開けてくれ。無用な戦いはしたくない。'},{speaker:name,text:count>1?'ならば剣で示せ。各員、構えろ！':'ならば、剣で決着をつけよう。'}]}
export function encounterSpecs(mode){
 const n=mode==='army50'?50:mode==='army25'?25:mode==='army10'?10:mode==='duel'?1:3;
 return Array.from({length:n},(_,i)=>{const role=n===1?'boss':n===3?(i===0?'boss':'mob'):i===n-1?'boss':i===Math.floor(n*.45)||i===Math.floor(n*.75)?'midboss':'mob';return {index:i,role,...enemyAppearance(role,i),engageAt:i===0?0:3.5+Math.min(5,Math.floor(i/5))+(i%3)*.65,maxHP:role==='mob'?10:100,name:role==='mob'?'雑兵':role==='midboss'?'中ボス':'大ボス'}})
}
export function spawnFormation(specs,passable,ground,origin=[116,116],extent=232){
 const positions=[];const valid=(x,z)=>x+origin[0]>2&&z+origin[1]>2&&x+origin[0]<extent-2&&z+origin[1]<extent-2&&passable(x,z)&&!positions.some(p=>Math.hypot(x-p.x,z-p.z)<2.2);
 for(const spec of specs){const i=spec.index,angle=i*2.399963;let p=null;if(i<3){const x=i===0?0:i===1?4.5:-4.5,z=i===0?1.4:6;if(valid(x,z))p={x,z}}
  const radius=spec.role==='boss'&&specs.length>3?65:spec.role==='midboss'?37:15+Math.floor(i/5)*7;
  for(let attempt=0;!p&&attempt<360;attempt++){const a=angle+attempt*.43,r=radius+(attempt%11-5)*1.9+Math.floor(attempt/55)*8,x=Math.round(Math.cos(a)*r),z=Math.round(Math.sin(a)*r);if((i===0?Math.hypot(x,z+1.4)>=2.5:Math.hypot(x,z+1.4)>=9)&&valid(x,z))p={x,z}}
  for(let z=3;!p&&z<extent-3;z+=3)for(let x=3;!p&&x<extent-3;x+=3){const xx=x-origin[0],zz=z-origin[1];if(Math.hypot(xx,zz+1.4)>=(i===0?2.5:9)&&valid(xx,zz))p={x:xx,z:zz}}
  if(!p)throw Error('敵配置に必要な通行可能地点が不足');positions.push({...p,y:ground(p.x,p.z),role:spec.role})
 }return positions;
}
export function supportLift(points,ground){let correction=0;for(const p of points){const y=ground(p.x,p.z);if(Number.isFinite(y)&&Number.isFinite(p.y))correction=Math.max(correction,y+(p.radius||0)-p.y)}return Math.max(0,Math.min(2.8,correction))}
export function usableItem(type){return !!type&&['heal','mp_restore','squad_buff'].includes(type.kind)}
export function itemEffect(type,{hp,sp},buffs,clock){if(!usableItem(type))return null;const result={hp,sp,buffs:{...buffs}};if(type.kind==='heal'){if(hp>=100)return null;result.hp=Math.min(100,hp+type.healHp)}else if(type.kind==='mp_restore'){if(sp>=100)return null;result.sp=Math.min(100,sp+type.restoreMp)}else for(const stat of ['attack','defense','speed'])if(type[stat]>0){const old=result.buffs[stat];result.buffs[stat]={amount:Math.max(old?.until>clock?old.amount:0,type[stat]),until:clock+type.duration}}return result}

/** Choose reachable same-storey enemies first; never target a corpse. */
export function nearestOpponent(entries,player,playerY,current){const rank=e=>Math.hypot(e.x-player.x,e.z-player.z,e.y-playerY);const alive=entries.filter(e=>e.hp>0).sort((a,b)=>Number(b.sameFloor)-Number(a.sameFloor)||rank(a)-rank(b)||a.index-b.index);return alive[0]?.index??current}
export function contactGap(a,b){return Math.max(.88,Math.min(1.45,((a.width||1)+(b.width||1))*.57))}
export function frameDistance(horizontalFov,verticalFov,span,height){return Math.max(3.1,span/(2*Math.tan(horizontalFov/2))/.78,height/(2*Math.tan(verticalFov/2))/.78)}
