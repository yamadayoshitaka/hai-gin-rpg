import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
const root=new URL('../dev2-modules/objects/map-tiles/',import.meta.url);
const load=name=>JSON.parse(readFileSync(new URL(name,root),'utf8'));
test('all terrain materials have unique stable preview IDs and viewer links',()=>{
 const tiles=load('tile-registry.json').tiles;
 const materials=Object.values(load('material-map.json').materials).flat();
 assert.equal(tiles.length,16);
 assert.equal(new Set(tiles.map(x=>x.id)).size,16);
 assert.deepEqual(tiles.map(x=>x.material),materials);
 for(const [i,t] of tiles.entries()){
  assert.equal(t.id,'TERRAIN_MATERIAL_'+String(i+1).padStart(3,'0'));
  assert.equal(t.viewer,'./map-tiles/preview.html?material='+t.material);
  assert.equal(t.approved,false);
 }
});
test('preview action-sound IDs are explicit and unique',()=>{
 const events=load('action-sound-master.json').events;
 assert.equal(events['water.flow'].actionId,'water.flow');
 assert.equal(events['rock.break'].actionId,'rock.break');
 assert.equal(new Set(Object.values(events).map(x=>x.soundId)).size,Object.keys(events).length);
});

import {readFileSync as readWaterFile} from 'node:fs';
const waterAssy=JSON.parse(readWaterFile(new URL('../dev2-modules/objects/map-tiles/ASSY_WATER_FLOW_001.json',import.meta.url)));
if(waterAssy.objectId!=='ASSY_WATER_FLOW_001'||waterAssy.approved!==false||waterAssy.parts.length!==5)throw Error('water ASSY invalid');
if(!waterAssy.interfaces.terrain.geometryIndependent||waterAssy.presets.wideRiver.widthM<=waterAssy.presets.stream.widthM)throw Error('water ASSY terrain independence / width presets invalid');
