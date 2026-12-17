export const proceduralWorldObjects=Object.freeze([
{id:'medieval-road-guardrail',name:'中世風道路柵',category:'外構',source:'procedural',lodPolicy:'static-spatial-batch'},
{id:'medieval-house-fence',name:'民家外周柵',category:'外構',source:'procedural',lodPolicy:'static-spatial-batch'},
{id:'medieval-street-lamp',name:'中世風街灯',category:'照明',source:'procedural',lodPolicy:'static-spatial-batch',nightLight:true},
{id:'tower_twin_complex_001',name:'双塔複合施設',category:'塔',source:'glb',lodPolicy:'regional-stream'}
].map(Object.freeze));
export function mergeProceduralWorldObjects(master){const rows=master.models??master.assets??[];const ids=new Set(rows.map(a=>a.id));return {...master,models:[...rows,...proceduralWorldObjects.filter(a=>!ids.has(a.id))]};}
