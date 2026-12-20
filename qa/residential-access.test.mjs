import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
test('residential building master: reproducible stair landings, operable room doors and window/lighting fittings',()=>{
 const rows=JSON.parse(execFileSync(process.execPath,['scripts/dev-repair/residential-access.mjs','--check'],{encoding:'utf8'}));
 assert.equal(rows.length,9);
 assert.equal(rows.reduce((s,r)=>s+r.stairs,0),8);
 assert.equal(rows.reduce((s,r)=>s+r.doors,0),27);
 assert.equal(rows.reduce((s,r)=>s+r.curtains,0),133);
 assert.equal(rows.reduce((s,r)=>s+r.fixtures,0),46);
 assert.ok(rows.every(r=>r.unresolved.length===0));
});
