import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('BGM manager reflects selected instance and requires GitHub SHA to save',()=>{
 const html=readFileSync(new URL('../dev2/objects/audio-management.html',import.meta.url),'utf8');
 assert.match(html,/instSelect\.onchange=.*bgmSelect\.value=target\.bgmId/);
 assert.match(html,/save\.disabled=!sha/);
 assert.match(html,/sectorSave\.disabled=!sha/);
});
