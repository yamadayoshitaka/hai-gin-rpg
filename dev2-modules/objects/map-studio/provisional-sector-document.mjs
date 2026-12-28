// Portable 2D sector document: deterministic base plus explicit edit overrides.
import {createProvisionalSectorSource} from './provisional-sector-source.mjs';
import {writeCellOverride} from './provisional-cell-overrides.mjs';
export function exportSectorDocument(source,baseRevision){
 if(!/^[0-9a-f]{40}$/.test(baseRevision))throw Error('immutable base revision required');
 return {version:1,sectorId:source.sectorId,baseRevision,faceOverrides:structuredClone(source.faceOverrides)};
}
export function restoreSectorDocument(doc,field,registry,baseRevision){
 if(doc?.version!==1||doc.baseRevision!==baseRevision||!/^[0-9a-f]{40}$/.test(baseRevision)||!Array.isArray(doc.faceOverrides))throw Error('invalid document or base revision mismatch');
 let source=createProvisionalSectorSource(field,doc.sectorId,registry);
 const seen=new Set();
 for(const entry of doc.faceOverrides){
  const i=entry.cellIndex;
  if(!Number.isInteger(i)||i<0||i>=source.width*source.height||seen.has(i))throw Error('invalid or duplicate cell');
  seen.add(i);
  source=writeCellOverride(source,i%source.width,Math.floor(i/source.width),entry.config,registry);
 }
 return source;
}
