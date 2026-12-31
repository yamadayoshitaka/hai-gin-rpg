import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');

test('integration refuses stale base before considering 700-step approval and never writes production branches',()=>{
 const ci=read('.github/workflows/dev2-isolated-editor-qa.yml');
 assert.match(ci,/release-premerge-gate:/);
 assert.match(ci,/git merge-base --is-ancestor "\$BASE_SHA" HEAD/);
 assert.match(ci,/STALE_DEV2_INTEGRATION_BASE/);
 assert.match(ci,/DEV2_RELEASE_PHASE=premerge node qa\/dev2-release-quality-gate\.mjs/);
 assert.match(ci,/ref: \$\{\{ github\.event\.pull_request\.head\.sha \}\}/);
 assert.doesNotMatch(ci,/gh pr merge|git push origin dev2|git push origin main/);
});

test('latest HEAD reload preserves the selected sector and asks before discarding draft',()=>{
 const html=read('dev2/objects/base-placement-2d.html');
 assert.match(html,/\$\('reloadHead'\)\.onclick=async\(\)=>/);
 assert.match(html,/operations\.length&&!confirm\('未保存の下書きを破棄して再読込しますか？'\)/);
 assert.match(html,/const sha=\(await res\.json\(\)\)\.object\?\.sha;if\(!SHA_RE\.test/);
 assert.match(html,/url\.searchParams\.set\('revision',sha\)/);
 assert.match(html,/url\.searchParams\.set\('sector',selected\)/);
 assert.match(html,/最新HEAD読込失敗:/);
});

test('save retry cannot silently reuse the expired secret or discard pending changes',()=>{
 const html=read('dev2/objects/base-placement-2d.html');
 assert.match(html,/const token=\$\('token'\)\.value\.trim\(\);\$\('token'\)\.value=''/);
 assert.match(html,/if\(saving\|\|!operations\.length\)return/);
 assert.match(html,/\}catch\(e\)\{\$\('saveStatus'\)\.textContent='保存確認できません: '\+e\.message;saving=false;refreshDraft\(\)/);
 assert.match(html,/operations\.length=0;refreshDraft\(\);goToRevision\(result\.revision\)/);
});
