import test from 'node:test';
import assert from 'node:assert/strict';
import {compileSectorLayer3} from '../dev2/objects/base-sector-runtime.mjs';
const base={basePlacementId:'base',geometry:{gridIndex:[0,0]},surfaceObjectPlacements:[]};
const world={sectorSize:64,columns:1,rows:1};
const terrain={seaLevel:0,height:()=>1};
const network={coordinateSystem:'WORLD_XZ_METERS',roads:[]};
const run=items=>compileSectorLayer3({base,items,assemblyDefinitions:new Map(),network,terrain,world});
test('layer3 registry rejects duplicate IDs before any geometry generation',()=>assert.throws(()=>run([{id:'tree'},{id:'tree'}]),/第3層登録ID重複/));
test('layer3 registry rejects null and empty IDs',()=>{
 for(const items of [[null],[{id:''}],[{}]])assert.throws(()=>run(items),/第3層登録マスタ不正/);
});
