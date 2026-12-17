import {materialPixels} from '../src/map-studio-material-pixels.mjs';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {deflateSync} from 'node:zlib';
import assert from 'node:assert/strict';
const {tiles}=JSON.parse(await readFile('data/map-studio/tiles.json','utf8'));
const out='test-results/map-texture-library';await mkdir(out,{recursive:true});
function crc(b){let c=0xffffffff;for(const x of b){c^=x;for(let i=0;i<8;i++)c=(c>>>1)^((c&1)?0xedb88320:0)}return (c^0xffffffff)>>>0}
function chunk(type,data){const t=Buffer.from(type),n=Buffer.alloc(4),c=Buffer.alloc(4);n.writeUInt32BE(data.length);c.writeUInt32BE(crc(Buffer.concat([t,data])));return Buffer.concat([n,t,data,c])}
function png(data,w,h){const hdr=Buffer.alloc(13);hdr.writeUInt32BE(w);hdr.writeUInt32BE(h,4);hdr[8]=8;hdr[9]=6;const raw=Buffer.alloc((w*4+1)*h);for(let y=0;y<h;y++)raw.set(data.subarray(y*w*4,(y+1)*w*4),y*(w*4+1)+1);return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',hdr),chunk('IDAT',deflateSync(raw)),chunk('IEND',Buffer.alloc(0))])}
const report=[];for(const t of tiles){const p=materialPixels(t.baseTileId||t.id,t.color,t.id,1024);const dir=out+'/'+t.id;await mkdir(dir,{recursive:true});let bytes=0;for(const [key,name] of [['color','albedo'],['normal','normal'],['roughness','roughness'],['ao','ao']]){assert.equal(p[key].length,1024*1024*4);const b=png(p[key],1024,1024);await writeFile(dir+'/'+name+'.png',b);bytes+=b.length}report.push({id:t.id,bytes,resolution:1024});console.log(t.id,bytes)}await writeFile(out+'/manifest.json',JSON.stringify({status:'generated; visual review pending',tiles:report},null,2));
