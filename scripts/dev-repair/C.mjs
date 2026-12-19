import fs from 'node:fs';
import assert from 'node:assert/strict';
const file='map-studio.html';
let s=fs.readFileSync(file,'utf8');
function replace(old,next){if(s.includes(next))return;assert.equal(s.split(old).length,2,'Unexpected source: '+old);s=s.replace(old,next);}
replace('crouching=!combat?.active&&enemyPlacements.some(e=>e.alive!==false&&e.alertState===\'unaware\'&&Math.hypot(e.position[0]-px,e.position[2]-pz)<6);','crouching=!combat?.active&&manualCrouch;');
replace('id="sr-stealth" disabled>一撃必殺</button>','id="sr-stealth" disabled>一撃必殺</button><button id="sr-field-action" aria-pressed="false">アクション</button>');
replace('function updateCombatUI(state){const active=!!state.active,','let manualCrouch=false;\nconst fieldAction=document.querySelector("#sr-field-action");\nfieldAction.onclick=()=>{if(!playing||busy||combat?.active||!combat?.player.alive||document.querySelector("#fieldItemPanel").open)return;manualCrouch=!manualCrouch;crouching=manualCrouch;if(!manualCrouch)wallAttached=false;fieldAction.setAttribute("aria-pressed",String(manualCrouch));};\nfunction updateCombatUI(state){const active=!!state.active,');
replace('if(!active)specialMenu.hidden=true;updateFieldHud(active);','if(active){manualCrouch=false;crouching=false;wallAttached=false;}fieldAction.hidden=active;fieldAction.disabled=active||!alive;fieldAction.setAttribute("aria-pressed",String(manualCrouch));if(!active)specialMenu.hidden=true;updateFieldHud(active);');
fs.writeFileSync(file,s);
console.log('Manual field action connected to existing crouch and wall attachment; remaining C acceptance pending.');

const combatFile='src/product-game/world-field-combat.mjs';s=fs.readFileSync(combatFile,'utf8');
replace("id:'stealth-kill',animation:skill?.animation,effect:skill?.effect","id:'stealth-kill',animation:'stealth-kill',effect:'slash'");
replace('function attack({canHit=()=>true,strength=', 'function pushTarget(victim,amount,canHit){if(!victim.alive||!victim.placement)return;const dx=victim.x-player.x,dz=victim.z-player.z,d=Math.hypot(dx,dz);if(d<.001)return;const nx=victim.x+dx/d*amount,nz=victim.z+dz/d*amount;if(nx<0||nz<0||nx>=width||nz>=height||!canHit(victim,{...victim,x:nx,z:nz}))return;victim.x=nx;victim.z=nz;victim.placement.position[0]=nx;victim.placement.position[2]=nz;}\n function attack({canHit=()=>true,strength=');
replace('if(hit){chain=technique?[]:commands;','if(hit){if(player.jobId==="sword")pushTarget(target,strength==="strong"?.65:strength==="medium"?.3:.12,canHit);chain=technique?[]:commands;');
fs.writeFileSync(combatFile,s);
