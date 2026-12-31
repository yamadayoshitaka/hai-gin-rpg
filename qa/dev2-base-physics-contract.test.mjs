import test from 'node:test';
import assert from 'node:assert/strict';
import {PHYSICS,stepVertical,buoyancyForce,underwaterVitality} from '../dev2/ui/base-physics-contract.mjs';

test('gravity moves down, clamps at layer-1 support and reports landing once',()=>{
 let s={height:3,velocity:0,groundHeight:0};
 let impacts=0;
 for(let i=0;i<100;i++){
  const n=stepVertical({...s,dt:0.05});
  if(n.landed){impacts++;assert.ok(n.fallSpeedAtImpact>0)}
  assert.ok(n.height>=0);
  s={...s,height:n.height,velocity:n.velocity};
 }
 assert.equal(s.height,0);
 assert.equal(s.velocity,0);
 assert.equal(impacts,1);
 assert.equal(stepVertical({...s,dt:0.05}).landed,false);
});
test('gravity is bounded by terminal speed and rejects unbounded frame deltas',()=>{
 assert.equal(stepVertical({height:1000,velocity:-100,groundHeight:0,dt:0.05}).velocity,-PHYSICS.terminalVelocity);
 assert.throws(()=>stepVertical({height:3,velocity:0,groundHeight:0,dt:0.2}),/invalid physics step/);
 assert.throws(()=>stepVertical({height:3,velocity:NaN,groundHeight:0,dt:0.05}),/finite/);
});
test('buoyancy follows displaced water volume and actual mass',()=>{
 const b=buoyancyForce({massKg:70,displacedVolumeM3:0.08});
 assert.ok(b.upwardN>b.weightN);
 assert.equal(buoyancyForce({massKg:70,displacedVolumeM3:0.08,submergedFraction:0}).upwardN,0);
 assert.throws(()=>buoyancyForce({massKg:0,displacedVolumeM3:1}),/invalid/);
});
test('submersion vitality obeys 25-second grace and mandatory 30-second death',()=>{
 const at=t=>underwaterVitality({submergedSeconds:t,hp:100,maxHp:100,damagePerSecond:12});
 assert.equal(at(24.99).hp,100);
 assert.equal(at(25).drowning,true);
 assert.equal(at(26).hp,88);
 assert.equal(at(29.99).dead,false);
 assert.equal(at(30).hp,0);
 assert.equal(at(30).dead,true);
 assert.throws(()=>underwaterVitality({submergedSeconds:-1,hp:100,maxHp:100,damagePerSecond:12}),/invalid/);
});

test('buoyancy rejects finite inputs whose computed force overflows',()=>{
 assert.throws(()=>buoyancyForce({massKg:1e308,displacedVolumeM3:1}),/buoyancy force overflow/);
 assert.throws(()=>buoyancyForce({massKg:70,displacedVolumeM3:1e308}),/buoyancy force overflow/);
});

test('vertical physics rejects overflow instead of emitting an infinite avatar position',()=>{
 assert.throws(()=>stepVertical({height:1.7e308,velocity:1e308,groundHeight:0,dt:0.1,gravity:9.81,terminalVelocity:1e308}),/physics position overflow/);
});
