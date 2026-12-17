import test from 'node:test';
import assert from 'node:assert/strict';
import {openAudioAssetStorage} from '../src/audio-asset-storage.mjs';
import {createAudioAssetEditorApi} from '../src/audio-asset-editor-api.mjs';
import {createAudioPlaybackEngine} from '../src/audio-playback-engine.mjs';
import {createCharacterDialogueAudio} from '../src/character-dialogue-audio.mjs';
const asset={url:'step.ogg',category:'effect',license:'CC0-1.0',sourceUrl:'https://example.invalid',commercialUse:true};
const registry={masters:{hero:{events:{walk:'step'},voice:{pitch:1.2}}}};
test('register, persist, restore, replace and protect referenced asset',async()=>{
 const map=new Map(),storage={getItem:k=>map.get(k)??null,setItem:(k,v)=>map.set(k,v)};
 let api=await openAudioAssetStorage({storage,registry});
 await api.register('step',asset);
 api=await openAudioAssetStorage({storage,registry});
 assert.deepEqual(api.list().step,asset);
 await api.replace('step',{...asset,url:'new.ogg'});
 await assert.rejects(api.remove('step'),/referenced/);
 assert.equal(api.list().step.url,'new.ogg');
 assert.deepEqual(api.audit().unverified,['step']);
});
test('failed batch and failed persistence leave previous state unchanged',async()=>{
 const api=createAudioAssetEditorApi({persist:async()=>{throw new Error('disk failure');}});
 await assert.rejects(api.apply([{type:'register',id:'a',asset},{type:'remove',id:'a'},{type:'invalid'}]),/Unknown operation/);
 await assert.rejects(api.register('a',asset),/disk failure/);
 assert.deepEqual(api.list(),{});
});
test('character dialogue and event resolve through shared master',async()=>{
 const played=[],spoken=[];
 const engine=createAudioPlaybackEngine({registry,assets:{step:asset},createAudio:url=>({addEventListener(){},async play(){played.push(url);},pause(){}}),speak:line=>spoken.push(line)});
 await engine.playEvent({masterId:'hero'},'walk');
 const bridge=createCharacterDialogueAudio({characters:{hero:{}},dialogues:{greeting:{characterId:'hero',text:'王城',reading:'おうじょう'}},audioEngine:engine});
 await bridge.play('hero','greeting');
 assert.deepEqual(played,['step.ogg']);
 assert.equal(spoken[0].reading,'おうじょう');
 assert.equal(spoken[0].voice.pitch,1.2);
});
