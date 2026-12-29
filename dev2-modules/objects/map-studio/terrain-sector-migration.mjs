import {createTerrainMigration} from './terrain-migration.mjs';
import {createProvisionalSectorSource} from './provisional-sector-source.mjs';
const key=(semantic,base)=>semantic===base?semantic:semantic+'|'+base;
export function migrateSectorSource(source,requirements,registry){
 const migrate=createTerrainMigration(requirements,registry),palette={};
 for(let i=0;i<source.semanticTerrain.length;i++){
  const tileId=source.semanticTerrain[i],baseTileId=source.baseSemanticTerrain?.[i]??tileId,k=key(tileId,baseTileId);
  if(!palette[k])palette[k]=migrate({tileId,baseTileId});
 }
 const missing=[...new Set(Object.values(palette).flatMap(p=>p.missing))].sort();
 return {...source,materialPalette:palette,missingMaterials:missing,materialStatus:missing.length?'partial':'mapped'};
}
export function* migrateMainland(field,mainland,requirements,registry){
 if(mainland.sectors.length!==800||new Set(mainland.sectors.map(s=>s.id)).size!==800)throw Error('invalid mainland');
 for(const s of mainland.sectors)yield migrateSectorSource(createProvisionalSectorSource(field,s.id,registry),requirements,registry);
}
export function readMigratedCell(source,x,z){
 if(!Number.isInteger(x)||!Number.isInteger(z)||x<0||z<0||x>=source.width||z>=source.height)throw RangeError('cell');
 const i=z*source.width+x,semantic=source.semanticTerrain[i],base=source.baseSemanticTerrain?.[i]??semantic;
 const entry=source.materialPalette?.[key(semantic,base)];if(!entry)throw Error('missing palette entry');
 return structuredClone(entry);
}
