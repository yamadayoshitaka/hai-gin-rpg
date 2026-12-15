import test from 'node:test';
import assert from 'node:assert/strict';
import {townRenderVisible,castleStructuralVisible} from '../src/world-render-policy.mjs';
test('ground and river are never removed by distance tier',()=>{for(const quality of [0,1,2])for(const distance of [0,28,48,100,180,500]){assert.ok(townRenderVisible({ground:true,distance,quality}));assert.ok(townRenderVisible({water:true,decoration:true,distance,quality}));}});
test('city skyline and defenses remain beyond indoor cull distance',()=>{for(const distance of [35,60,74])assert.ok(townRenderVisible({shell:true,distance,quality:0}));assert.ok(townRenderVisible({defense:true,distance:179,quality:0}));assert.equal(townRenderVisible({defense:true,distance:181,quality:2}),false);});
test('small objects only render nearby and close structures remain',()=>{assert.ok(townRenderVisible({detail:2,distance:12}));assert.equal(townRenderVisible({detail:2,distance:35}),false);assert.ok(castleStructuralVisible({critical:true,distance:14,verticalDistance:5}));assert.ok(castleStructuralVisible({shell:true,distance:250,verticalDistance:30}));});
