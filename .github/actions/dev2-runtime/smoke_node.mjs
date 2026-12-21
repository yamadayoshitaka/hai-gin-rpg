import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
assert.equal(Number(process.versions.node.split('.')[0]),22);
const value = {id:'smoke',items:[1,2,3]};
assert.deepEqual(JSON.parse(JSON.stringify(value)),value);
assert.equal(await Promise.resolve(42),42);
assert.equal(createHash('sha256').update('abc').digest('hex'),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');
console.log('DEV2_SMOKE_NODE_OK');
