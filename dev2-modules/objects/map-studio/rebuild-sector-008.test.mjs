import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
const root=new URL('.',import.meta.url);const viewer=readFileSync(new URL('rebuild-sector-008.html',root),'utf8');const editor=readFileSync(new URL('index.html',root),'utf8');
test('new viewer reads canonical sector transfer',()=>{assert.match(viewer,/dev2-erindor-908-v1-viewer:/);assert.match(viewer,/sourcePlacements/);assert.match(editor,/sectorTransferKey\(layoutName,selectedSector\)/)});
test('new viewer validates complete 120x90 ground and shared vertices',()=>{assert.match(viewer,/10800/);assert.match(viewer,/121\*91/);assert.match(viewer,/h\[k\]\+=v;n\[k\]\+\+/);assert.match(viewer,/h\[k\]\/\=n\[k\]/)});
test('new viewer includes touch movement and ground following',()=>{assert.match(viewer,/onpointerdown/);assert.match(viewer,/height\(x,z\)\+1\.7/)});
test('editor links to new viewer without deleting legacy viewer',()=>{assert.match(editor,/\.\/rebuild-sector-008\.html/);assert.match(editor,/\.\/viewer\.html/)});
