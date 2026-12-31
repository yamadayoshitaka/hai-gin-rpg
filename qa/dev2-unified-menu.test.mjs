import { readFileSync, existsSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';

const root = process.cwd();
const entry = path.join(root, 'dev2/index.html');
const html = readFileSync(entry, 'utf8');
const hrefs = [...html.matchAll(/<a\s+href="(\.\/[^"]+)"/g)].map(m => m[1]);

test('DEV2 menu routes base placement through inventory and protects mannequin', () => {
  for (const required of [
    './objects/registry.html',
    './objects/audio-management.html',
    './character-model-creator.html'
  ]) {
    assert.equal(hrefs.filter(h => h === required).length, 1, required + ' must appear once');
  }
  assert.equal(hrefs.length, new Set(hrefs).size, 'duplicate menu destinations');
  assert.ok(!hrefs.includes('./erindor-walk-prototype.html'));
  assert.ok(!hrefs.includes('./world-management.html'));
});

test('every DEV2 menu target exists in the DEV2 release directory', () => {
  for (const href of hrefs) {
    const pathname = href.slice(2).split(/[?#]/, 1)[0];
    assert.ok(!pathname.includes('..'), 'unsafe path: ' + href);
    assert.ok(existsSync(path.join(root, 'dev2', pathname)), 'missing menu target: ' + href);
  }
});

test('mannequin creator loads its isolated source modules without changing original branch', () => {
  for (const file of ['character-model-creator.html', 'character-model-creator.mjs',
                      'character-model-preview.html', 'model-creator-api.mjs']) {
    assert.ok(existsSync(path.join(root, 'dev2', file)), 'missing mannequin asset: ' + file);
  }
  const page = readFileSync(path.join(root, 'dev2/character-model-creator.html'), 'utf8');
  const module = readFileSync(path.join(root, 'dev2/character-model-creator.mjs'), 'utf8');
  assert.match(page, /character-model-creator\.mjs/);
  assert.match(module, /model-creator-api\.mjs/);
});
