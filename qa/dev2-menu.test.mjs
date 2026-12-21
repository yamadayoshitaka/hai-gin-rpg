import test from 'node:test';import assert from 'node:assert/strict';import {readFile} from 'node:fs/promises';import {Script} from 'node:vm';
const m=JSON.parse(await readFile(new URL('../dev2/manifest.json',import.meta.url),'utf8'));const html=await readFile(new URL('../dev2/index.html',import.meta.url),'utf8');
test('module graph is complete and acyclic',()=>{assert.equal(m.modules.length,10);const map=new Map(m.modules.map(x=>[x.id,x]));assert.equal(map.size,10);const done=new Set(),active=new Set();function visit(id){assert.ok(map.has(id),id);assert.ok(!active.has(id),'cycle '+id);if(done.has(id))return;active.add(id);const x=map.get(id);assert.equal(x.branch,'dev2-'+id);assert.equal(x.path,id+'/');for(const d of x.dependencies)visit(d);active.delete(id);done.add(id)}for(const id of map.keys())visit(id)});
test('menu uses manifest and routes only available studio entries',async()=>{
  assert.ok(html.includes('./manifest.json'));
  for(const x of m.modules)assert.ok(html.includes(x.id+':'));
  const code=html.split('<script type="module">')[1].split('</script>')[0];
  const makeElement=()=>({children:[],append(...items){this.children.push(...items)}});
  const menu=makeElement(),status=makeElement();
  const fixture={modules:m.modules.map(x=>({...x,entryAvailable:x.id==='objects',publishedRevision:null}))};
  const document={createElement:makeElement,querySelector:s=>s==='#menu'?menu:status};
  const run=new Script('(async(document,fetch)=>{'+code+'})').runInNewContext();
  await run(document,async()=>({ok:true,json:async()=>fixture}));
  assert.equal(menu.children.length,fixture.modules.length);
  for(let i=0;i<fixture.modules.length;i++){
    const x=fixture.modules[i],link=menu.children[i].children[0];
    assert.equal(link.href,x.entryAvailable?'./'+x.path+'index.html':'./studio.html?module='+encodeURIComponent(x.id));
  }
  assert.match(status.textContent,/10 モジュール/);
});
