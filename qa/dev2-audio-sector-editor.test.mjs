import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('audio manager edits sector stages from canonical 800 sectors with optimistic GitHub save',()=>{
 const html=readFileSync(new URL('../dev2/objects/audio-management.html',import.meta.url),'utf8');
 for(const id of ['audioSector','audioSectorStage','saveSectorStage','sectorStageStatus'])assert.match(html,new RegExp('id="'+id+'"'));
 assert.match(html,/load\('erindor-natural-base-placements\.json'\)/);
 assert.match(html,/ids\.length!==800/);
 assert.match(html,/assignSectorStage\(bindings,sectorSelect\.value,stageSelect\.value,ids\)/);
 assert.match(html,/saveInstanceAudioBindings\(\{token:\$\('audioToken'\)\.value,expectedSha:sha,bindings:next\}\)/);
});
