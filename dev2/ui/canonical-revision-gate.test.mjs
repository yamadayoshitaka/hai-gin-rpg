import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyCanonicalRevision} from './canonical-revision-gate.mjs';
const a='a'.repeat(64),b='b'.repeat(64);
test('canonical 2D and 3D revision handshake accepts identical hashes',()=>{
 assert.equal(verifyCanonicalRevision(a,a),true);
 assert.equal(verifyCanonicalRevision(null,a),true);
});
test('canonical handshake rejects stale, malformed and empty explicit revisions',()=>{
 for(const expected of [b,'',a.toUpperCase(),'0'.repeat(63)])assert.throws(()=>verifyCanonicalRevision(expected,a));
 for(const actual of ['',b.toUpperCase(),null])assert.throws(()=>verifyCanonicalRevision(a,actual));
});
