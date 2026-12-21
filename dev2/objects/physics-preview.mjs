import {createPhysicsEventBus} from './physics-event-bus.mjs';
import {connectPhysicsEffects} from './physics-effects-bridge.mjs';
import {createPhysicsAudioPlayer} from '../audio/physics-audio-player.mjs';
const log=document.querySelector('#eventLog');
async function load(url){const r=await fetch(url);if(!r.ok)throw Error(url+' '+r.status);return r.json();}
async function init(){
 const [contract,registry]=await Promise.all([load('./physics-events.json'),load('../audio/physics-bindings.json')]);
 const bus=createPhysicsEventBus(contract);
 const player=createPhysicsAudioPlayer(registry,{baseUrl:new URL('../audio/',import.meta.url),voiceBudget:contract.audio.voiceBudget});
 connectPhysicsEffects(bus,registry,player);
 bus.subscribe(e=>{log.textContent=JSON.stringify(e,null,2);});
 let dragging=false;
 const emit=eventId=>bus.emit({eventId,objectId:'CHAIR_001',instanceId:'preview-chair',materialId:'WOOD_DARK_OAK',contactMaterialId:document.querySelector('#floorMaterial').value,positionM:[0,0,0],speedMps:0.4,energyJ:5});
 document.querySelectorAll('[data-physics-action]').forEach(b=>b.onclick=()=>{
 const id=b.dataset.physicsAction;
 if(id==='reset'){dragging=false;player.dispose();log.textContent='リセット';return;}
 if(id==='drag_start'){dragging=true;emit(id);emit('drag_loop');return;}
 if(id==='drag_end')dragging=false;
 emit(id);
 });
 document.querySelector('#floorMaterial').onchange=()=>{if(dragging)emit('drag_loop');};
 log.textContent='イベント試験準備完了（音源登録状況に依存）';
 window.addEventListener('pagehide',()=>player.dispose());
}
init().catch(e=>{log.textContent='接続失敗: '+e.message;});
