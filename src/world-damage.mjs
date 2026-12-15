const elements=new Set(['physical','fire','ice','lightning','wind']);
const validId=id=>typeof id==='string'&&/^-?\d+:-?\d+$/.test(id);
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export function restoreDamage(raw){
 const out={craters:[],trees:{},rocks:{}};if(!raw||typeof raw!=='object')return out;
 out.craters=(Array.isArray(raw.craters)?raw.craters:[]).filter(c=>c&&[c.x,c.z,c.radius,c.depth].every(Number.isFinite)&&c.radius>0&&c.radius<=20&&c.depth>0&&c.depth<=8).slice(-2048);
 for(const [id,s] of Object.entries(raw.trees??{}).slice(0,10000)){
 if(!validId(id)||!s||!Number.isFinite(s.hp))continue;
 out.trees[id]={hp:clamp(s.hp,0,100),element:elements.has(s.element)?s.element:'physical',fallen:s.hp<=0,burning:!!s.burning&&s.hp>0,frozen:!!s.frozen,charred:!!s.charred,scorched:!!s.scorched};
 }for(const [id,s] of Object.entries(raw.rocks??{}).slice(0,10000)){if(validId(id)&&s&&Number.isFinite(s.hp))out.rocks[id]={hp:clamp(s.hp,0,80),broken:s.hp<=0};}return out;
}
export function hitTree(state,id,damage,element='physical'){
 if(!validId(id)||!Number.isFinite(damage)||damage<=0)return null;
 if(!elements.has(element))element='physical';
 const old=state.trees[id]??{hp:100};if(old.hp<=0)return old;
 const s={...old,hp:clamp(old.hp-damage*(old.frozen&&element==='physical'?1.5:1),0,100),element};
 if(element==='fire'){s.burning=true;s.frozen=false;}
 if(element==='ice'){s.frozen=true;s.burning=false;}
 if(element==='lightning'){s.scorched=true;s.burning=true;}
 s.fallen=s.hp===0;if(s.fallen&&s.burning){s.charred=true;s.burning=false;}
 return state.trees[id]=s;
}
export function advanceTreeDamage(state,dt,weather){
 const changed=[];if(!Number.isFinite(dt)||dt<=0)return changed;
 for(const [id,s] of Object.entries(state.trees)){
 if(!s.burning||s.fallen)continue;
 if(weather==='rain'||weather==='storm'||weather==='snow'){s.burning=false;s.charred=true;changed.push(id);continue;}
 const oldHp=s.hp;s.hp=Math.max(0,s.hp-dt*3);
 if(s.hp===0){s.fallen=true;s.charred=true;s.burning=false;}
 if(Math.ceil(oldHp/20)!==Math.ceil(s.hp/20)||s.fallen)changed.push(id);
 }return changed;
}
export function addCrater(state,x,z,radius,depth){
 if(![x,z,radius,depth].every(Number.isFinite)||radius<2||depth<=0||state.craters.length>=2048)return null;
 const c={x,z,radius:Math.min(20,radius),depth:Math.min(8,depth)};state.craters.push(c);return c;
}
export function hitRock(state,id,power,element='physical'){if(!validId(id)||!Number.isFinite(power)||power<=0)return null;state.rocks??={};const old=state.rocks[id]??{hp:80};const hp=clamp(old.hp-power*(element==='lightning'?1.25:1),0,80);return state.rocks[id]={hp,broken:hp===0};}
