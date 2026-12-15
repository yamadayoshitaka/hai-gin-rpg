import test from 'node:test';
import assert from 'node:assert/strict';
import {townRenderVisible,castleStructuralVisible,castleLodBand,castleLodDetail,regionalRenderVisible} from '../src/world-render-policy.mjs';
test('ground and river are never removed by distance tier',()=>{for(const quality of [0,1,2])for(const distance of [0,28,48,100,180,500]){assert.ok(townRenderVisible({ground:true,distance,quality}));assert.ok(townRenderVisible({water:true,decoration:true,distance,quality}));}});
test('city skyline and defenses remain beyond indoor cull distance',()=>{for(const distance of [35,60,74])assert.ok(townRenderVisible({shell:true,distance,quality:0}));assert.ok(townRenderVisible({defense:true,distance:179,quality:0}));assert.equal(townRenderVisible({defense:true,distance:181,quality:2}),false);});
test('small objects only render nearby and close structures remain',()=>{assert.ok(townRenderVisible({detail:2,distance:12}));assert.equal(townRenderVisible({detail:2,distance:35}),false);assert.ok(castleStructuralVisible({critical:true,distance:14,verticalDistance:5}));assert.ok(castleStructuralVisible({shell:true,distance:250,verticalDistance:30}));});

test('regional detail uses the existing castle distance bands and sheds fine decoration under pressure',()=>{
 assert.deepEqual([5,25,65].map(d=>castleLodBand(d)),[0,1,2]);
 assert.equal(castleLodDetail('chair'),1);
 assert.equal(castleLodDetail('chest_rivet'),2);
 assert.ok(regionalRenderVisible({name:'chest_rivet',distance:5}).visible);
 assert.equal(regionalRenderVisible({name:'chest_rivet',distance:25}).visible,false);
 assert.equal(regionalRenderVisible({name:'chair',distance:25,pressure:2}).visible,false);
 assert.ok(regionalRenderVisible({name:'stair_step',distance:10,inside:true,levelDelta:1,pressure:3}).visible);
 assert.equal(regionalRenderVisible({name:'floor',inside:true,levelDelta:3}).visible,false);
});
