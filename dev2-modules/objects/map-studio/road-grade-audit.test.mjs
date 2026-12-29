import test from 'node:test';
import assert from 'node:assert/strict';
import {auditRoadGrades} from './road-grade-audit.mjs';
const make=(heightsM,roadCells=[0])=>({sectorId:'test',width:1,height:1,cellSizeM:4,heightsM,roadCells});
test('flat road has no warnings',()=>assert.equal(auditRoadGrades(make([[0,0],[0,0]])).steepCount,0));
test('steep road is identified without changing source',()=>{
 const source=make([[0,8],[0,8]]),snapshot=JSON.stringify(source);
 const r=auditRoadGrades(source);
 assert.equal(r.steepCount,1);assert.ok(r.steep[0].angleDeg>15);
 assert.equal(JSON.stringify(source),snapshot);
});
test('invalid duplicate and out-of-bounds road indices are rejected',()=>{
 assert.throws(()=>auditRoadGrades(make([[0,0],[0,0]],[0,0])),RangeError);
 assert.throws(()=>auditRoadGrades(make([[0,0],[0,0]],[1])),RangeError);
});
