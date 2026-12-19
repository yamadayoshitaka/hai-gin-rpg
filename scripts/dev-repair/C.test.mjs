import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
test('manual action wiring and idempotence',()=>{const p='map-studio.html',s=fs.readFileSync(p,'utf8');assert(s.includes('crouching=!combat?.active&&manualCrouch;'));assert(s.includes('manualCrouch=!manualCrouch'));assert(s.includes('fieldAction.hidden=active'));assert(s.includes('wallAttached=!!wall'));execFileSync(process.execPath,['scripts/dev-repair/C.mjs']);assert.equal(fs.readFileSync(p,'utf8'),s);});
test('remaining C requirements are not silently accepted',()=>{assert.fail('Pending runtime acceptance: draw/sheath, stealth kill, knockback, weapon effects');});
