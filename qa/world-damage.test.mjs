import test from 'node:test';
import assert from 'node:assert/strict';
import {restoreDamage,hitTree,advanceTreeDamage,addCrater} from '../src/world-damage.mjs';
test('fire drains HP and rain extinguishes it',()=>{const s=restoreDamage(null);hitTree(s,'1:2',10,'fire');assert.equal(s.trees['1:2'].burning,true);advanceTreeDamage(s,10,'clear');assert.equal(s.trees['1:2'].hp,60);advanceTreeDamage(s,1,'rain');assert.equal(s.trees['1:2'].burning,false);assert.equal(s.trees['1:2'].charred,true);});
test('frozen tree takes extra physical damage',()=>{const s=restoreDamage(null);hitTree(s,'2:3',10,'ice');hitTree(s,'2:3',20);assert.equal(s.trees['2:3'].hp,60);});
test('lethal fire retains charred fallen state',()=>{const s=restoreDamage(null);hitTree(s,'3:4',100,'fire');assert.equal(s.trees['3:4'].fallen,true);assert.equal(s.trees['3:4'].charred,true);assert.equal(s.trees['3:4'].burning,false);});
test('crater bounds and restore',()=>{const s=restoreDamage(null);assert.deepEqual(addCrater(s,1,2,99,99),{x:1,z:2,radius:20,depth:8});assert.equal(addCrater(s,0,0,NaN,1),null);assert.deepEqual(restoreDamage(JSON.parse(JSON.stringify(s))).craters,s.craters);});
