// World coordinates in metres; sector-local coordinates are half-open.
export function createSectorTransitions(sectors){
 const byId=new Map(sectors.map(s=>[s.id,s])),byCoord=new Map(sectors.map(s=>[s.x+','+s.z,s]));
 return function transition(id,x,z){
  const s=byId.get(id);if(!s||!Number.isFinite(x)||!Number.isFinite(z))throw Error('invalid sector position');
  const wx=s.x*480+x,wz=s.z*360+z;
  const sx=Math.floor(wx/480),sz=Math.floor(wz/360),next=byCoord.get(sx+','+sz);
  if(!next)return {allowed:false,reason:'outside-land',sectorId:id};
  return {allowed:true,changed:next.id!==id,sectorId:next.id,x:wx-sx*480,z:wz-sz*360,worldX:wx,worldZ:wz};
 };
}
