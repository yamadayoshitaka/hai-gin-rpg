const profiles={wood:{fire:1.5,ice:.8,lightning:1},grass:{fire:2,ice:1,lightning:1},stone:{fire:.4,ice:1,lightning:.6},metal:{fire:.8,ice:.7,lightning:1.5},water:{fire:0,ice:1,lightning:1},earth:{fire:.5,ice:1,lightning:.5}};
export class EnvironmentRuntime{
 constructor(damage){this.damage=damage;this.effects=new Map();}
 hit(id,amount,element,material){if(!Number.isFinite(amount)||amount<0)throw Error("Invalid amount");const profile=profiles[material];if(!profile)throw Error("Unknown material");const result=this.damage.hit(id,amount*(profile[element]??1),element);const effects=[];if(result.state!=="broken"){
 if(element==="fire"&&["wood","grass"].includes(material)){this.effects.set(id,{kind:"burn",remaining:6,accumulator:0,dps:amount*.1});effects.push("ignite");}
 if(element==="ice"){this.effects.set(id,{kind:"freeze",remaining:5});effects.push("freeze");}
 if(element==="lightning"&&["water","metal"].includes(material))effects.push("conduct");
 }else this.effects.delete(id);
 return {...result,effects};}
 tick(dt){if(!Number.isFinite(dt)||dt<0)throw Error("Invalid delta");const events=[];for(const [id,e] of this.effects){const elapsed=Math.min(dt,e.remaining);e.remaining-=elapsed;if(e.kind==="burn"){e.accumulator+=elapsed;while(e.accumulator>=1){e.accumulator-=1;const result=this.damage.hit(id,e.dps,"fire");events.push(result);if(result.state==="broken"){this.effects.delete(id);break;}}}if(e.remaining<=0){this.effects.delete(id);events.push({id,effect:e.kind==="freeze"?"thaw":"extinguish"});}}return events;}
}
