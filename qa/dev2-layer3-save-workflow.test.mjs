import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const workflow=readFileSync(new URL('../.github/workflows/dev2-layer3-save.yml',import.meta.url),'utf8');
test('manual-only canonical layer3 save is restricted to DEV2 branch and a serialized queue',()=>{
 assert.match(workflow,/workflow_dispatch:/);
 assert.doesNotMatch(workflow,/^  push:/m);
 assert.match(workflow,/github\.ref == 'refs\/heads\/dev2-objects'/);
 assert.match(workflow,/cancel-in-progress: false/);
 assert.match(workflow,/node --test qa\/dev2-layer3-save-transaction\.test\.mjs/);
 assert.match(workflow,/--apply --commit/);
 assert.match(workflow,/git fetch origin dev2-objects/);
 assert.match(workflow,/git rev-parse HEAD\^/);
 assert.match(workflow,/git rev-parse FETCH_HEAD/);
 assert.match(workflow,/git push origin HEAD:dev2-objects/);
 assert.match(workflow,/git show --pretty=format: --name-only HEAD/);
});
