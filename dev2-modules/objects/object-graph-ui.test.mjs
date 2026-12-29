import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {buildObjectGraph,mapPreviewObjects} from './object-graph.mjs';
import {spawnSync} from 'node:child_process';
const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');
test('object list uses central graph and links to the individual GLB viewer',()=>{
 const page=read('registry.html');
 assert(page.includes('buildObjectGraph'));
 assert(page.includes("new URL('./viewer.html',location.href)"));
 assert(page.includes('個別3D確認のみ・2D配置不可'));
 assert(page.includes('isPhotorealisticApproved(x)'));
 assert(page.includes('未審査または不合格・2D配置不可'));
 assert(page.includes('reviewImages?.near'));
});
test('individual viewer reads central registry and restricts GLB to local origin',()=>{
 const page=read('viewer.html');
 assert(page.includes('graph.resolve(id,{allowCandidate:true})'));
 assert(page.includes('candidateURL.origin!==location.origin'));
 assert(page.includes('model.src=candidateURL.href'));
});

test('individual viewer exposes fail-closed photoreal review and does not equate GLB load with approval',()=>{
 const page=read('viewer.html');
 assert(page.includes('isPhotorealisticApproved(item)'));
 assert(page.includes('未合格・2D配置禁止'));
 assert(page.includes('造形'));
 assert(page.includes('PBR材質'));
 assert(page.includes('継ぎ目'));
 assert(page.includes('スマホ性能'));
 assert(page.includes('写実品質合格を意味しません'));
});

test('2D editor never silently filters saved placements and stops saving when source is invalid',()=>{
 if(!existsSync(new URL('map-studio/index.html',import.meta.url))){
  // The canonical 800-sector entry is a world selection screen, not a
  // writable 2D placement editor. Do not pretend it can save placements.
  const page=read('../../dev2/erindor-2d.html');
  assert(page.includes('erindor-800-sectors.json'));
  assert(page.includes('erindor-natural-base-placements.json'));
  assert(page.includes('sectorAt')&&page.includes('sectorCenter'));
  assert(!page.includes('placements=saved.filter('));
  return;
 }
 const page=read('map-studio/index.html');
 assert(page.includes('const invalid=saved.filter('));
 assert(page.includes('placements=saved'));
 assert(page.includes('保護停止・保存禁止'));
 assert(page.includes("['save','export-map','preview','edit-lock']"));
 assert(!page.includes('placements=saved.filter('));
});

test('historical owner approval cannot masquerade as current photoreal certification',()=>{
 const page=read('registry.html');
 assert(page.includes('x.visualEvidence?.observations'));
 assert(page.includes('旧ステータス approved'));
 assert(page.includes('写実品質の合格・2D配置許可を意味しません'));
});

test('individual GLB viewer exposes all registered LODs and their independent generation previews',()=>{
 const page=read('viewer.html');
 assert(page.includes('id="lod-links"'));
 assert(page.includes('id="review-images"'));
 assert(page.includes("next.searchParams.set('lod',lodName)"));
 assert(page.includes('availableLods[lodName]'));
 assert(page.includes('item.reviewImages[lodName]'));
 assert(page.includes('生成時参考画像'));
});

test('individual GLB viewer inline module parses as valid JavaScript',()=>{
 const html=read('viewer.html');
 const match=html.match(/<script type="module">([\s\S]*?)<\/script>/);
 assert(match,'inline viewer module missing');
 const result=spawnSync(process.execPath,['--check','--input-type=module'],{input:match[1],encoding:'utf8'});
 assert.equal(result.status,0,result.stderr);
});

test('GLB load timing is reported as device-specific evidence, never as quality or FPS approval',()=>{
 const page=read('viewer.html');
 assert(page.includes('let loadStarted=0;'));
 assert(page.includes('loadStarted=performance.now();'));
 assert(page.indexOf('loadStarted=performance.now();')>page.indexOf("method:'HEAD'"));
 assert(page.includes("(level||'near')+' LOD / 読込 '"));
 assert(page.includes('FPS・写実品質合格を意味しません'));
});

