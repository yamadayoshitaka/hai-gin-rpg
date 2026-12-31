import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const editor=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');

test('failed canonical save preserves pending draft, unlocks controls and never reports successful revision',()=>{
 const start=editor.indexOf("$('save').onclick=async()=>{");
 const end=editor.indexOf('for(const s of sectors)',start);
 assert.ok(start>=0&&end>start,'2D save handler missing');
 const handler=editor.slice(start,end);
 assert.match(handler,/saving=true;refreshDraft\(\)/);
 assert.match(handler,/saveBaseTransaction\(\{token,expectedWorldDigest,expectedRegistryDigest,expectedSectorsDigest,expectedRoadsDigest,operations:structuredClone\(operations\)\}\)/);
 const failure=handler.match(/\}catch\(e\)\{([^}]+)\}/);
 assert.ok(failure,'save failure must have explicit recovery handler');
 assert.match(failure[1],/保存確認できません/);
 assert.match(failure[1],/saving=false;refreshDraft\(\)/);
 assert.doesNotMatch(failure[1],/operations\.length=0|goToRevision\(/);
 const success=handler.slice(0,failure.index);
 assert.match(success,/operations\.length=0;refreshDraft\(\);goToRevision\(result\.revision\)/);
});
test('stale and conflicting saves offer revision-safe reloading without silently discarding drafts',()=>{
 assert.match(editor,/最新HEAD読込失敗/);
 assert.match(editor,/未保存の下書きを破棄して再読込しますか/);
 assert.match(editor,/未保存の下書きは3Dに反映されません/);
 assert.match(editor,/保存トークンを入力してください/);
 assert.match(editor,/\$\('save'\)\.disabled=saving\|\|!operations\.length/);
});
