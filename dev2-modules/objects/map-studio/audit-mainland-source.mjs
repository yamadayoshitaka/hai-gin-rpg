import fs from 'node:fs';
import {createField} from './erindor-field-908.mjs';
import {createProvisionalSectorSource} from './provisional-sector-source.mjs';
const read = p => JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
const mainland=read('./erindor-mainland-800.json'),islands=read('./erindor-islands-108.json'),network=read('./erindor-network-908.json'),registry=read('../registry.json');
const field=createField(mainland,islands,network);
const idSet=new Set(),coordinates=new Map(),counts={},baseCounts={},edges=new Map(),roadWarnings=[];
let cells=0,vertices=0,sharedEdgePairs=0,sharedVertexChecks=0,roadCells=0,riverCells=0,bridgeCells=0;
const sectorSummaries=[];
const equal=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
for(const s of mainland.sectors){
 if(idSet.has(s.id)||coordinates.has(s.x+','+s.z))throw Error('duplicate sector');
 idSet.add(s.id);coordinates.set(s.x+','+s.z,s.id);
 const src=createProvisionalSectorSource(field,s.id,registry),h=src.heightsM;
 if(h.length!==91||h.some(r=>r.length!==121||r.some(x=>!Number.isFinite(x))))throw Error('height grid '+s.id);
 const edge={north:h[0],south:h[90],west:h.map(r=>r[0]),east:h.map(r=>r[120])};
 for(const [dx,dz,a,b] of [[-1,0,'west','east'],[1,0,'east','west'],[0,-1,'north','south'],[0,1,'south','north']]){
  const other=edges.get((s.x+dx)+','+(s.z+dz));if(!other)continue;
  if(!equal(edge[a],other[b]))throw Error('height seam '+s.id+' '+a);
  sharedEdgePairs++;sharedVertexChecks+=edge[a].length;
 }
 edges.set(s.x+','+s.z,edge);
 const local={};for(const id of src.semanticTerrain){counts[id]=(counts[id]??0)+1;local[id]=(local[id]??0)+1;}
 for(const id of src.baseSemanticTerrain)baseCounts[id]=(baseCounts[id]??0)+1;
 cells+=src.semanticTerrain.length;vertices+=h.length*h[0].length;roadCells+=src.roadCells.length;riverCells+=src.riverCells.length;bridgeCells+=local.P1_BRIDGE_V1??0;
 for(const i of src.roadCells){const x=i%120,z=Math.floor(i/120);const c=field.cell(s,x,z,[h[z][x],h[z][x+1],h[z+1][x+1],h[z+1][x]]);if(c.roadGradeWarning)roadWarnings.push(s.id+':'+i);}
 sectorSummaries.push({id:s.id,x:s.x,z:s.z,semanticCounts:local,roadCells:src.roadCells.length,riverCells:src.riverCells.length});
}
if(idSet.size!==800||cells!==8640000)throw Error('mainland cardinality');
const result={status:'definition-geometry-audit-only',sectors:idSet.size,cells,verticesIncludingDuplicates:vertices,sharedEdgePairs,sharedVertexChecks,semanticCounts:counts,baseSemanticCounts:baseCounts,roadCells,riverCells,bridgeCells,steepRoadCells:roadWarnings.length,steepRoadExamples:roadWarnings.slice(0,20),sectorSummaries};
const out=process.argv[2];if(out)fs.writeFileSync(out,JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify({...result,sectorSummaries:undefined},null,2));