test('nature Blender generator remains syntactically valid and meadow stems follow actual terrain',()=>{
 const source=read('unified/engine/nature/build_nature_blender.py');
 const result=spawnSync('python3',['-c','import ast,sys;ast.parse(sys.stdin.read())'],{input:source,encoding:'utf8'});
 assert.equal(result.status,0,result.stderr);
 assert(source.includes('BVHTree.FromObject(terrain'));
 assert(source.includes('terrain_bvh.ray_cast('));
 assert(source.includes('TerrainRootedFlowerStems'));
 assert(source.includes('stem_height=max(.025,z-root_z)'));
});

test('ground scatter has tapered fringe instead of hard square blade cutoff',()=>{
 const source=read('unified/engine/nature/build_nature_blender.py');
 assert(source.includes('edge_dist=min(1.9-abs(x),1.9-abs(y))'));
 assert(source.includes('if rng.random()>fringe:continue'));
 assert.match(source,/h=rng\.uniform\(\.[0-9]+,\.[0-9]+\)\*\(\.[0-9]+\+\.[0-9]+\*fringe\)/);
});

test('standalone 3D viewer checks registered GLB existence before rendering',()=>{
 const page=read('viewer.html');
 assert(page.includes("method:'HEAD'"));
 assert(page.includes('登録GLB実体 HTTP '));
 assert(page.includes('登録GLBが空ファイル'));
 assert(page.includes('lengthHeader===null?null:Number(lengthHeader)'));
 assert(page.indexOf("method:'HEAD'")<page.indexOf('model.src=candidateURL.href'));
});

test('nature GLB workflow bounds dependency setup and retains quality validation',()=>{
 // The isolated dev2 integration payload does not include root .github workflows.
 // Check workflow wiring only in the source checkout; other checks run in both.
 if (!existsSync(new URL('../../.github/workflows/dev2-nature-rebuild.yml',import.meta.url))) return;
 const workflow=read('../../.github/workflows/dev2-nature-rebuild.yml');
 assert(workflow.includes('timeout 120s sudo apt-get'));
 assert(workflow.includes('timeout 480s sudo apt-get'));
 assert(workflow.includes('timeout 180s pip install Pillow'));
 assert(workflow.includes('timeout 180s npm install'));
 assert(workflow.includes('Download only selected CC0 photo sources'));
 assert(workflow.includes('Khronos actual GLB validation'));
 assert(workflow.includes('Register candidate assets before 2D placement'));
 assert(workflow.includes('python dev2-modules/objects/unified/engine/nature/release_gate.py'));
});

test('nature candidates track five visual improvement cycles without automatic approval',()=>{
 const source=read('unified/engine/nature/stage_candidates.py');
 assert(source.includes("previous.get('photorealRevisionCycle',0)"));
 assert(source.includes('assert previous_cycle<5'));
 assert(source.includes('cycle=previous_cycle+1'));
 assert(source.includes("'photorealRevisionLimit':5"));
 assert(source.includes("'photorealRevisionState':'review_required'"));
 assert(source.includes("'geometry':False,'pbrMaterials':False,'seams':False,'mobilePerformance':False"));
 assert(source.includes("'approved':False,'active':False,'registrationReady':False"));
});

test('exhausted nature revision is rejected before any candidate files are written',()=>{
 const source=read('unified/engine/nature/stage_candidates.py');
 const preflight=source.indexOf('for recipe,_ in rows:');
 const cap=source.indexOf('assert previous_cycle<5',preflight);
 const staging=source.indexOf('for recipe,meta in rows:',preflight);
 const mkdir=source.indexOf('directory.mkdir(',staging);
 const copy=source.indexOf('shutil.copyfile(',staging);
 assert(preflight>=0 && cap>preflight && staging>cap && mkdir>staging && copy>mkdir,
  'All revision caps must be checked before any directory creation or GLB/image copy');
});

