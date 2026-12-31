import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {BRANCH, REPO, saveBaseTransaction} from '../dev2/objects/base-save-transaction.mjs';

test('2D canonical save is confined to the dedicated unmerged development branch', async () => {
  assert.equal(REPO, 'yamadayoshitaka/hai-gin-rpg');
  assert.equal(BRANCH, 'dev2-save-guard-20261231');
  assert.notEqual(BRANCH, 'dev2');
  assert.notEqual(BRANCH, 'dev2-objects');
  const source = readFileSync(new URL('../dev2/objects/base-save-transaction.mjs', import.meta.url), 'utf8');
  assert.ok(source.includes("const apiPrefix='https://api.github.com/repos/'+REPO;"));
  assert.match(source, /force:false/);
  assert.match(source, /latest!==head/);
  assert.match(source, /expectedSectorsDigest,expectedRoadsDigest/);
  assert.equal(typeof saveBaseTransaction, 'function');
});

test('isolated CI has no deployment job or write permissions', () => {
  const workflow = readFileSync(new URL('../.github/workflows/dev2-save-guard-isolated-qa.yml', import.meta.url), 'utf8');
  assert.match(workflow, /branches: \[dev2-save-guard-20261231\]/);
  assert.match(workflow, /permissions:\s*\n\s*contents: read/);
  assert.doesNotMatch(workflow, /(?:^|\n)\s*(?:deploy|publish|pages):\s*(?:\n|$)/im);
  assert.doesNotMatch(workflow, /(?:actions\/deploy-pages|peaceiris\/actions-gh-pages|git push|gh release create)/i);
});

test('isolated CI cannot retain checkout credentials or run against another ref', () => {
  const workflow = readFileSync(new URL('../.github/workflows/dev2-save-guard-isolated-qa.yml', import.meta.url), 'utf8');
  assert.match(workflow, /persist-credentials:\s*false/);
  assert.match(workflow, /git rev-parse HEAD/);
  assert.match(workflow, /github\.sha/);
  assert.doesNotMatch(workflow, /pull_request_target|workflow_run|repository_dispatch/);
  assert.doesNotMatch(workflow, /secrets\.|\bGH_TOKEN\b|\bGITHUB_TOKEN\b/);
});
