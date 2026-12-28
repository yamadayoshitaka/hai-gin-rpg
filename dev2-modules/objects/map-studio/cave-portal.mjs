// Portal approach: open trench from the south edge to the cave mouth.
export function caveApproach(stage,sector,field){
 const t=stage.terrainIntegration,[cx,cz]=t.portalHostCell;
 const width=t.portalWidthM/stage.cellSizeM;
 if(width!==3||t.portalDirection!=='south')throw Error('unsupported portal contract');
 const end=90,edge=field.vertex(sector.x*120+cx,sector.z*90+end);
 const floor=t.entranceElevationM;
 const grade=Math.atan2(Math.abs(edge-floor),(end-cz-2)*4)*180/Math.PI;
 const cells=[];
 for(let z=cz+2;z<end;z++)for(let x=cx-1;x<=cx+1;x++){
  const y=k=>floor+(edge-floor)*(k-cz-2)/(end-cz-2);
  cells.push({x,z,assetId:'P1_ROAD_GRAVEL_V1',cornerHeightsM:[y(z),y(z),y(z+1),y(z+1)],excavation:true});
 }
 return {cells,gradeDeg:grade,walkable:grade<=15,portal:{x:cx,z:cz+2,elevationM:floor,widthM:12,heightM:8},requiresBoundaryWalls:true};
}
export function auditRoof(stage,sector,field,placements){
 const t=stage.terrainIntegration,[ox,oz]=t.hostInteriorOffsetCells;
 let minimum=Infinity;const violations=[];
 for(const p of placements.filter(p=>p.layer===0)){
  const c=field.cell(sector,ox+p.x,oz+p.z);
  const thickness=Math.min(...c.cornerHeightsM)-t.interiorOriginElevationM-stage.floorElevationM-stage.wallHeightM;
  minimum=Math.min(minimum,thickness);
  if(thickness<t.roofMinThicknessM)violations.push({x:p.x,z:p.z,thickness});
 }
 return {minimum,violations,pass:violations.length===0};
}