test('grassland flower meadow and independent grass recipes persist while eligible revisions can advance',()=>{
 const recipes=JSON.parse(read('unified/engine/nature/recipes.json'));
 assert(Array.isArray(recipes.revisionKeys) && recipes.revisionKeys.length>0);
 assert.equal(new Set(recipes.revisionKeys).size,recipes.revisionKeys.length);
 assert(recipes.revisionKeys.every(key=>recipes.items.some(item=>item.key===key)));
 const byKey=new Map(recipes.items.map(x=>[x.key,x]));
 assert.equal(byKey.get('grassland').scatter,'grass');
 assert.equal(byKey.get('flowermeadow').scatter,'flowers');
 assert.equal(byKey.get('grass').shape,'grass');
 const source=read('unified/engine/nature/build_nature_blender.py');
 assert(source.includes('flower_edge=min(1.8-abs(x),1.8-abs(y))'));
 assert(source.includes('if rng.random()>max(0.,min(1.,flower_edge/.35)):continue'));
 assert(source.includes('TerrainRootedFlowerStems'));
});

test('all generated nature assets export actual near mid far JPG review evidence',()=>{
 // The isolated dev2 integration payload does not include root .github workflows.
 // Check workflow wiring only in the source checkout; other checks run in both.
 if (!existsSync(new URL('../../.github/workflows/dev2-nature-rebuild.yml',import.meta.url))) return;
 const workflow=read('../../.github/workflows/dev2-nature-rebuild.yml');
 assert(workflow.includes('Export actual Cycles preview JPGs for visual quality comparison'));
 assert(workflow.includes("for key in keys:"));
 assert(workflow.includes("for lod in ('near','mid','far'):"));
 assert(workflow.includes("source=root/key/(lod+'.png')"));
 assert(workflow.includes("img.convert('RGB').save(dest,'JPEG',quality=93"));
 assert(workflow.indexOf('Generate and re-import changed Blender GLBs and Cycles renders')<workflow.indexOf('Export actual Cycles preview JPGs'));
 assert(workflow.indexOf('Export actual Cycles preview JPGs')<workflow.indexOf('Khronos actual GLB validation'));
});

test('regenerated approved nature assets remain protected and use isolated review candidates',()=>{
 const source=read('unified/engine/nature/stage_candidates.py');
 assert(source.includes("protected=canonical in by_id and by_id[canonical].get('status')=='approved'"));
 assert(source.includes('oid=target_id(by_id,canonical)'));
 assert(source.includes("return revision if revision in by_id or by_id.get(canonical,{}).get('status')=='approved' else canonical"));
 assert(source.includes("row['revisesObjectId']=canonical"));
 assert(source.includes("row.pop('generationRecipeKey',None)"));
 assert(source.includes("'status':'candidate','approved':False,'active':False"));
});

test('nature candidate registration persists verified Cycles JPG for individual visual review',()=>{
 const source=read('unified/engine/nature/stage_candidates.py');
 assert(source.includes("jpg=(src/(m['level']+'.jpg')).read_bytes()"));
 assert(source.includes("jpg[:2]==bytes.fromhex('ffd8')"));
 assert(source.includes("for ext in ('.glb','.png','.jpg')"));
 assert(source.includes("'reviewImages':{level:rel+'/'+level+'.jpg' for level in lods}"));
});

test('nature release integrity gate verifies protected revision candidate GLBs and JPGs',()=>{
 const source=read('unified/engine/nature/release_gate.py');
 assert(source.includes("revisions=[x for x in rows if x.get('revisionOfRetiredId')]"));
 assert(source.includes("assert not any(x.get('revisesObjectId') for x in rows)"));
 assert(source.includes("revision['revisionOfRetiredId'] not in ids"));
 assert(source.includes("revision['status']=='candidate' and revision['approved'] is False and revision['active'] is False"));
 assert(source.includes('for x in new+revisions+trees:'));
 assert(source.includes('if x in new or x in revisions:'));
});

