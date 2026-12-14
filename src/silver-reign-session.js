import * as W from './silver-reign-world.js';
import * as N from './silver-reign-navigation.js';
import {sail,stepRoute} from './silver-reign-streaming.js';
export class SilverReignSession{
 constructor({events=[],battleAdapter=null,storage=null}={}){this.events=events;this.battleAdapter=battleAdapter;this.storage=storage;this.world=W.createWorldState();this.travel=N.createTravelState();this.route=[];this.pendingBattle=false;for(const p of N.LOCATIONS)W.registerTerritory(this.world,p.id,p.nationId);}
 availableEvents(){return W.availableEvents(this.world,this.events);}
 finishEvent(id){W.completeEvent(this.world,this.events,id);}
 diplomacy(a,b,delta){return W.setDiplomacy(this.world,a,b,delta);}
 selectRoute(id,waypoints){const p=N.selectDestination(this.travel,id);if(!Array.isArray(waypoints)||waypoints.some(v=>!Number.isFinite(v.x)||!Number.isFinite(v.z)))throw Error('Invalid waypoints');this.route=[...waypoints.map(v=>({...v})),{x:p.x,z:p.z}];}
 tick(seconds,speed=4){if(!this.route.length)return false;const done=stepRoute(this.travel,this.route,seconds,speed);if(done){N.markVisited(this.travel,this.travel.destination);N.cancelTravel(this.travel);}return done;}
 cancelRoute(){this.route=[];N.cancelTravel(this.travel);}
 voyage(from,to){const days=sail(this.travel,from,to);this.cancelRoute();W.advanceDays(this.world,days);return days;}
 fastTravel(id){N.fastTravel(this.travel,id);this.cancelRoute();}
 async battle(request,context){if(this.pendingBattle||!this.battleAdapter)throw Error('Battle adapter unavailable or busy');const spec=N.combatRequest(request);this.pendingBattle=true;try{const result=await this.battleAdapter(spec);if(result?.cancelled)return result;W.applyBattle(this.world,{...context,activeCombatants:spec.activeCombatants,winner:result.winner,damage:result.damage});return result;}finally{this.pendingBattle=false;}}
 save(key='silver-reign-v1'){if(!this.storage||this.pendingBattle)throw Error('Cannot save');this.storage.setItem(key,JSON.stringify({version:1,world:this.world,travel:this.travel,route:this.route}));}
 load(key='silver-reign-v1'){if(!this.storage||this.pendingBattle)throw Error('Cannot load');const raw=this.storage.getItem(key);if(!raw)return false;const s=JSON.parse(raw);if(s.version!==1||!Number.isFinite(s.travel?.x)||!Number.isFinite(s.travel?.z)||!Array.isArray(s.travel.visited)||!Array.isArray(s.route)||s.route.some(p=>!Number.isFinite(p.x)||!Number.isFinite(p.z)))throw Error('Invalid session');const world=W.restoreWorld(JSON.stringify(s.world));this.world=world;this.travel=s.travel;this.route=s.route;return true;}
}