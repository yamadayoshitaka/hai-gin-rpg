import {mkdirSync,writeFileSync,readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {SWORD_DESIGNS,ARMOR_DESIGNS,ARMOR_SLOTS,FIT_PROFILES,MOUNT_CONTRACT,ARMOR_ORNAMENTS} from '../src/equipment-studio-design.mjs';
import {WEAPONS,OUTFITS} from '../src/equipment-studio-catalog.mjs';
const PI=Math.PI,TAU=2*PI,dir='assets/equipment-studio',report={version:'7.7.6-ornament-1',units:{weapon:'m',armor:'normalized anatomical segment'},mounts:MOUNT_CONTRACT,assets:[]};
mkdirSync(dir,{recursive:true});
const rgb=h=>[16,8,0].map(s=>{const n=((h>>s)&255)/255;return n<=.04045?n/12.92:((n+.055)/1.055)**2.4}).concat(1);
const mat=(name,color,metallicFactor,roughnessFactor)=>({name,pbrMetallicRoughness:{baseColorFactor:rgb(color),metallicFactor,roughnessFactor}});
const palette=(metal,trim,leather,soft=false)=>[mat('forged_plate',metal,soft?.04:.86,soft?.82:.32),mat('polished_edge',trim,.83,.25),mat('leather',leather,.03,.78),mat('dark_recess',0x33363b,.55,.48),mat('textile',leather,.0,.91),mat('rivet',trim,.78,.35)];
const part=(name,mat,p=[],idx=[])=>({name,mat,p,idx});
const add=(m,x,y,z)=>{m.p.push(x,y,z);return m.p.length/3-1};
const quad=(m,a,b,c,d)=>m.idx.push(a,b,c,a,c,d);
function loft(name,rows,material,n=24,arc=PI,thickness=.025,ridge=0,center=0,shape=0){
 const m=part(name,material),w=n+1,R=rows.length;for(let side=0;side<2;side++)for(const [y,rx,rz,drop=0] of rows)for(let i=0;i<=n;i++){
  const a=center-arc+2*arc*i/n,front=Math.max(0,Math.cos(a-center)),r=side?thickness:0;
  const sx=Math.sin(a),cz=Math.cos(a),fac=shape?1+shape*Math.sin(2*a)**2:1;
  add(m,(rx-r)*sx*fac,y+drop*Math.cos(2*(a-center)),(rz-r)*cz*fac+(side?0:ridge)*front**8*Math.sign(cz||1));
 }
 const off=R*w;for(let side=0;side<2;side++)for(let j=0;j<R-1;j++)for(let i=0;i<n;i++){const a=side*off+j*w+i,b=a+1,c=a+w,d=c+1;if(side)quad(m,a,b,d,c);else quad(m,a,c,d,b)}
 for(let i=0;i<n;i++){quad(m,i,i+1,off+i+1,off+i);const a=(R-1)*w+i;quad(m,a,off+a,off+a+1,a+1)}
 for(let j=0;j<R-1;j++){const a=j*w,b=a+w;quad(m,a,off+a,off+b,b);const c=a+n,d=b+n;quad(m,c,d,off+d,off+c)}
 return m;
}
function tube(name,points,r,material,n=12){
 const m=part(name,material);for(let j=0;j<points.length;j++){const a=points[j],b=points[Math.max(0,j-1)],c=points[Math.min(points.length-1,j+1)],d=c.map((v,k)=>v-b[k]),l=Math.hypot(...d)||1,t=d.map(v=>v/l),ref=Math.abs(t[1])>.9?[1,0,0]:[0,1,0];let u=[t[1]*ref[2]-t[2]*ref[1],t[2]*ref[0]-t[0]*ref[2],t[0]*ref[1]-t[1]*ref[0]],ul=Math.hypot(...u)||1;u=u.map(v=>v/ul);const v=[t[1]*u[2]-t[2]*u[1],t[2]*u[0]-t[0]*u[2],t[0]*u[1]-t[1]*u[0]];for(let i=0;i<n;i++){const q=TAU*i/n;add(m,...a.map((x,k)=>x+r*(u[k]*Math.cos(q)+v[k]*Math.sin(q))))}}
 for(let j=0;j<points.length-1;j++)for(let i=0;i<n;i++){const a=j*n+i,b=j*n+(i+1)%n;quad(m,a,b,b+n,a+n)}const a=add(m,...points[0]),b=add(m,...points.at(-1)),last=(points.length-1)*n;for(let i=0;i<n;i++){m.idx.push(a,(i+1)%n,i,b,last+i,last+(i+1)%n)}return m;
}
function lathe(name,rows,material,n=24){const m=part(name,material);for(const [y,x,z] of rows)for(let i=0;i<n;i++){const a=TAU*i/n;add(m,x*Math.cos(a),y,z*Math.sin(a))}for(let j=0;j<rows.length-1;j++)for(let i=0;i<n;i++){let a=j*n+i,b=j*n+(i+1)%n;quad(m,a,b,b+n,a+n)}const a=add(m,0,rows[0][0],0),b=add(m,0,rows.at(-1)[0],0),last=(rows.length-1)*n;for(let i=0;i<n;i++)m.idx.push(a,(i+1)%n,i,b,last+i,last+(i+1)%n);return m}
function rim(name,row,arc,center,material=1,r=.012){const [y,x,z,d=0]=row;return tube(name,Array.from({length:33},(_,i)=>{const a=center-arc+2*arc*i/32;return [x*Math.sin(a),y+d*Math.cos(2*(a-center)),z*Math.cos(a)]}),r,material,8)}
function badge(name,x,y,z,r,material=5,n=12){return tube(name,Array.from({length:n+1},(_,i)=>[x+r*Math.cos(TAU*i/n),y+r*Math.sin(TAU*i/n),z]),r*.25,material,8)}
function blade(d,L){const m=part('blade_forged_core',0),xy=d.form==='diamond'?[[1,0],[0,1],[-1,0],[0,-1]]:d.form==='hex'?[[1,0],[.48,1],[-.48,1],[-1,0],[-.48,-1],[.48,-1]]:Array.from({length:12},(_,i)=>[Math.cos(TAU*i/12),Math.sin(TAU*i/12)]),n=xy.length;
 // Separate hard facet strips; one surface per facet, not a paper plane.
 for(let i=0;i<n;i++){const start=m.p.length/3;for(const [u,w,t] of d.stations)for(const k of [i,(i+1)%n])add(m,xy[k][0]*w/1000,.075+u*L,xy[k][1]*t/1000);for(let j=0;j<d.stations.length-1;j++){const a=start+j*2;quad(m,a,a+2,a+3,a+1)}}
 for(const end of [0,d.stations.length-1]){const [u,w,t]=d.stations[end],y=.075+u*L,center=add(m,0,y,0),start=m.p.length/3;for(const [x,z] of xy)add(m,x*w/1000,y,z*t/1000);for(let i=0;i<n;i++)m.idx.push(center,start+(end?(i+1)%n:i),start+(end?i:(i+1)%n))}
 return m;
}
const guardPaths={straight:[[0,.058],[.04,.058],[.085,.058]],block:[[0,.058],[.05,.060],[.10,.068]],swept:[[0,.058],[.046,.067],[.085,.094],[.098,.115]],wing:[[0,.058],[.041,.050],[.081,.074],[.12,.119]],basket:[[0,.058],[.055,.067],[.078,.085],[.052,.014],[.022,-.045]],hooked:[[0,.058],[.055,.077],[.082,.10],[.088,.075]],cross:[[0,.058],[.048,.059],[.085,.066],[.111,.093]]};
function swordParts(id,d,w){const [length,width,depth,guard]=w.shape,L=.715*length,parts=[blade(d,L)];
 for(const s of [-1,1]){
  parts.push(tube('crossguard_'+s,guardPaths[d.guard].map(([x,y])=>[s*x*guard,y,0]),.008+depth*.0015,1,16));
  if(d.ornament>=2)parts.push(tube('crossguard_inlay_'+s,guardPaths[d.guard].slice(0,3).map(([x,y])=>[s*x*guard,y,.008]),.0018,5,8));
 }
 const grip=d.gripMm/1000,base=.055-grip;
 parts.push(lathe('grip_leather',[[.055,.0135,.0135],[.025,.015,.014],[base+.025,.0145,.014],[base,.0125,.0125]],2,32));
 for(let j=0;j<Math.round(grip/.012);j++){const y=.046-j*.012;parts.push(tube('grip_wrap_'+j,Array.from({length:25},(_,i)=>[.015*Math.cos(TAU*i/24),y-.004*i/24,.0145*Math.sin(TAU*i/24)]),.0011,3,6))}
 const pr=d.pommel==='disk'?.027:d.pommel==='pear'?.022:.025,n=d.pommel==='hex'?6:d.pommel==='octagon'?8:32;
 parts.push(lathe('pommel_'+d.pommel,[[base,.012,.012],[base-.008,pr*.85,pr*.75],[base-.026,pr,pr*.78],[base-.043,pr*.57,pr*.52],[base-.048,.004,.004]],1,n));
 if(d.pommel==='ring'||d.pommel==='gem'){parts.push(badge('pommel_emblem_front',0,base-.024,pr*.79,pr*.52,5,16));parts.push(badge('pommel_emblem_back',0,base-.024,-pr*.79,pr*.52,5,16))}
 for(const side of [-1,1])for(let f=0;f<d.fuller;f++){const offset=(f-(d.fuller-1)/2)*.009;parts.push(tube('blade_fuller_inlay_'+side+'_'+f,d.stations.filter(([u])=>u<.9).map(([u,ww,t])=>[offset,.075+Math.max(.10,u)*L,side*t/1000*.96]),.001,3,8))}
 if(d.ornament>=3)for(const side of [-1,1])parts.push(badge('ricasso_seal_'+side,0,.12,side*.008,.008,1,12));
 return parts;
}
function scabbardParts(d,w){const L=.83*w.shape[0],width=Math.max(...d.stations.map(x=>x[1]))/1000+.007,thick=Math.max(...d.stations.map(x=>x[2]))/1000+.008,rows=[[.04,width,thick],[.015,width,thick],[-L*.25,width*.99,thick],[-L*.62,width*.87,thick*.92],[.04-L*.92,width*.51,thick*.72],[.04-L,.006,.005]];
 return [loft('scabbard_leather_shell',rows,2,40,PI,.003),loft('scabbard_throat',[rows[0],[.005,width+.002,thick+.002],[-.035,width+.001,thick+.001]],1,40,PI,.0015),loft('scabbard_chape',[rows.at(-3),rows.at(-2),rows.at(-1)],1,32,PI,.002),loft('scabbard_hanger',[[-L*.18,width+.003,thick+.002],[-L*.22,width+.003,thick+.002]],3,32,PI,.002)];
}
function profile(slot,u){const p=FIT_PROFILES[slot];let j=1;while(j<p.length-1&&u>p[j][0])j++;const a=p[j-1],b=p[j],t=Math.max(0,Math.min(1,(u-a[0])/(b[0]-a[0])));return [a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t]}
function rows(slot,a,b,extra=0,n=9,drop=0){return Array.from({length:n},(_,i)=>{const u=a+(b-a)*i/(n-1),[x,z]=profile(slot,u);return [-u,x+extra,z+extra,drop*Math.sin(PI*i/(n-1))]})}
function armorParts(slot,d){const parts=[],soft=d.construction==='leather',t=d.thickness,metal=soft?2:0,cut=d.shell,arc=d.arc;
 const shell=(name,a,b,ar=arc,center=0,extra=t,rr=d.ridge,shape=0,material=metal)=>{const rs=rows(slot,a,b,extra,11,slot==='chest'?-.018:0);parts.push(loft(name,rs,material,40,ar,t*.55,rr,center,shape),rim(name+'_rim_proximal',rs[0],ar,center,1,t*.13),rim(name+'_rim_distal',rs.at(-1),ar,center,1,t*.13))};
 parts.push(loft(slot+'_liner',rows(slot,.01,.99,.006),2,32,PI,.018));
 if(slot==='chest'){
  shell('breastplate_front',cut[0],cut[1],arc,0,t,d.ridge);shell('backplate',cut[0]+.03,cut[1],PI-arc,PI,t*.75,0);
  const n=d.lames;for(let i=0;i<n;i++){const a=.59+i*.29/n,b=Math.min(.97,a+.32/n);shell('abdominal_lame_'+i,a,b,arc*.84,0,t+.018*(n-i),d.ridge*.4)}
  const [rx,rz]=profile(slot,.38),z=rz+t+d.ridge+.022;
  if(d.badge!=='none'){const pts=d.badge==='cross'?[[0,-.28],[0,-.49],[0,-.38],[-.12,-.38],[.12,-.38]]:d.badge==='tower'?[[-.1,-.48],[-.1,-.30],[-.04,-.30],[-.04,-.25],[.04,-.25],[.04,-.30],[.1,-.30],[.1,-.48],[-.1,-.48]]:d.badge==='crystal'?[[0,-.22],[.13,-.37],[0,-.52],[-.13,-.37],[0,-.22]]:d.badge==='wing'?[[-.22,-.30],[-.12,-.40],[0,-.46],[.12,-.40],[.22,-.30],[.08,-.36],[0,-.40],[-.08,-.36],[-.22,-.30]]:d.badge==='crown'?[[-.18,-.42],[-.20,-.27],[-.08,-.37],[0,-.24],[.08,-.37],[.20,-.27],[.18,-.42],[-.18,-.42]]:[[-.15,-.38],[.15,-.38]];parts.push(tube('heraldry_'+d.badge,pts.map(([x,y])=>[x,y,z]),.013,1,10));if(d.badge==='sun')parts.push(badge('sun_disk',0,-.38,z,.12,1,24))}
 }else if(slot==='waist'){shell('waist_corset',.08,.83,PI,0,t*.7,0);parts.push(loft('leather_belt',rows(slot,.19,.31,t+.015),2,40,PI,.025),badge('belt_buckle',0,-.25,profile(slot,.25)[1]+t+.03,.08,1));for(let j=0;j<Math.min(4,d.lames);j++)shell('hip_lame_'+j,.38+j*.12,.55+j*.12,.53,(-1)**j*.95,t+.03,0);
 }else if(slot==='shoulder'){const type=d.shoulder,shape=type==='square'?.12:0,limit=type==='pad'?.52:type==='point'?.68:.79;const ar=type==='pad'?1.7:2.35;shell('pauldron_'+type,.02,limit,ar,0,t+.035,type==='point'?.12:d.ridge,shape);for(let i=1;i<d.lames;i++){const a=.39+i*.45/d.lames,b=Math.min(.98,a+.48/d.lames);shell('shoulder_lame_'+i,a,b,ar*.88,0,t+.022*(d.lames-i),d.ridge*.3,shape)}if(type==='wing'||type==='point'){shell('pauldron_flange_l',.14,.47,.42,-1.0,t+.075,.045);shell('pauldron_flange_r',.14,.47,.42,1.0,t+.075,.045)}
 }else if(slot==='boot'){const n=d.boot==='soft'?1:d.boot==='heavy'?4:3;for(let i=0;i<n;i++)shell('sabaton_'+d.boot+'_'+i,.07+i*.83/n,.10+(i+1)*.83/n,2.05,0,t+.01*(n-i),d.boot==='pointed'?.09:.035);parts.push(loft('sole_reinforcement',rows(slot,.82,.99,t*.35),2,32,PI,.025));
 }else{const ar=slot==='thigh'?1.58:slot==='gauntlet'?1.65:2.05;shell(slot+'_main',.04,soft?.77:.88,ar,0,t,d.ridge);for(let i=0;i<Math.min(3,d.lames);i++){const a=.66+i*.25/Math.min(3,d.lames);shell(slot+'_joint_lame_'+i,a,Math.min(.99,a+.15),ar*.91,0,t+.014,d.ridge*.3)}
 if(slot==='thigh'&&d.skirt!=='short'){const end=d.skirt==='long'?1.15:.86;parts.push(loft('split_skirt_'+d.skirt,[[-.03,.99,1.06],[-.35,1.02,1.12],[-end,.80,.93]],d.skirt==='plate'?metal:4,24,.48,.025,0),rim('skirt_hem',[-end,.80,.93],.48,0,1,.012))}
 }
 for(let j=0;j<d.rivets;j++){const u=.16+.58*(j%Math.ceil(d.rivets/2))/Math.max(1,Math.ceil(d.rivets/2)-1),[rx,rz]=profile(slot,u),sign=j%2?1:-1,x=sign*(rx+t)*.50,z=(rz+t)*.866+d.ridge*.22;parts.push(badge('rivet_'+j,x,-u,z,.014,5,8))}
 return parts;
}
// Decorative pieces are merged into at most three material batches per slot.
function ornamentParts(slot,d,o){
 const level=o.level, t=d.thickness, ridge=d.ridge, pieces=[], rr=.008+level*.0015;
 const point=(u,a,extra=0)=>{const [rx,rz]=profile(slot,u),front=Math.max(0,Math.cos(a));return [(rx+t+extra)*Math.sin(a),-u,(rz+t+extra)*Math.cos(a)+ridge*front**8]};
 const line=(name,coords,mat=1,r=rr)=>pieces.push(tube('ornament_'+name,coords.map(([u,a,x=0])=>point(u,a,.018+x)),r,mat,6));
 const lo=slot==='chest'?Math.max(.18,d.shell[0]+.03):.22,hi=slot==='chest'?Math.min(.64,d.shell[1]-.04):slot==='shoulder'?.43:.61;
 for(const sign of [-1,1]){
  line('rolled_fillet_'+sign,Array.from({length:13},(_,i)=>{const u=lo+(hi-lo)*i/12;return [u,sign*(.48+.18*Math.sin(PI*i/12))]}));
  for(let j=0;j<level;j++){const u=lo+(hi-lo)*(.25+.5*j/Math.max(1,level-1));line('leaf_relief_'+sign+'_'+j,[[u-.035,sign*.48],[u-.014,sign*.31],[u+.027,sign*.42]],1,rr*.70)}
  if(slot==='waist'||slot==='boot'||slot==='bracer'){const u=.31;line('buckle_'+sign,[[u-.045,sign*.52],[u-.045,sign*.73],[u+.045,sign*.73],[u+.045,sign*.52],[u-.045,sign*.52]],1,rr);line('buckle_pin_'+sign,[[u,sign*.52],[u,sign*.73]],1,rr*.7)}
 }
 const motifs={leaf:[[-.12,0],[0,-.07],[.12,0],[0,.07],[-.12,0]],bar:[[-.14,-.025],[.14,-.025],[.14,.025],[-.14,.025],[-.14,-.025]],tower:[[-.13,.07],[-.13,-.06],[-.07,-.06],[-.07,-.10],[.07,-.10],[.07,-.06],[.13,-.06],[.13,.07],[-.13,.07]],cross:[[0,-.10],[0,.10],[0,0],[-.13,0],[.13,0]],crown:[[-.17,.06],[-.17,-.07],[-.08,-.01],[0,-.10],[.08,-.01],[.17,-.07],[.17,.06],[-.17,.06]],wing:[[-.2,-.07],[-.10,.02],[0,.08],[.10,.02],[.2,-.07],[.08,-.015],[0,.04],[-.08,-.015],[-.2,-.07]],crystal:[[0,-.11],[.14,0],[0,.11],[-.14,0],[0,-.11]],sun:Array.from({length:17},(_,i)=>[.13*Math.cos(TAU*i/16),.085*Math.sin(TAU*i/16)])};
 if(['chest','waist','shoulder','greave'].includes(slot)){const mid=(lo+hi)/2,scale=slot==='chest'?1:.70;line('crest_'+o.motif,motifs[o.motif].map(([a,u])=>[mid+u*scale,a*scale,.012]),1,rr);if(level>=2)line('crest_frame',Array.from({length:25},(_,i)=>[mid+.10*scale*Math.sin(TAU*i/24),.23*scale*Math.cos(TAU*i/24),.006]),1,rr*.65)}
 if(slot==='waist'){const a=.36,b=.53,[x,z]=profile(slot,a);pieces.push(loft('ornament_belt_keeper',rows(slot,a,b,t+.023,7),2,16,.20,.014,0,.85));line('keeper_rim',[[a,.65],[a,1.05],[b,1.05],[b,.65],[a,.65]],1,rr*.8)}
 if(slot==='thigh'&&level>1){for(const sign of [-1,1])line('skirt_stitch_'+sign,[[.36,sign*.25],[.47,sign*.25],[.58,sign*.25],[.69,sign*.25]],1,rr*.60)}
 if(slot==='gauntlet')line('knuckle_crest',[[.56,-.35],[.51,-.18],[.56,0],[.51,.18],[.56,.35]],1,rr*.75);
 const groups=new Map();for(const p of pieces){let b=groups.get(p.mat);if(!b){b=part('ornament_batch_'+p.mat,p.mat);groups.set(p.mat,b)}const base=b.p.length/3;b.p.push(...p.p);b.idx.push(...p.idx.map(i=>i+base))}
 return [...groups.values()];
}
function normals(m){const n=new Float32Array(m.p.length);for(let i=0;i<m.idx.length;i+=3){const [a,b,c]=m.idx.slice(i,i+3).map(x=>x*3),u=[0,1,2].map(k=>m.p[b+k]-m.p[a+k]),v=[0,1,2].map(k=>m.p[c+k]-m.p[a+k]),q=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];for(const j of [a,b,c])for(let k=0;k<3;k++)n[j+k]+=q[k]}for(let i=0;i<n.length;i+=3){const l=Math.hypot(n[i],n[i+1],n[i+2]);if(l>1e-12){for(let k=0;k<3;k++)n[i+k]/=l}else n[i+1]=1}return n}
function glb(parts,materials,design){let buffers=[],views=[],accessors=[],meshes=[],nodes=[],offset=0;
 const push=(arr,type,ct,target)=>{const b=Buffer.from(arr.buffer,arr.byteOffset,arr.byteLength),pad=(4-offset%4)%4;if(pad){buffers.push(Buffer.alloc(pad));offset+=pad}const view=views.length;views.push({buffer:0,byteOffset:offset,byteLength:b.length,target});buffers.push(b);offset+=b.length;const k=type==='SCALAR'?1:3,min=Array(k).fill(Infinity),max=Array(k).fill(-Infinity);for(let i=0;i<arr.length;i++){min[i%k]=Math.min(min[i%k],arr[i]);max[i%k]=Math.max(max[i%k],arr[i])}const id=accessors.length;accessors.push({bufferView:view,componentType:ct,count:arr.length/k,type,min,max});return id};
 for(const m of parts){if(!m.p.every(Number.isFinite)||!m.idx.every(i=>Number.isInteger(i)&&i>=0&&i<m.p.length/3))throw Error('invalid mesh '+m.name);const position=push(new Float32Array(m.p),'VEC3',5126,34962),normal=push(normals(m),'VEC3',5126,34962),index=push(new Uint16Array(m.idx),'SCALAR',5123,34963);meshes.push({name:m.name,primitives:[{attributes:{POSITION:position,NORMAL:normal},indices:index,material:m.mat}]});nodes.push({name:m.name,mesh:meshes.length-1})}
 if(offset%4)buffers.push(Buffer.alloc(4-offset%4));const bin=Buffer.concat(buffers),j={asset:{version:'2.0',generator:'Hai Gin authored equipment design v7.7.4'},extras:design,scene:0,scenes:[{nodes:nodes.map((_,i)=>i)}],nodes,meshes,materials,buffers:[{byteLength:bin.length}],bufferViews:views,accessors};let json=Buffer.from(JSON.stringify(j));json=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)]);const out=Buffer.alloc(28+json.length+bin.length);out.write('glTF');out.writeUInt32LE(2,4);out.writeUInt32LE(out.length,8);out.writeUInt32LE(json.length,12);out.write('JSON',16);json.copy(out,20);out.writeUInt32LE(bin.length,20+json.length);out.writeUInt32LE(0x004e4942,24+json.length);bin.copy(out,28+json.length);return out;
}
function write(id,parts,materials,design){const data=glb(parts,materials,design);writeFileSync(dir+'/'+id+'.glb',data);report.assets.push({id,parts:parts.length,triangles:parts.reduce((a,m)=>a+m.idx.length/3,0),bytes:data.length,sha256:createHash('sha256').update(data).digest('hex')});}
for(const [id,d] of Object.entries(SWORD_DESIGNS)){const w=WEAPONS[id],colors=palette(w.shape[4],w.shape[5],w.shape[6]);write(id,swordParts(id,d,w),colors,{id,kind:'sword',design:d,bladeTip:.075+.715*w.shape[0],stats:{attack:w.attack,magic:w.magic,element:w.element,weight:w.weight}});write(id+'_scabbard',scabbardParts(d,w),colors,{id,kind:'scabbard',design:d})}
for(const [id,d] of Object.entries(ARMOR_DESIGNS)){const a=OUTFITS[id],colors=palette(a.style[1],a.style[2],a.style[0]==='leather'?a.style[1]:0x342d28,d.construction==='leather');for(const slot of ARMOR_SLOTS)write(id+'_'+slot,[...armorParts(slot,d),...ornamentParts(slot,d,ARMOR_ORNAMENTS[id])],colors,{id,slot,kind:'armor',ornaments:ARMOR_ORNAMENTS[id],design:d,mount:MOUNT_CONTRACT[slot],stats:{defense:a.defense,magicDefense:a.magicDefense,resist:a.resist,weight:a.weight}})}
// Legacy ornament layers: leave original armor GLBs byte-for-byte intact.
for(const id of ['plate','leather']){const o=ARMOR_ORNAMENTS[id],d={construction:id==='leather'?'leather':'plate',thickness:id==='leather'?.025:.035,ridge:0,shell:[.10,.90]},colors=palette(id==='leather'?0x68432c:0x81858a,o.metal,o.cloth);for(const slot of ARMOR_SLOTS)write(id+'_ornament_'+slot,ornamentParts(slot,d,o),colors,{id,slot,kind:'ornament',ornaments:o,mount:MOUNT_CONTRACT[slot]})}
for(const id of ['steel_sword','training_sword','chest','waist','shoulder','bracer','thigh','greave','boot','scabbard','gauntlet']){const b=readFileSync(dir+'/'+id+'.glb');report.assets.push({id,legacy:true,bytes:b.length,sha256:createHash('sha256').update(b).digest('hex')})}
writeFileSync(dir+'/design-v774-manifest.json',JSON.stringify(report,null,2));console.log('Generated',report.assets.filter(x=>!x.legacy).length,'authored GLBs; retained',report.assets.filter(x=>x.legacy).length,'original GLBs');