test('inactive unapproved GLB candidates remain visible for 3D review but cannot be placed',()=>{
 const page=read('registry.html');
 assert(page.includes("x.active!==false||(x.assetType==='pbr_surface'&&x.temporaryApproval===true&&x.placementReady===true)||(x.status==='candidate'&&x.viewerEnabled===true&&typeof x.candidateModel==='string')"));
 assert(page.includes("graph.resolve(x.id,{allowCandidate:true})"));
 assert(page.includes('const canPlace=selectable&&placeable.has(x.id)'));
 assert(page.includes('個別3D確認のみ・2D配置不可'));
 const data=JSON.parse(read('registry.json'));
 const candidate=data.items.find(x=>x.status==='candidate'&&x.active===false&&x.viewerEnabled===true&&x.candidateModel);
 if(candidate){
  const graph=buildObjectGraph(data,{files:[]});
  assert.equal(graph.resolve(candidate.id,{allowCandidate:true}).ok,true);
  assert.equal(mapPreviewObjects(data).has(candidate.id),candidate.temporaryApproval===true);
 }else assert(data.items.some(x=>x.status==='candidate'),'candidate registry must not be empty');
});
test('individual nature JPG previews appear on the central object list',()=>{
 const page=read('registry.html');
 assert(page.includes('reviewImages?.near'));
 assert(page.includes('near\\.(?:jpg|png)'));
 assert(page.includes("img.src='./'+preview"));
 const data=JSON.parse(read('registry.json'));
 const previews=data.items.filter(x=>x.reviewImages?.near);
 for(const x of previews)assert.match(x.reviewImages.near,/\.(?:jpg|png)$/);
});
test('object-list inline module parses as JavaScript',()=>{
 const html=read('registry.html');
 const begin='<script type="module">',end='</script>';
 const from=html.indexOf(begin),to=html.indexOf(end,from+begin.length);
 assert(from>=0&&to>from,'inline object-list module missing');
 const result=spawnSync(process.execPath,['--check','--input-type=module'],{input:html.slice(from+begin.length,to),encoding:'utf8'});
 assert.equal(result.status,0,result.stderr);
});

test('object inventory remains available if optional screen or action master fails',()=>{
 const page=read('registry.html');
 assert(page.includes('let screenRoot=null'));
 assert(page.includes('画面構成マスタ警告:'));
 assert(page.includes('オブジェクト一覧は継続読込'));
 assert(!page.includes("await fetchTimeout('./action-master.json')"));
 assert(!page.includes('createScreenActionRouter({'));
 assert(page.includes("await fetchTimeout('./registry.json?v='+Date.now())"));
});

test('physics viewer refuses NOT_APPROVED without masking the individual GLB review path',()=>{
 const source=read('unified/engine/viewer.mjs');
 assert(source.includes("codes.includes('NOT_APPROVED')"));
 assert(source.includes("detail.href='../../viewer.html?objectId='+encodeURIComponent(id)"));
 assert(source.includes('err.previewOnly=true'));
 assert(source.includes("if(!e.previewOnly)status('初期化失敗: '+e.message)"));
 assert(source.includes('loadVerifiedApprovedObject({'));
});

test('every inventory GLB quality link targets dedicated viewer, never physics engine',()=>{
 const page=read('registry.html');
 assert(page.includes("const reviewTarget=target.href"));
 assert(page.includes("target.searchParams.set('objectId',x.id)"));
 assert(page.includes("target.searchParams.set('view','quality')"));
 assert(page.includes("target.searchParams.set('v','20261225-review-route-2')"));
 assert(page.includes('個別GLB品質確認（物理検証とは別）'));
 assert(!page.includes("reviewTarget='./unified/engine/index.html"));
 assert(page.includes("const canPlace=selectable&&placeable.has(x.id)&&(x.temporaryApproval===true||isPhotorealisticApproved(x))"));
});

