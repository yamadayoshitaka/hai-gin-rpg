import test from 'node:test';
import assert from 'node:assert/strict';
import {migrateApprovedTiles} from './approved-tile-migration.mjs';
const layout={placements:[{assetId:'MAP_TILE_SEAMLESS_GRASS',x:1},{assetId:'MAP_TILE_SEAMLESS_COBBLESTONE',x:2},{assetId:'NATURE_TREE_BROADLEAF_001',x:3}]};
const approved=id=>({id,status:'approved',approved:true,active:true,surface:{repoPath:'dev2-modules/objects/generated/'+id+'/approved-near.glb'},lodModels:{near:{repoPath:'dev2-modules/objects/generated/'+id+'/approved-near.glb'}}});
test('migration blocks all changes when even one tile is unapproved',()=>{
 const r=migrateApprovedTiles(layout,{items:[approved('NATURE_REBUILD_GRASSLAND'),{...approved('NATURE_REBUILD_COBBLESTONE'),status:'candidate',approved:false,active:false}]});
 assert.equal(r.ok,false);assert.equal(r.layout,null);assert.equal(r.blocked[0].source,'MAP_TILE_SEAMLESS_COBBLESTONE');
});
test('migration only replaces approved tiles and preserves other assets and transforms',()=>{
 const r=migrateApprovedTiles(layout,{items:[approved('NATURE_REBUILD_GRASSLAND'),approved('NATURE_REBUILD_COBBLESTONE')]});
 assert.equal(r.ok,true);assert.deepEqual(r.layout.placements.map(x=>x.assetId),['NATURE_REBUILD_GRASSLAND','NATURE_REBUILD_COBBLESTONE','NATURE_TREE_BROADLEAF_001']);assert.equal(r.layout.placements[0].x,1);
 assert.equal(layout.placements[0].assetId,'MAP_TILE_SEAMLESS_GRASS');
});
