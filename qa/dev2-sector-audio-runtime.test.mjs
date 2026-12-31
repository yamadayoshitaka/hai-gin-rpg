import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveSectorBgm} from '../dev2/ui/sector-audio-runtime.mjs';
const master={tracks:[{id:'field',src:'field.ogg',licenseVerified:true,commercialUse:true,redistributionAllowed:true},{id:'coast',src:'coast.ogg',licenseVerified:true,commercialUse:true,redistributionAllowed:true}]};
const bindings={continent:{instanceId:'continent',kind:'continent',bgmId:'field'},stages:[{instanceId:'coast-stage',kind:'stage',parentInstanceId:'continent',bgmId:'coast'}],objectInstances:[],actionBindings:[],sectorStages:{s2:'coast-stage'}};
test('sector-specific stage overrides continent; unassigned sector inherits continent',()=>{
 assert.equal(resolveSectorBgm({bindings,master,sectorId:'s2',knownSectorIds:['s1','s2']}).audio.id,'coast');
 assert.equal(resolveSectorBgm({bindings,master,sectorId:'s1',knownSectorIds:['s1','s2']}).audio.id,'field');
});
test('rejects stale stage and sector bindings instead of silently falling back',()=>{
 const args={master,sectorId:'s2',knownSectorIds:['s1','s2']};
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,sectorStages:{s2:'unknown'}}}),/unregistered stage/);
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,sectorStages:{s3:'coast-stage'}}}),/unregistered sector binding/);
 assert.throws(()=>resolveSectorBgm({...args,sectorId:'s3',bindings}),/unregistered sector/);
});

test('rejects a nested continent or stage disguised as an object instance',()=>{
 const args={bindings,master,sectorId:'s2',knownSectorIds:['s1','s2']};
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,continent:{...bindings.continent,parentInstanceId:'unknown'}}}),/invalid continent instance/);
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,objectInstances:[{instanceId:'bad',kind:'stage',parentInstanceId:'continent'}]}}),/invalid object instance kind/);
});

test('does not inherit a stage binding from the object prototype',()=>{
 const inherited=Object.create({s2:'coast-stage'});
 assert.equal(resolveSectorBgm({bindings:{...bindings,sectorStages:inherited},master,sectorId:'s2',knownSectorIds:['s1','s2']}).audio.id,'field');
});

test('rejects dormant object-instance cycles before attempting playback',()=>{
 const objects=[
  {instanceId:'a',kind:'object',parentInstanceId:'b'},
  {instanceId:'b',kind:'object',parentInstanceId:'a'}
 ];
 assert.throws(()=>resolveSectorBgm({bindings:{...bindings,objectInstances:objects},master,sectorId:'s1',knownSectorIds:['s1','s2']}),/instance parent cycle/);
});

test('action sound effects do not invalidate the BGM-only music catalog',()=>{
 const withEffects={...bindings,actionBindings:[{objectId:'rock',actionId:'break',soundEvents:{impact:'kenney_rpg_impact'}}]};
 assert.equal(resolveSectorBgm({bindings:withEffects,master,sectorId:'s2',knownSectorIds:['s1','s2']}).audio.id,'coast');
});

test('rejects malformed audio hierarchy and track arrays explicitly',()=>{
 const args={bindings,master,sectorId:'s2',knownSectorIds:['s1','s2']};
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,stages:{}}}),/invalid audio master arrays/);
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,objectInstances:{}}}),/invalid audio master arrays/);
 assert.throws(()=>resolveSectorBgm({...args,master:{tracks:{}}}),/invalid audio master arrays/);
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,sectorStages:[]}}),/invalid sector stage bindings/);
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,sectorStages:'coast-stage'}}),/invalid sector stage bindings/);
});

test('rejects unlicensed music at the selected sector while preserving approved fallback',()=>{
 const unsafe={tracks:[...master.tracks,{id:'unsafe',src:'unsafe.ogg',licenseVerified:false,commercialUse:true,redistributionAllowed:true}]};
 const selected={...bindings,stages:[{...bindings.stages[0],bgmId:'unsafe'}]};
 assert.throws(()=>resolveSectorBgm({bindings:selected,master:unsafe,sectorId:'s2',knownSectorIds:['s1','s2']}),/unapproved BGM/);
 assert.equal(resolveSectorBgm({bindings:selected,master:unsafe,sectorId:'s1',knownSectorIds:['s1','s2']}).audio.id,'field');
});
test('duplicate instance identifiers and invalid stage parent are rejected',()=>{
 const args={master,sectorId:'s2',knownSectorIds:['s1','s2']};
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,objectInstances:[{instanceId:'coast-stage',kind:'object',parentInstanceId:'continent'}]}}),/duplicate or invalid instance/);
 assert.throws(()=>resolveSectorBgm({...args,bindings:{...bindings,stages:[{...bindings.stages[0],parentInstanceId:'missing'}]}}),/invalid stage hierarchy/);
});
