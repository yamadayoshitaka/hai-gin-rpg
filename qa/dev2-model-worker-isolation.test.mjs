import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {GithubJobs,REPO,COMMON_TAG,COMMON_SHA,SCHEMA} from '../dev2/model-creator-api.mjs';
import {auditIsolatedScope} from './dev2-isolated-scope-gate.mjs';

const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
test('DEV2 menu uploads portraits only through a fixed private worker, not the map build',()=>{
 const menu=read('dev2/index.html'),ui=read('dev2/character-model-creator.mjs'),api=read('dev2/model-creator-api.mjs');
 assert.match(menu,/href="\.\/character-model-creator\.html"/);
 assert.match(ui,/await api\.create\(f\)/);
 assert.match(ui,/await api\.model\(r,/);
 assert.match(ui,/await api\.register\(selected\.id\)/);
 assert.match(api,/model-create\.yml\/dispatches/);
 assert.equal(REPO,'yamadayoshitaka/hai-gin-rpg-model-jobs');
 assert.equal(COMMON_TAG,'sr-common-v10');
 assert.match(COMMON_SHA,/^[0-9a-f]{64}$/);
 assert.equal(SCHEMA,'sr-model-job-v1');
 assert.doesNotMatch(api,/dev2-objects|dev2-integrate|dev2-branch-publish|hai-gin-rpg-dev2/);
});
test('model API rejects any request outside the private model repository before transport',async()=>{
 let requested=0;
 const api=new GithubJobs('test-fine-grained-token',async()=>{requested++;throw Error('Network should never be reached');});
 await assert.rejects(api.call('/repos/yamadayoshitaka/hai-gin-rpg/contents/dev2/index.html'),/専用リポジトリ以外/);
 assert.equal(requested,0);
});
test('model API fails closed when worker is absent or repository is public',async()=>{
 const p='/repos/'+REPO;
 const handler=entries=>async url=>({ok:true,status:200,json:async()=>entries[url.slice('https://api.github.com'.length)]});
 const publicApi=new GithubJobs('token',handler({[p]:{full_name:REPO,private:false,visibility:'public'}}));
 await assert.rejects(publicApi.connect(),/非公開専用リポジトリ/);
 const missingWorker=new GithubJobs('token',handler({
  [p]:{full_name:REPO,private:true,visibility:'private',default_branch:'main'},
  [p+'/actions/workflows/model-create.yml']:{state:'disabled_manually'}
 }));
 await assert.rejects(missingWorker.connect(),/モデル生成ワークフロー未設定/);
});
test('map-only CI cannot change the mannequin upload UI, job API or character assets',()=>{
 for(const path of ['dev2/character-model-creator.html','dev2/character-model-creator.mjs',
 'dev2/character-model-preview.html','dev2/model-creator-api.mjs','dev2/characters/mannequin/file.glb']){
  assert.deepEqual(auditIsolatedScope([path]),[path],path);
 }
 assert.deepEqual(auditIsolatedScope(['dev2/objects/base-3d.html']),[]);
});
