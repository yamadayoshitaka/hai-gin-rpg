import fs from 'node:fs';
import assert from 'node:assert/strict';
const s=fs.readFileSync('map-studio.html','utf8');
const combat=fs.readFileSync('src/product-game/world-field-combat.mjs','utf8');
for(const marker of ['manualCrouch','sr-field-action','wallAttached','function updateCombatUI(','stealthTarget'])assert.ok(s.includes(marker),'Missing field feature: '+marker);
for(const marker of ['stealth-kill','function pushTarget(','hitStunUntil','player.canStand'])assert.ok(combat.includes(marker),'Missing combat feature: '+marker);
console.log('Existing field combat preserved; crouch mode and behavioral acceptance require separate verification.');
