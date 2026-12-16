import test from 'node:test';
import assert from 'node:assert/strict';
import {townRenderVisible,castleStructuralVisible,castleLodBand,castleLodDetail,regionalRenderVisible,stableRenderRange,regionalStreamPlan} from '../src/world-render-policy.mjs';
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

test('visibility has separate enter and exit radii and never flickers inside hysteresis',()=>{
 assert.ok(stableRenderRange(21,22,false,6));
 assert.ok(stableRenderRange(26,22,true,6));
 assert.equal(stableRenderRange(26,22,false,6),false);
 assert.equal(stableRenderRange(29,22,true,6),false);
 assert.ok(townRenderVisible({shell:true,distance:150,quality:2}));
 assert.ok(townRenderVisible({detail:2,distance:20,quality:1,previousVisible:true}));
 assert.equal(townRenderVisible({detail:2,distance:22,quality:1,previousVisible:true}),false);
 assert.ok(regionalRenderVisible({name:'outer_wall',distance:145,pressure:3,quality:2}).visible);
 assert.ok(regionalRenderVisible({name:'chair',distance:15,pressure:3,quality:2}).visible);
 assert.equal(castleLodDetail('wall_clock'),1);
 assert.equal(castleLodDetail('wall_rivet'),2);
});
test('regional buildings are requested before the old visible radius and retained through pressure spikes',()=>{
 const sites=[{id:'a',bounds:[210,230,-5,5]},{id:'b',bounds:[310,330,-5,5]}];
 const normal=regionalStreamPlan(sites,0,0,1,0),busy=regionalStreamPlan(sites,0,0,1,3);
 assert.deepEqual(normal.near.map(o=>o.s.id),['a']);
 assert.ok(normal.retained.has('b'));
 assert.deepEqual([...normal.retained],[...busy.retained]);
 assert.equal(busy.concurrency,1);
});

test('separate prefetch and draw budgets prevent warming from expanding GPU workload',()=>{const site={id:'remote',bounds:[210,240,-5,5]};assert.ok(regionalStreamPlan([site],0,0,2,0).near.length);assert.equal(regionalRenderVisible({name:'outer_wall',distance:210,quality:2}).visible,false);assert.equal(townRenderVisible({detail:0,distance:65,quality:2,previousVisible:true}),false);assert.equal(townRenderVisible({decoration:true,distance:23,quality:2,previousVisible:true}),false);});
