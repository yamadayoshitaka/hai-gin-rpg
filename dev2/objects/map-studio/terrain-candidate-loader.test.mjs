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
 assert.deepEqual([...result.keys()],['rock']);
 assert.equal(loads.length,1);
 assert(loads[0].endsWith('/map-tiles/generated/rock.webp'));
 globalThis.fetch=async()=>new Promise(()=>{});
 const started=Date.now();
 const timed=await loadCandidateTerrainTextures(THREE,'../map-tiles/generated/',15);
 assert.equal(timed.size,0,'timed-out manifest must fall back to procedural materials');
 assert(Date.now()-started<1000,'optional asset timeout must not hang the viewer');
 console.log('candidate terrain approval, timeout and fallback tests passed');
}finally{globalThis.fetch=original;}
