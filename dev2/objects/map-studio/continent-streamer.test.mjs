import test from 'node:test';
import assert from 'node:assert/strict';
import {sectorAtCell,neighborSectors,createSectorStreamer,continentCellFromLocalMeters} from './continent-streamer.mjs';
test('100 sectors cover the 1200x900 continent without overlap',()=>{
 assert.deepEqual(sectorAtCell(0,0),{column:0,row:0});
 assert.deepEqual(sectorAtCell(119,89),{column:0,row:0});
 assert.deepEqual(sectorAtCell(120,90),{column:1,row:1});
 assert.deepEqual(sectorAtCell(1199,899),{column:9,row:9});
 assert.equal(sectorAtCell(1200,0),null);
 assert.equal(sectorAtCell(-1,0),null);
 assert.equal(neighborSectors(0,0).length,4);
 assert.equal(neighborSectors(5,5).length,9);
});
test('only authored 2D sectors load and distant sectors unload',async()=>{
 const fetched=[],removed=[];
 const streamer=createSectorStreamer({loadSector:async(x,z)=>{fetched.push([x,z]);return x===0&&z===0?{id:'authored-2d'}:null},unloadSector:(v,k)=>removed.push(k)});
 const first=await streamer.update(10,10);
 assert.deepEqual(first.loaded,['0,0']);
 assert.equal(fetched.length,4);
 const second=await streamer.update(300,300);
 assert.deepEqual(second.loaded,[]);
 assert.deepEqual(removed,['0,0']);
 streamer.dispose();
});

test('concurrent transitions never resurrect stale sector data',async()=>{
 let release;
 const gate=new Promise(resolve=>{release=resolve});
 const streamer=createSectorStreamer({loadSector:async(x,z)=>{if(x===0&&z===0)await gate;return {x,z}}});
 const old=streamer.update(0,0);
 const next=streamer.update(300,300);
 release();
 await Promise.all([old,next]);
 assert.deepEqual([...streamer.loaded.keys()].sort(),['1,2','2,2','3,2','1,3','2,3','3,3','1,4','2,4','3,4'].sort());
 streamer.dispose();
});

test('local preview coordinates map to the correct continent sector',()=>{
 assert.deepEqual(continentCellFromLocalMeters(0,0,3,4),{x:360,z:360});
 assert.deepEqual(continentCellFromLocalMeters(239.9,179.9,3,4),{x:479,z:449});
 assert.deepEqual(sectorAtCell(479,449),{column:3,row:4});
 assert.deepEqual(continentCellFromLocalMeters(240,0,3,4),{x:480,z:360});
 assert.equal(continentCellFromLocalMeters(-1,0,0,0),null);
 assert.equal(continentCellFromLocalMeters(0,0,10,0),null);
 assert.equal(continentCellFromLocalMeters(NaN,0,0,0),null);
});

test('missing 2D sectors are not fetched repeatedly during navigation',async()=>{
 let requests=0;
 const streamer=createSectorStreamer({loadSector:async()=>{requests++;return null}});
 await streamer.update(0,0);
 await streamer.update(1,1);
 await streamer.update(2,2);
 assert.equal(requests,4);
 streamer.dispose();
});
test('dispose prevents late async sector results from being restored',async()=>{
 let release;
 const gate=new Promise(resolve=>{release=resolve});
 const streamer=createSectorStreamer({loadSector:async()=>{await gate;return {id:'late'}}});
 const request=streamer.update(0,0);
 streamer.dispose();
 release();
 await request;
 assert.equal(streamer.loaded.size,0);
 assert.deepEqual(await streamer.update(0,0),{current:null,loaded:[]});
});
