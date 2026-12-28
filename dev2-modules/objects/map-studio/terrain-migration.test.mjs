import test from 'node:test';
import assert from 'node:assert/strict';
import {createTerrainMigration} from './terrain-migration.mjs';
const requirements={requirements:{P1_GRASS_SOIL_V1:{plannedAssetId:'NEW',kind:'pbr_surface'},P1_STREAM_V1:{plannedAssetId:'WATER',kind:'water'}}};
const base={id:'COMMON_TERRAIN_LAYERED_V1',placementReady:true,temporaryApproval:true};
test('missing asset stays missing and geometry is preserved',()=>{const c={tileId:'P1_GRASS_SOIL_V1',cornerHeightsM:[1,2,3,4]};const r=createTerrainMigration(requirements,{items:[base]})(c);assert.equal(r.tileId,base.id);assert.equal(r.faces.top,null);assert.deepEqual(r.missing,['NEW']);assert.deepEqual(r.cornerHeightsM,c.cornerHeightsM)});
test('approved surface is resolved, not legacy ID',()=>{const r=createTerrainMigration(requirements,{items:[base,{id:'NEW',placementReady:true,temporaryApproval:true} ]})({tileId:'P1_GRASS_SOIL_V1'});assert.equal(r.faces.top,'NEW');assert.deepEqual(r.missing,[])});
test('water is independent assembly',()=>{const r=createTerrainMigration(requirements,{items:[base,{id:'WATER',placementReady:true,approved:true}]})({tileId:'P1_STREAM_V1'});assert.equal(r.faces.top,null);assert.deepEqual(r.assemblies,[{kind:'water',assetId:'WATER'}])});
test('unknown semantic fails',()=>assert.throws(()=>createTerrainMigration(requirements,{items:[]})({tileId:'unknown'})));
