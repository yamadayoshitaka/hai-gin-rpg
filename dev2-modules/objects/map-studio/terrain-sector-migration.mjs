import {createTerrainMigration} from './terrain-migration.mjs';
import {createProvisionalSectorSource} from './provisional-sector-source.mjs';
// Compact per-semantic palette; no duplication of 8.64 million material objects.
export function migrateSectorSource(source,requirements,registry){
 const migrate=createTerrainMigration(requirements,registry);
 const palette=Object.fromEntries([...new Set(source.semanticTerrain)].sort().map(tileId=>[tileId,migrate({tileId})]));
 const missing=[...new Set(Object.values(palette).flatMap(p=>p.missing))].sort();
 return {...source,materialPalette:palette,missingMaterials:missing,materialStatus:missing.length?'missing':'mapped'};
}
export function* migrateMainland(field,mainland,requirements,registry){
 if(mainland.sectors.length!==800||new Set(mainland.sectors.map(s=>s.id)).size!==800)throw Error('invalid mainland');
 for(const s of mainland.sectors)yield migrateSectorSource(createProvisionalSectorSource(field,s.id,registry),requirements,registry);
}
export function readMigratedCell(source,x,z){
 if(!Number.isInteger(x)||!Number.isInteger(z)||x<0||z<0||x>=source.width||z>=source.height)throw RangeError('cell');
 const semantic=source.semanticTerrain[z*source.width+x];
 const entry=source.materialPalette?.[semantic];if(!entry)throw Error('missing palette entry');
 return structuredClone(entry);
}
