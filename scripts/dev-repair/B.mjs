import fs from 'node:fs';
import assert from 'node:assert/strict';
const s=fs.readFileSync('map-studio.html','utf8');
const renderer=fs.readFileSync('src/product-game/map-studio-renderer.mjs','utf8');
for(const marker of ['id="sr-region-confirm"','function streamRegion(','boundaryBlocked=key;','boundaryRetry={key,x,z}','dialog.showModal()','function canMove(','function startTraversal('])assert.ok(s.includes(marker),'Missing region feature: '+marker);
assert.ok(renderer.includes('boundary.visible=!!map.region&&!map.interior&&!indoors'),'Missing boundary rendering');
console.log('Existing region implementation preserved; behavioral acceptance requires runtime regression.');
