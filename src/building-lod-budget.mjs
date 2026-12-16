export const BUILDING_LOD_BUDGET=Object.freeze({
  0:Object.freeze({triangleRatio:1,byteRatio:1,drawRatio:1,exteriorOnly:false}),
  1:Object.freeze({triangleRatio:.3,byteRatio:.3,drawRatio:.3,exteriorOnly:false}),
  2:Object.freeze({triangleRatio:.1,byteRatio:.1,drawRatio:.1,exteriorOnly:true})
});
export function auditBuildingLOD(base,model,level){
 const budget=BUILDING_LOD_BUDGET[level];
 if(!budget)throw Error('Invalid LOD');
 const ratios={},checks={};
 for(const [metric,limit] of [['triangles',budget.triangleRatio],['bytes',budget.byteRatio],['drawCalls',budget.drawRatio]]){
  ratios[metric]=Number.isFinite(base[metric])&&base[metric]>0&&Number.isFinite(model[metric])&&model[metric]>=0?model[metric]/base[metric]:null;
  checks[metric]=ratios[metric]!==null&&ratios[metric]<=limit;
 }
 return {level,ratios,checks,pass:Object.values(checks).every(Boolean)};
}
