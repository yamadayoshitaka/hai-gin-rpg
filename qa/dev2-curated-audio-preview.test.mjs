import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('audio studio previews curated candidates without applying assignments',()=>{
 const html=readFileSync(new URL('../dev2/objects/audio-management.html',import.meta.url),'utf8');
 assert.match(html,/id="curatedBgm"/);
 assert.match(html,/id="curatedEffects"/);
 assert.match(html,/async function renderCurated\(\)/);
 assert.match(html,/selection\.status!=='proposed_not_activated'/);
 assert.match(html,/selection\.policy\?\.noAutomaticOverrides!==true/);
 assert.match(html,/\[renderCurated,'curatedStatus'\]/);
 assert.match(html,/すべて未適用/);
});
