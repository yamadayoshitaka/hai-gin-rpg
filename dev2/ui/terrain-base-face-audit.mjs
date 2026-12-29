// T01 audit only. Do not generate new coastline objects or mutate saved 2D placements.
export function auditTerrainBaseFaces(placements, registry) {
  const items=registry?.items;
  if(!Array.isArray(items)) throw Error('object master unavailable');
  const ids=new Set(items.map(item=>item.id));
  const bases=placements?.basePlacements;
  const grid=placements?.sharedVertexGrid;
  if(!Array.isArray(bases)||bases.length!==800) throw Error('800 terrain bases required');
  if(grid?.width!==41||grid?.height!==21||grid.heightsM?.length!==21||
     grid.heightsM.some(row=>row.length!==41||row.some(h=>!Number.isFinite(h))))
    throw Error('invalid shared terrain grid');
  const baseId=placements.baseDefinitionId;
  if(!ids.has(baseId)) throw Error('terrain base not registered: '+baseId);
  if(placements.continentBaseShape?.appliesTo!=='shared_terrain_geometry')
    throw Error('coastline must be a modifier of layer 1');
  const seen=new Set(),missingSides=[],unregistered=[];
  for(const base of bases){
    const [x,z]=base.geometry?.gridIndex||[];
    if(!Number.isInteger(x)||!Number.isInteger(z)||x<0||x>=40||z<0||z>=20||seen.has(x+','+z))
      throw Error('invalid or duplicate terrain sector: '+base.sectorId);
    seen.add(x+','+z);
    if(base.baseDefinitionId!==baseId) throw Error('unregistered base override: '+base.sectorId);
    for(const face of ['north','east','south','west']){
      const materials=base.faces?.[face]?.materials;
      if(!Array.isArray(materials)) missingSides.push(base.sectorId+':'+face);
      else for(const material of materials) if(!ids.has(material.assetId))
        unregistered.push(base.sectorId+':'+face+':'+material.assetId);
    }
  }
  return {sectors:seen.size,baseId,missingSides,unregistered,
    coastlineSideMeshesVerified:false,
    note:'Face material definitions alone cannot prove coastline wall mesh or collision.'};
}
