// Silver Reign: independent open-world state engine, no legacy chapter dependency.
export const NATIONS=Object.freeze(['celestia','norvein','valgras','leandor','iris','almarest','estria','kazal','veltra','frostville','elvasia','soleil']);
const clamp=(v,min,max)=>Math.max(min,Math.min(max,v));
const pair=(a,b)=>[a,b].sort().join(':');
const checkNation=id=>{if(!NATIONS.includes(id))throw new Error('Unknown nation: '+id);};
export function createWorldState(){return {version:1,day:0,nations:Object.fromEntries(NATIONS.map(id=>[id,{resources:100,publicSupport:60,civilianSafety:100}])),relations:{},territories:{},completedEvents:[],characterTrust:{},evidence:0,warDamage:0};}
export function setDiplomacy(state,a,b,delta){checkNation(a);checkNation(b);if(a===b||!Number.isFinite(delta))throw new Error('Invalid diplomacy');const key=pair(a,b);state.relations[key]=clamp((state.relations[key]??0)+delta,-100,100);return state.relations[key];}
export function relationStatus(state,a,b){const v=state.relations[pair(a,b)]??0;return v<=-60?'war':v>=60?'alliance':v<=-20?'hostile':v>=20?'friendly':'neutral';}
export function registerTerritory(state,id,owner){checkNation(owner);if(!id||Object.hasOwn(state.territories,id))throw new Error('Invalid or duplicate territory');state.territories[id]={owner};}
export function transferTerritory(state,id,owner){checkNation(owner);if(!Object.hasOwn(state.territories,id))throw new Error('Unknown territory');state.territories[id].owner=owner;}
export function advanceDays(state,days=1){if(!Number.isSafeInteger(days)||days<0)throw new Error('Invalid days');state.day+=days;return state.day;}
export function applyBattle(state,{attacker,defender,activeCombatants,damage=0,territoryId,winner}){checkNation(attacker);checkNation(defender);if(attacker===defender||!Number.isInteger(activeCombatants)||activeCombatants<2||activeCombatants>100||!Number.isFinite(damage)||damage<0||damage>100||![attacker,defender].includes(winner))throw new Error('Invalid battle');if(territoryId&&state.territories[territoryId]?.owner!==defender)throw new Error('Invalid battle territory');setDiplomacy(state,attacker,defender,-30);state.warDamage+=damage;state.nations[defender].civilianSafety=clamp(state.nations[defender].civilianSafety-damage,0,100);if(territoryId&&winner===attacker)transferTerritory(state,territoryId,attacker);}
export function availableEvents(state,events){return events.filter(e=>!state.completedEvents.includes(e.id)&&(e.prerequisites??[]).every(id=>state.completedEvents.includes(id)));}
export function completeEvent(state,events,id){if(!availableEvents(state,events).some(e=>e.id===id))throw new Error('Event unavailable');state.completedEvents.push(id);}
export function adjustTrust(state,id,delta){if(!id||!Number.isFinite(delta))throw new Error('Invalid trust');return state.characterTrust[id]=clamp((state.characterTrust[id]??0)+delta,-100,100);}
export function serializeWorld(state){return JSON.stringify(state);}
export function restoreWorld(raw){const state=JSON.parse(raw);if(state.version!==1||!Number.isSafeInteger(state.day)||state.day<0||!NATIONS.every(id=>state.nations?.[id])||!Array.isArray(state.completedEvents)||!state.relations||!state.territories||!state.characterTrust)throw new Error('Invalid world save');return state;}
