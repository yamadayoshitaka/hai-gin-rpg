// Geometry in metres; origin at footprint centre and base.
export function createMapObjectModel(T,def,lod='near'){
 const g=new T.Group(),d=def.dimensions,w=d.width,h=d.height,z=d.depth;
 const mat=new T.MeshStandardMaterial({color:def.material==='wood'?0x795338:0x8e8a80,roughness:1});
 function box(a,b,c,x,y,q){const m=new T.Mesh(new T.BoxGeometry(a,b,c),mat);m.position.set(x,y,q);g.add(m)}
 const type=def.model.type;
 if(type==='procedural-guardrail'){
 if(def.material==='wood'){for(const x of [-w/2+.12,0,w/2-.12])box(.2,h,z,x,h/2,0);box(w,.18,z,0,h-.15,0);if(lod==='near')box(w,.13,z,0,h*.45,0)}
 else{box(w,h*.85,z,0,h*.425,0);box(w,h*.15,z*1.12,0,h*.925,0)}
 }else if(type==='ramp'){
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute([-w/2,0,-z/2,w/2,0,-z/2,w/2,0,z/2,-w/2,0,z/2,-w/2,h,-z/2,w/2,h,-z/2],3));geo.setIndex([0,1,2,0,2,3,0,4,5,0,5,1,4,3,2,4,2,5,0,3,4,1,5,2]);geo.computeVertexNormals();g.add(new T.Mesh(geo,mat));
 }else if(type==='stairs'){const n=lod==='near'?Math.ceil(h/.2):4;for(let i=0;i<n;i++){const y=h*(i+1)/n;box(w,y,z/n,0,y/2,z/2-z*(i+.5)/n)}}
 else if(type==='signpost'){
 const post=Math.min(.16,w*.2);box(post,h,z*.65,0,h/2,0);
 const n=lod==='near'?(def.model.boards||1):1;
 for(let i=0;i<n;i++){const y=h-.2-i*.28,dir=i%2?-1:1,bh=.22;
 const shape=new T.Shape();shape.moveTo(-w*.43,-bh/2);shape.lineTo(w*.28,-bh/2);shape.lineTo(w*.5,0);shape.lineTo(w*.28,bh/2);shape.lineTo(-w*.43,bh/2);shape.closePath();
 const mesh=new T.Mesh(new T.ExtrudeGeometry(shape,{depth:.055,bevelEnabled:false}),mat);mesh.position.set(0,y,z*.32);mesh.scale.x=dir;g.add(mesh);}
 }else if(type==='milestone'){box(w,h*.85,z,0,h*.425,0);box(w*.85,h*.15,z*.85,0,h*.925,0);}
 else if(type==='step'||type==='cliff')box(w,h,z,0,h/2,0);
 else throw Error('Unknown object model '+type);
 return g;
}
