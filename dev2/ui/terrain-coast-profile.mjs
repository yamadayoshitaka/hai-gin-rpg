// T01/T02 layer-1 shoreline profile, derived exclusively from the existing
// heightfield. No extra mesh asset or unregistered placement is generated.
export function classifyCoastalTerrain(sampleHeight, seaLevel, x, z, {probeM=1, walkableMaxSlopeDeg=40}={}) {
 if(typeof sampleHeight!=='function'||![seaLevel,x,z,probeM,walkableMaxSlopeDeg].every(Number.isFinite)||probeM<=0||walkableMaxSlopeDeg<0||walkableMaxSlopeDeg>90)throw Error('invalid coastline probe');
 const eastX=x+probeM,westX=x-probeM,southZ=z+probeM,northZ=z-probeM;
 if(![eastX,westX,southZ,northZ].every(Number.isFinite)||eastX===x||westX===x||southZ===z||northZ===z)throw Error('invalid coastline probe coordinates');
 const h=sampleHeight(x,z);
 const east=sampleHeight(eastX,z),west=sampleHeight(westX,z);
 const south=sampleHeight(x,southZ),north=sampleHeight(x,northZ);
 if(![h,east,west,south,north].every(Number.isFinite))throw Error('invalid coastline height');
 const diameter=2*probeM;
 if(!Number.isFinite(diameter)||diameter<=0)throw Error('invalid coastline probe diameter');
 const dx=(east-west)/diameter,dz=(south-north)/diameter;
 if(!Number.isFinite(dx)||!Number.isFinite(dz))throw Error('invalid coastline gradient');
 const slopeDeg=Math.atan(Math.hypot(dx,dz))*180/Math.PI;
 const depth=seaLevel-h;
 if(!Number.isFinite(depth))throw Error('invalid coastline water depth');
 const underwater=h<seaLevel;
 return {heightM:h,waterDepthM:Math.max(0,depth),underwater,slopeDeg,
   supportSurface:'terrain_layer_1',walkable:slopeDeg<=walkableMaxSlopeDeg,
   coastlineTransition: [east,west,south,north].some(v=>(v<seaLevel)!==underwater)};
}
