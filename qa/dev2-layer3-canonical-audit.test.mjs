import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {auditCanonicalLayer3} from '../dev2/objects/map-tiles/layer3-canonical-audit.mjs';
const world=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));
test('800 sectors retain canonical third-layer references; report missing IDs rather than silently approving',()=>{
 const r=auditCanonicalLayer3(world,registry);
 assert.equal(r.counts.sectors,800);
 assert.equal(r.counts.registered+r.counts.missing,r.counts.placements);
 assert.ok(r.counts.placements>=0);
 assert.equal(r.objectKinds.reduce((n,x)=>n+x.count,0),r.counts.placements);
});
test('missing object and missing action binding are explicitly reported',()=>{
 const w={basePlacements:[{sectorId:'X',layerStack:[{layer:3,source:'surfaceObjectPlacements'}],surfaceObjectPlacements:[{assetId:'GRASS'},{assetId:'MISSING'}]}]};
 const r=auditCanonicalLayer3(w,{items:[{id:'GRASS',requiresMotion:true}]});
 assert.equal(r.counts.missing,1);assert.equal(r.counts.withoutActionBinding,1);
});