test('inactive tree candidates remain in GLB review and JPG evidence gallery, not 2D',()=>{
 const page=read('registry.html');const viewer=read('viewer.html');
 assert(page.includes('graph.resolve(x.id,{allowCandidate:true}).ok'));
  assert(page.includes('let reviewResolvable=true;'));
  assert(page.includes('const canPlace=selectable&&placeable.has(x.id)&&(x.temporaryApproval===true||isPhotorealisticApproved(x))'));
 assert(page.includes('const candidateReview=x.status===\'candidate\'&&x.viewerEnabled===true'));
 assert(page.includes("const canPlace=selectable&&placeable.has(x.id)&&(x.temporaryApproval===true||isPhotorealisticApproved(x))"));
 assert(viewer.includes('(?:jpg|png)'));
 const registry=JSON.parse(read('registry.json'));
 for(const id of ['NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE','NATURE_TREE_VOLUMETRIC_CONIFER_CANDIDATE']){
  const x=registry.items.find(v=>v.id===id);
  assert(x&&x.active===false&&x.status==='candidate'&&x.viewerEnabled===true,id);
  assert(buildObjectGraph(registry,{files:[]}).resolve(id,{allowCandidate:true}).ok,id);
  assert.equal(mapPreviewObjects(registry).has(id),x.temporaryApproval===true,id);
 }
});

test('candidate GLB viewer explicitly distinguishes LOD registration from actual mobile QA',()=>{
 const page=read('viewer.html');
 assert(page.includes('未承認候補：GLB形状・LOD・参考画像の閲覧のみ可能'));
 assert(page.includes('LOD登録値（生成記録・実機性能ではありません）'));
 assert(page.includes("Number.isFinite(r?.triangles)"));
 assert(page.includes("const availableLods=item.temporaryApproval===true&&item.lodModels?item.lodModels:item.status==='candidate'?item.candidateLodModels:item.lodModels"));
 assert(page.includes('GLB実体確認済み・3D読込中'));
});

test('all candidate objects are viewer-only, including furniture and guardrails',()=>{
 const registry=JSON.parse(read('registry.json'));
 const graph=buildObjectGraph(registry,{files:[]});
 const placeable=mapPreviewObjects(registry);
 for(const item of registry.items.filter(x=>x.status==='candidate')){
  if(item.assetType==='pbr_surface'){
   assert.equal(placeable.has(item.id),false,'PBR surface must be material-only: '+item.id);
   assert.equal(item.temporaryApproval,true);
  }else assert.equal(placeable.has(item.id),item.temporaryApproval===true&&Boolean(item.surface?.repoPath||item.activeModel||item.candidateModel),'candidate GLB placement mismatch: '+item.id);
  if(item.viewerEnabled===true&&item.candidateModel){
   assert(graph.resolve(item.id,{allowCandidate:true}).ok,'candidate review blocked: '+item.id);
  }
 }
 const source=read('object-graph.mjs');
 assert(source.includes("row.status==='candidate'"));
 assert(source.includes("row.approved===false"));
 assert(source.includes("row.approved!==true"),'map tiles and assemblies require explicit approval');
});

test('inventory review links use registered GLB path and graph for every category',()=>{
 const page=read('registry.html');
 assert(page.includes('const reviewAllowed=x.viewerEnabled===true&&(x.temporaryApproval===true||reviewResolvable)'));
 assert(page.includes("typeof(x.surface?.repoPath||x.activeModel||x.candidateModel)==='string'"));
 assert(page.includes('if(reviewAllowed){'));
 assert(page.includes("const reviewTarget=target.href"));
 assert(!page.includes("if(candidateReview||selectable&&x.viewerEnabled){"));
});

test('inventory never advertises an absent near/mid/far GLB LOD',()=>{
 const page=read('registry.html');
 assert(page.includes("const lod=(x.temporaryApproval===true&&x.lodModels?x.lodModels:x.status==='candidate'?x.candidateLodModels:x.lodModels)?.[level]"));
 assert(page.includes("if(lod?.repoPath)a.append(link("));
 assert(!page.includes("for(const level of ['near','mid','far'])a.append(link("));
});

test('inventory links only when GLB review is resolvable and reports 2D gate honestly',()=>{
 const html=read('registry.html');
 assert(html.includes('if(!reviewAllowed){'));
 assert(html.includes("else a.append(link((x.name||x.id)+' ('+x.id+')',target.href))"));
 assert(html.includes("canPlace?'2D配置可能':reviewAllowed?'個別3D確認のみ・2D配置不可':'3D確認不可・2D配置不可'"));
});
