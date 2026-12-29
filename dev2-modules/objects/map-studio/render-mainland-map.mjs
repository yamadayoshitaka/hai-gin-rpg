// Actual 800-sector cell-derived cartographic preview, not a generated landscape.
import fs from 'node:fs';
import {createField} from './erindor-field-908.mjs';
import {createProvisionalSectorSource} from './provisional-sector-source.mjs';
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
const mainland=read('./erindor-mainland-800.json'),field=createField(mainland,read('./erindor-islands-108.json'),read('./erindor-network-908.json')),registry=read('../registry.json');
const colors={P1_CLIFF_SLOPE_V1:[105,94,82],P1_PLATEAU_V1:[139,139,88],P1_FOREST_GRASS_V1:[56,96,58],P1_GRASS_ROCK_V1:[112,125,93],P1_MOUNTAIN_PASS_V1:[122,112,102],P1_GRASS_SOIL_V1:[108,145,78],P1_STREAM_V1:[44,135,175],P1_SNOW_ROCK_V1:[220,227,224],P1_ROAD_GRAVEL_V1:[195,157,103],P1_BRIDGE_V1:[227,193,136],P1_COAST_INLAND_V1:[211,190,137]};
const minX=Math.min(...mainland.sectors.map(s=>s.x)),maxX=Math.max(...mainland.sectors.map(s=>s.x)),minZ=Math.min(...mainland.sectors.map(s=>s.z)),maxZ=Math.max(...mainland.sectors.map(s=>s.z));
const w=(maxX-minX+1)*120,h=(maxZ-minZ+1)*90,buf=Buffer.alloc(w*h*3);
for(let i=0;i<buf.length;i+=3){buf[i]=27;buf[i+1]=63;buf[i+2]=86;}
for(const s of mainland.sectors){
 const src=createProvisionalSectorSource(field,s.id,registry);
 for(let z=0;z<90;z++)for(let x=0;x<120;x++){
 const i=z*120+x,semantic=src.semanticTerrain[i],c=colors[semantic];if(!c)throw Error(semantic);
 const n=src.heightsM[z][x],dx=src.heightsM[z][x+1]-n,dz=src.heightsM[z+1][x]-n;
 const shade=semantic==='P1_STREAM_V1'||semantic==='P1_BRIDGE_V1'||semantic==='P1_ROAD_GRAVEL_V1'?1:Math.max(.65,Math.min(1.25,1-(dx+dz)*.023));
 const k=(((s.z-minZ)*90+z)*w+(s.x-minX)*120+x)*3;
 for(let j=0;j<3;j++)buf[k+j]=Math.round(Math.min(255,c[j]*shade));
 }
}
fs.writeFileSync(process.argv[2]??'mainland.ppm',Buffer.concat([Buffer.from(`P6\n${w} ${h}\n255\n`),buf]));
console.log(w,h);
