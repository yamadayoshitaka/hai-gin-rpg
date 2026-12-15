import test from 'node:test';
import assert from 'node:assert/strict';
import {WORLD_TRACKS,worldMusicArea,worldMusicCue,createWorldMusic} from '../src/world-area-music.mjs';
const frame={origin:[0,0,0],castleBounds:[-20,20,-40,0]};
test('town castle field and return are position-based',()=>{
 for(const [x,z,prev,expected] of [[0,40,'town','town'],[0,-10,'town','castle'],[0,100,'castle','field'],[0,40,'field','town'],[0,-10,'field','castle']])assert.equal(worldMusicArea({x,z},frame,prev),expected);
});
test('boundary hysteresis prevents repeatedly switching tracks',()=>{
 for(const [x,z,prev,expected] of [[34,20,'town','town'],[36,20,'town','field'],[21,-10,'castle','castle'],[22,-10,'castle','field']])assert.equal(worldMusicArea({x,z},frame,prev),expected);
});
test('battle, boss, event and silent priority',()=>{
 assert.equal(worldMusicCue('town'),WORLD_TRACKS.town);
 assert.equal(worldMusicCue('castle'),WORLD_TRACKS.castle);
 assert.equal(worldMusicCue('field'),WORLD_TRACKS.field);
 assert.equal(worldMusicCue('field',{combat:true,event:'event.ogg'}),WORLD_TRACKS.battle);
 assert.equal(worldMusicCue('castle',{combat:true,boss:true}),WORLD_TRACKS.boss);
 assert.equal(worldMusicCue('castle',{event:'event.ogg'}),'event.ogg');
 assert.equal(worldMusicCue('town',{silent:true,combat:true}),null);
});
test('single audio channel switches only after fade and pauses on mute',async()=>{
 const a={paused:true,plays:0,play(){this.paused=false;this.plays++;return Promise.resolve();},pause(){this.paused=true;}};
 const m=createWorldMusic(a,()=>0);m.unlock(WORLD_TRACKS.town);await new Promise(r=>setImmediate(r));
 for(let i=0;i<10;i++)m.tick(WORLD_TRACKS.town,.32,.1);
 assert.equal(a.plays,1);assert.equal(a.volume,.32);
 m.tick(WORLD_TRACKS.castle,.32,.1);assert.equal(a.src,WORLD_TRACKS.town);
 for(let i=0;i<10;i++)m.tick(WORLD_TRACKS.castle,.32,.1);
 assert.equal(a.src,WORLD_TRACKS.castle);assert.equal(a.plays,2);
 m.pause();assert.ok(a.paused);assert.equal(a.volume,0);
});

test('expanded town overrides stale castle overlap and covers whole footprint',()=>{
 const expanded={origin:[10,0,20],castleBounds:[-20,40,-40,190],townBounds:[-47,67,20,176]};
 for(const [x,z] of [[10,160],[-44,120],[65,173],[10,20]])assert.equal(worldMusicArea({x,z},expanded,'castle'),'town');
 assert.equal(worldMusicArea({x:10,z:190},expanded,'field'),'field');
 assert.equal(worldMusicArea({x:10,z:0},expanded,'town'),'castle');
});
