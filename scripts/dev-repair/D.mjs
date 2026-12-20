import fs from 'node:fs';
import assert from 'node:assert/strict';
const s=fs.readFileSync('map-studio.html','utf8');
for(const marker of ['function updateCombatUI(','combat.player.hp','combat.player.mp','fieldSp','combat.combo','combat.lockedTarget','nearEnemy:'])assert.ok(s.includes(marker),'Missing HUD or camera feature: '+marker);
console.log('Current HP/MP/SP, combo HUD and camera wiring preserved; visual acceptance requires runtime regression.');
