import test from 'node:test';
import assert from 'node:assert/strict';
import {attachRegisteredActionAudio} from '../dev2/ui/registered-action-audio-bridge.mjs';
const registry={items:[{id:'ROAD_GUARDRAIL',active:true}]};
const bindings={actionBindings:[{objectId:'ROAD_GUARDRAIL',actionId:'BREAK',soundEvents:{impact:'SFX_HIT'}}]};
const assets={SFX_HIT:{url:'assets/hit.ogg',category:'effect',licenseVerified:true,commercialUse:true,redistributionAllowed:true}};
test('3D action bridge plays only explicitly mapped events and disposes',async()=>{
 const target=new EventTarget(),created=[];
 const bridge=attachRegisteredActionAudio({target,registry,bindings,assets,baseUrl:'https://game.example/dev2/objects/base-3d.html',createAudio:src=>{const p={src,volume:0,play:async()=>{},pause(){this.paused=true},addEventListener(){}};created.push(p);return p}});
 const dispatch=detail=>target.dispatchEvent(new Event('dev2:action-event',{bubbles:false}));
 const emit=detail=>{const event=new Event('dev2:action-event');Object.defineProperty(event,'detail',{value:detail});target.dispatchEvent(event)};
 emit({objectId:'ROAD_GUARDRAIL',actionId:'BREAK',event:'missing'});
 emit({objectId:'ROAD_GUARDRAIL',actionId:'BREAK',event:'impact'});
 await Promise.resolve();assert.equal(created.length,1);
 assert.equal(created[0].volume,0.65);
 bridge.dispose();assert.equal(created[0].paused,true);
 emit({objectId:'ROAD_GUARDRAIL',actionId:'BREAK',event:'impact'});
 assert.equal(created.length,1);
});

test('3D bridge stops effects in background and resumes with existing listeners',async()=>{
 const target=new EventTarget(),created=[];let visible=true;
 const bridge=attachRegisteredActionAudio({target,registry,bindings,assets,baseUrl:'https://game.example/dev2/objects/base-3d.html',shouldPlay:()=>visible,createAudio:src=>{const p={src,play:async()=>{},pause(){this.paused=true},addEventListener(){}};created.push(p);return p}});
 const emit=()=>{const e=new Event('dev2:action-event');Object.defineProperty(e,'detail',{value:{objectId:'ROAD_GUARDRAIL',actionId:'BREAK',event:'impact'}});target.dispatchEvent(e)};
 emit();await Promise.resolve();assert.equal(created.length,1);
 visible=false;bridge.stopAll();assert.equal(created[0].src,'');assert.equal(created[0].paused,true);
 emit();assert.equal(created.length,1);
 visible=true;emit();await Promise.resolve();assert.equal(created.length,2);
 bridge.dispose();emit();assert.equal(created.length,2);
});
