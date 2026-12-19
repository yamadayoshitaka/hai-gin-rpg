// Pure mesh data for the overview; never generates full-scale facility meshes.
export function buildWorldOverviewTerrain(terrain,{stride=1,verticalScale=1}={}){
 const g=terrain.grid;
 if(!Number.isInteger(stride)||stride<1||!Number.isFinite(verticalScale)||verticalScale<=0)throw Error('Invalid overview settings');
 if(g.heightUnit!=='decimeter'||g.columns<2||g.rows<2||!Number.isFinite(g.stepX)||!Number.isFinite(g.stepZ)||g.stepX<=0||g.stepZ<=0)throw Error('Invalid terrain grid');
 const axis=n=>{const a=[];for(let i=0;i<n-1;i+=stride)a.push(i);a.push(n-1);return a;};
 const xs=axis(g.columns),zs=axis(g.rows),positions=new Float32Array(xs.length*zs.length*3),indices=new Uint32Array((xs.length-1)*(zs.length-1)*6);
 let p=0,k=0;
 for(const z of zs)for(const x of xs){const h=g.heightRows[z]?.[x];if(!Number.isFinite(h))throw Error('Invalid terrain height');positions[p++]=g.origin[0]+x*g.stepX;positions[p++]=h/10*verticalScale;positions[p++]=g.origin[1]+z*g.stepZ;}
 for(let z=0;z<zs.length-1;z++)for(let x=0;x<xs.length-1;x++){const a=z*xs.length+x,b=a+1,c=a+xs.length,d=c+1;indices[k++]=a;indices[k++]=c;indices[k++]=b;indices[k++]=b;indices[k++]=c;indices[k++]=d;}
 return {positions,indices,triangleCount:indices.length/3,columns:xs.length,rows:zs.length};
}
