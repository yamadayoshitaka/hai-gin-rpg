export function cavePlacements(stage,assets){
 const {width,height}=stage,walk=new Set(),key=(x,z)=>z*width+x;
 const mark=(x,z)=>{if(x>=0&&z>=0&&x<width&&z<height)walk.add(key(x,z))};
 for(const r of stage.rooms)for(let z=r.z;z<r.z+r.h;z++)for(let x=r.x;x<r.x+r.w;x++)mark(x,z);
 for(const c of stage.corridors){const [a,b]=c.from,[u,v]=c.to,n=Math.max(Math.abs(u-a),Math.abs(v-b),1);for(let k=0;k<=n;k++){const x=Math.round(a+(u-a)*k/n),z=Math.round(b+(v-b)*k/n);for(let dz=-1;dz<=1;dz++)for(let dx=-1;dx<=1;dx++)mark(x+dx,z+dz)}}
 const p=[];for(const i of walk){const x=i%width,z=Math.floor(i/width);p.push({assetId:stage.floorTileId,x,z,height:stage.floorElevationM,rotation:0,layer:0,scale:[1,1,1]})}
 const walls=new Set();for(const i of walk){const x=i%width,z=Math.floor(i/width);for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){const a=x+dx,b=z+dz;if(a>=0&&a<width&&b>=0&&b<height&&!walk.has(key(a,b)))walls.add(key(a,b))}}
 for(const i of walls)p.push({assetId:stage.wallTileId,x:i%width,z:Math.floor(i/width),height:stage.floorElevationM,rotation:0,layer:1,scale:[1,1,1],wallHeightM:stage.wallHeightM});
 if(p.some(q=>!assets.has(q.assetId)))throw Error('unregistered cave asset');
 return p;
}
