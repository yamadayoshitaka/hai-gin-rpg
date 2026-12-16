// Local-space floor support; stair treads are handled by the existing stair collision system.
export function towerDeckSupports(floor,x,z,margin=0){
 const r=Math.hypot(x,z);
 if(r>floor.outerRadius-margin||r<floor.innerRadius+ (floor.innerRadius?margin:0))return false;
 const h=floor.liftOpening;
 if(h&&Math.abs(x-h.x)<h.width/2+margin&&Math.abs(z-h.z)<h.depth/2+margin)return false;
 return true;
}
export function towerGroundAt(towers,x,z,y,{stepHeight=.25,margin=0}={}){
 let best=null;
 for(const t of towers){
 const lx=x-t.x,lz=z-t.z;
 for(const f of t.navigation.floors){
 if(f.y<=y+stepHeight&&towerDeckSupports(f,lx,lz,margin)&&(best===null||f.y>best))best=f.y;
 }
 for(const b of t.navigation.bridges){
 const along=lx*Math.cos(b.angle)+lz*Math.sin(b.angle);
 const across=-lx*Math.sin(b.angle)+lz*Math.cos(b.angle);
 const start=t.navigation.floors[0].outerRadius;
 if(along>=start&&along<=start+b.length+.6&&Math.abs(across)<=1.65-margin&&b.y<=y+stepHeight&&(best===null||b.y>best))best=b.y;
 }
 }
 return best;
}
