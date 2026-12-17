// Independent master registry; persistence is supplied by the studio adapter.
const copy=x=>JSON.parse(JSON.stringify(x));
const idOK=x=>typeof x==="string"&&/^[a-zA-Z0-9_-]{1,100}$/.test(x);
const vec=x=>Array.isArray(x)&&x.length===3&&x.every(Number.isFinite);
export class PartRegistry {
 #records=new Map();
 constructor(contract,records=[]){this.contract=copy(contract);for(const r of records)this.#insert(r);}
 #validate(r){
  if(!idOK(r.id)||!this.contract.categories[r.category]?.includes(r.type))throw Error("invalid id/category/type");
  for(const k of this.contract.partContract.required)if(!(k in r))throw Error("missing "+k);
  if(!["width","depth","height"].every(k=>Number.isFinite(r.dimensions?.[k])&&r.dimensions[k]>0))throw Error("invalid dimensions");
  if(!vec(r.translation)||!vec(r.rotation)||!vec(r.scale)||r.scale.some(x=>x<=0))throw Error("invalid transform");
  if(!Array.isArray(r.anchors)||r.anchors.some(a=>!idOK(a.id)||!vec(a.position)||!vec(a.normal)||Math.abs(Math.hypot(...a.normal)-1)>0.001))throw Error("invalid anchors");
  if(!Number.isFinite(r.confidence)||r.confidence<0||r.confidence>1)throw Error("invalid confidence");
  if(!this.contract.partContract.status.includes(r.status))throw Error("invalid status");
  if(!Array.isArray(r.source?.views)||r.source.views.some(v=>!this.contract.views.includes(v))||typeof r.source.observed!=="boolean")throw Error("invalid source");
  for(const k of ["parentId","masterId"])if(r[k]!==null&&!idOK(r[k]))throw Error("invalid reference");
 }
 #insert(r){this.#validate(r);if(this.#records.has(r.id))throw Error("duplicate id");this.#records.set(r.id,copy(r));}
 get(id){const r=this.#records.get(id);return r?copy(r):null;}
 search(filter={}){return [...this.#records.values()].filter(r=>["category","type","status"].every(k=>filter[k]===undefined||r[k]===filter[k])).map(copy);}
 #references(r){for(const k of ["parentId","masterId"])if(r[k]!==null&&(r[k]===r.id||!this.#records.has(r[k])))throw Error("invalid reference "+k);
 const seen=new Set([r.id]);let p=r.parentId;while(p!==null){if(seen.has(p))throw Error("parent cycle");seen.add(p);p=this.#records.get(p)?.parentId??null;}}
 register(r){const v={...copy(r),status:"candidate",revision:1};this.#validate(v);this.#references(v);this.#insert(v);return this.get(v.id);}
 update(id,patch,revision){const old=this.get(id);if(!old||old.revision!==revision)throw Error("revision conflict");const v={...old,...copy(patch),id,status:"candidate",revision:revision+1};this.#validate(v);this.#references(v);this.#records.set(id,v);return this.get(id);}
 remove(id,revision){const old=this.get(id);if(!old||old.revision!==revision)throw Error("revision conflict");if([...this.#records.values()].some(r=>r.parentId===id||r.masterId===id))throw Error("referenced part");this.#records.delete(id);}
 snapshot(){return this.search();}
}
