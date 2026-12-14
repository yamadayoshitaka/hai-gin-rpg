// Logical world navigation. Coordinates are provisional, not extracted from atlas art.
export const REGIONS=Object.freeze([
['celestia','eryndor',0,0],['norvein','eryndor',0,16000],['valgras','eryndor',15000,12000],['leandor','eryndor',-15000,4000],['iris','eryndor',-12000,-12000],['almarest','eryndor',5000,-15000],['estria','eryndor',18000,-3000],['kazal','zepharis',-65000,45000],['veltra','lagnas',-60000,-45000],['frostville','nordia',60000,50000],['elvasia','orvana',70000,0],['soleil','aster',10000,-65000]
].map(([nationId,continentId,x,z])=>Object.freeze({nationId,continentId,x,z})));
export const CHUNK_SIZE=128;
export const LOCATIONS=Object.freeze(REGIONS.flatMap(r=>[
{id:r.nationId+'-capital',type:'capital',x:r.x,z:r.z,nationId:r.nationId,continentId:r.continentId},
{id:r.nationId+'-castle',type:'castle',x:r.x+512,z:r.z+384,nationId:r.nationId,continentId:r.continentId},
{id:r.nationId+'-village',type:'village',x:r.x-640,z:r.z+256,nationId:r.nationId,continentId:r.continentId}
]));
export function chunkAt(x,z){if(!Number.isFinite(x)||!Number.isFinite(z))throw Error('Invalid coordinates');return [Math.floor(x/CHUNK_SIZE),Math.floor(z/CHUNK_SIZE)];}
export function desiredChunks(x,z,radius=2){if(!Number.isInteger(radius)||radius<0||radius>8)throw Error('Invalid radius');const [a,b]=chunkAt(x,z),out=[];for(let i=-radius;i<=radius;i++)for(let j=-radius;j<=radius;j++)out.push({id:(a+i)+':'+(b+j),x:a+i,z:b+j,lod:Math.max(Math.abs(i),Math.abs(j))});return out.sort((p,q)=>p.lod-q.lod);}
export function createTravelState(){return {x:0,z:0,continentId:'eryndor',visited:['celestia-capital'],destination:null};}
export function selectDestination(state,id){const target=LOCATIONS.find(p=>p.id===id);if(!target)throw Error('Unknown destination');if(target.continentId!==state.continentId)throw Error('Intercontinental travel requires a ship route');state.destination=id;return target;}
export function cancelTravel(state){state.destination=null;}
export function fastTravel(state,id){if(!state.visited.includes(id))throw Error('Destination not visited');const p=LOCATIONS.find(p=>p.id===id);if(!p)throw Error('Unknown destination');Object.assign(state,{x:p.x,z:p.z,continentId:p.continentId,destination:null});}
export function markVisited(state,id){const p=LOCATIONS.find(p=>p.id===id);if(!p||p.continentId!==state.continentId||Math.hypot(p.x-state.x,p.z-state.z)>20)throw Error('Location not reached');if(!state.visited.includes(id))state.visited.push(id);}
export function combatRequest({eventId,mode,allies,enemies}){if(!eventId||!['duel','infiltration','army'].includes(mode)||![allies,enemies].every(n=>Number.isInteger(n)&&n>=1)||allies+enemies>100||(mode==='duel'&&(allies!==1||enemies!==1)))throw Error('Invalid combat request');return {eventId,mode,allies,enemies,activeCombatants:allies+enemies};}
