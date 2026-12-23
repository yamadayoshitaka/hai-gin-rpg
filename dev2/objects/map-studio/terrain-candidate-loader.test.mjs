import assert from 'node:assert/strict';
import {loadCandidateTerrainTextures} from './terrain-candidate-loader.mjs';
const original=globalThis.fetch;
const loads=[];
class TextureLoader{async loadAsync(url){loads.push(url);return {wrapS:0,wrapT:0,dispose(){}};}}
const THREE={TextureLoader,RepeatWrapping:1000,SRGBColorSpace:'srgb',LinearMipmapLinearFilter:1008};
try{
 globalThis.fetch=async()=>({ok:false});
 assert.equal((await loadCandidateTerrainTextures(THREE)).size,0);
 globalThis.fetch=async()=>({ok:true,json:async()=>({tiles:[{material:'grass',texture:'grass.webp',approved:false},{material:'rock',texture:'rock.webp',approved:true},{material:'snow',texture:'../unsafe.webp',approved:true}]})});
 const result=await loadCandidateTerrainTextures(THREE);
 assert.deepEqual([...result.keys()].sort(),['atlas:rock','rock']);
 assert.strictEqual(result.get('rock'),result.get('atlas:rock'),'base alias must share one GPU texture');
 assert.equal(loads.length,1,'approved atlas aliases must not duplicate GPU loads');
 assert(loads[0].endsWith('/map-tiles/generated/rock.webp'));
 globalThis.fetch=async()=>new Promise(()=>{});
 const started=Date.now();
 const timed=await loadCandidateTerrainTextures(THREE,'../map-tiles/generated/',15);
 assert.equal(timed.size,0,'timed-out manifest must fall back to procedural materials');
 assert(Date.now()-started<1000,'optional asset timeout must not hang the viewer');
 let release,disposed=0;
 class LateTextureLoader{async loadAsync(){return new Promise(resolve=>{release=()=>resolve({dispose(){disposed++;}});});}}
 globalThis.fetch=async()=>({ok:true,json:async()=>({tiles:[{material:'rock',texture:'rock.webp',approved:true}]})});
 const late=await loadCandidateTerrainTextures({...THREE,TextureLoader:LateTextureLoader},'../map-tiles/generated/',15);
 assert.equal(late.size,0,'late texture must not be activated');
 release();
 await new Promise(resolve=>setTimeout(resolve,0));
 assert.equal(disposed,1,'late GPU texture must be disposed');
 class ThrowingTextureLoader{loadAsync(){throw Error('decode setup failed');}}
 const throwing=await loadCandidateTerrainTextures({...THREE,TextureLoader:ThrowingTextureLoader},'../map-tiles/generated/',15);
 assert.equal(throwing.size,0,'synchronous texture loader failure must preserve procedural fallback');
 globalThis.fetch=()=>{throw Error('fetch setup failed');};
 assert.equal((await loadCandidateTerrainTextures(THREE,'../map-tiles/generated/',15)).size,0,'synchronous fetch failure must preserve fallback');
 console.log('candidate terrain approval, timeout, late-disposal, sync-error and fallback tests passed');
}finally{globalThis.fetch=original;}
