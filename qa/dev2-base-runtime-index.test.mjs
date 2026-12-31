import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {buildRuntimeIndex} from '../dev2/objects/base-save-transaction.mjs';

const dir=new URL('../dev2/',import.meta.url);
const worldBytes=readFileSync(new URL('erindor-natural-base-placements.json',dir));
const world=JSON.parse(worldBytes.toString('utf8'));
const registry=JSON.parse(readFileSync(new URL('objects/registry.json',dir),'utf8'));
const stored=JSON.parse(readFileSync(new URL('objects/base-runtime-index.json',dir),'utf8'));
const worldSha=createHash('sha1').update('blob '+worldBytes.length+'\0').update(worldBytes).digest('hex');

test('static 800-sector 3D index is byte-pinned to saved 2D source and exactly derivable',()=>{
 assert.equal(stored.worldBlobSha,worldSha);
 assert.deepEqual(stored,buildRuntimeIndex(world,registry,worldSha));
 assert.equal(stored.sectors.length,800);
 assert.equal(new Set(stored.sectors.map(s=>s.sectorId)).size,800);
});

test('3D optimization index only groups 3019 existing registrations and 53130 candidates, adding none',()=>{
 const groups=stored.sectors.flatMap(s=>s.groups);
 const placements=groups.flatMap(g=>g.placementIds);
 const count=groups.reduce((n,g)=>n+g.candidateCount,0);
 assert.equal(placements.length,3019);
 assert.equal(new Set(placements).size,3019);
 assert.equal(count,53130);
 const raw=world.basePlacements.flatMap(b=>b.surfaceObjectPlacements||[]);
 assert.deepEqual(new Set(placements),new Set(raw.map(p=>p.placementId)));
 assert.ok(groups.every(g=>g.placementIds.length>0&&g.candidateCount>=g.placementIds.length));
});

test('updated 2D source or registered asset invalidates optimization index without re-generation',()=>{
 const next=structuredClone(world);
 next.basePlacements[0].surfaceObjectPlacements.push({placementId:'never-approved',assetId:'invalid',countCandidates:1});
 assert.throws(()=>buildRuntimeIndex(next,registry,worldSha),/最適化対象不正/);
 const mutated=structuredClone(stored);mutated.sectors[0].materialIds.push('tampered');
 assert.notDeepEqual(mutated,stored);
});

test('3D viewer refuses missing or stale runtime index for both live HEAD and immutable revision',()=>{
 const html=readFileSync(new URL('objects/base-3d.html',dir),'utf8');
 assert.match(html,/if\(JSON\.stringify\(runtimeIndex\)!==JSON\.stringify\(expected\)\)throw Error/);
 assert.match(html,/else throw Error\('保存済み最適化索引が未確認:/);
 assert.doesNotMatch(html,/runtimeIndexVerified='not-generated'/);
 assert.match(html,/root\.dataset\.runtimeIndexVerified='true'/);
});

test('runtime index rejects duplicate sector identity and missing sectors before producing a 3D snapshot',()=>{
 const duplicate=structuredClone(world);
 duplicate.basePlacements[1].sectorId=duplicate.basePlacements[0].sectorId;
 assert.throws(()=>buildRuntimeIndex(duplicate,registry,worldSha),/800区画正本不正/);
 const missing=structuredClone(world);
 missing.basePlacements.pop();
 assert.throws(()=>buildRuntimeIndex(missing,registry,worldSha),/800区画正本不正/);
});

test('runtime index rejects invalid instance candidate counts and unknown registered IDs',()=>{
 const base=world.basePlacements.find(s=>s.surfaceObjectPlacements.length);
 assert.ok(base,'existing 2D source must contain a registered placement');
 for(const count of [0,-1,1.5,10001,NaN]){
  const altered=structuredClone(world);
  const target=altered.basePlacements.find(s=>s.sectorId===base.sectorId).surfaceObjectPlacements[0];
  target.countCandidates=count;
  assert.throws(()=>buildRuntimeIndex(altered,registry,worldSha),/最適化対象不正/);
 }
 const altered=structuredClone(world);
 altered.basePlacements.find(s=>s.sectorId===base.sectorId).surfaceObjectPlacements[0].assetId='UNKNOWN_UNREGISTERED';
 assert.throws(()=>buildRuntimeIndex(altered,registry,worldSha),/最適化対象不正/);
});

test('duplicate or blank 2D placement IDs are rejected before runtime index emission',()=>{
 const duplicated=structuredClone(world);
 const placements=duplicated.basePlacements.flatMap(s=>s.surfaceObjectPlacements);
 assert.ok(placements.length>=2);
 placements[1].placementId=placements[0].placementId;
 assert.throws(()=>buildRuntimeIndex(duplicated,registry,worldSha),/配置ID重複・欠落/);
 const missing=structuredClone(world);
 missing.basePlacements.find(s=>s.surfaceObjectPlacements.length).surfaceObjectPlacements[0].placementId=' ';
 assert.throws(()=>buildRuntimeIndex(missing,registry,worldSha),/配置ID重複・欠落/);
});

test('index generation is deterministic and does not mutate 2D canonical world or registered assets',()=>{
 const w=structuredClone(world),r=structuredClone(registry);
 const first=buildRuntimeIndex(w,r,worldSha);
 const second=buildRuntimeIndex(w,r,worldSha);
 assert.deepEqual(first,second);
 assert.deepEqual(w,world);
 assert.deepEqual(r,registry);
 assert.deepEqual(first,stored);
});

test('index sector material groups cannot be silently sourced from a different canonical sector',()=>{
 const mutated=structuredClone(world);
 const a=mutated.basePlacements[0],b=mutated.basePlacements[6];
 const swap=a.faces;a.faces=b.faces;b.faces=swap;
 const derived=buildRuntimeIndex(mutated,registry,worldSha);
 assert.notDeepEqual(derived,stored,'modified 2D world must invalidate committed index');
 assert.notDeepEqual(derived.sectors[0].materialIds,stored.sectors[0].materialIds);
});

test('3D index rejects duplicated base placement IDs and missing base definitions',()=>{
 const duplicated=structuredClone(world);
 duplicated.basePlacements[1].basePlacementId=duplicated.basePlacements[0].basePlacementId;
 assert.throws(()=>buildRuntimeIndex(duplicated,registry,worldSha),/ベース登録ID重複・欠落/);
 const invalid=structuredClone(world);
 invalid.basePlacements[0].baseDefinitionId='NOT_REGISTERED';
 assert.throws(()=>buildRuntimeIndex(invalid,registry,worldSha),/ベース登録ID重複・欠落/);
});

test('3D index rejects unknown face materials and duplicated object master IDs',()=>{
 const invalid=structuredClone(world);
 const first=Object.values(invalid.basePlacements[0].faces).find(f=>f.materials.length);
 first.materials[0].assetId='UNREGISTERED_PBR';
 assert.throws(()=>buildRuntimeIndex(invalid,registry,worldSha),/面素材登録不正/);
 const duplicateRegistry=structuredClone(registry);
 duplicateRegistry.items.push(structuredClone(duplicateRegistry.items[0]));
 assert.throws(()=>buildRuntimeIndex(world,duplicateRegistry,worldSha),/登録マスタ不正/);
});
