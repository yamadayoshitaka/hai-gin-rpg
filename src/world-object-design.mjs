// Design specifications for reusable regional assets; geometry remains subject to QA.
const profiles={
 tower:{exterior:['stone_plinth','buttress','arrow_slit','cornice','parapet','roof'],materials:['stone','wood','metal','roof'],rooms:{'階段室':['spiral_stairs_castle_3f_001','wall_torch_001'],'監視室':['cottage_table_001','cottage_chair_001','wall_torch_001'],'記録室':['cottage_shelf_001','cottage_table_001'],'守護者の間':['stone_column_001','treasure_chest_001']}},
 cave:{exterior:['rock_portal','weathered_rock','gravel_path'],materials:['stone','gravel','soil'],rooms:{'地底湖':[],'水晶室':['wall_torch_001'],'採掘跡':['town_crate_001','cottage_barrel_001']}},
 dungeon:{exterior:['stone_archway_001','stone_column_001','ruined_wall','buttress'],materials:['stone','metal','wood'],rooms:{'兵士詰所':['cottage_bed_001','cottage_table_001'],'保管庫':['town_crate_001','cottage_barrel_001'],'宝物庫':['treasure_chest_001'],'祭壇':['stone_column_001','wall_torch_001']}},
 town:{exterior:['stone_archway_001','street_lamp_001','town_planter_001','fountain_001'],materials:['stone','wood','roof','gravel'],rooms:{}}
};
export function designRegisteredAsset(asset,catalog){
 const p=profiles[asset.kind==='capital'?'town':asset.kind];if(!p)return asset;
 const floors=(asset.interior?.floors??[]).map(f=>({...f,rooms:f.rooms.map(r=>({...r,furniture:(p.rooms[r.name]??[]).filter(id=>catalog[id]),clearance:1.2})),preserveLinks:true,preserveStairOpenings:true}));
 return {...asset,design:{exterior:p.exterior.map(id=>({id,reuse:!!catalog[id]})),materials:p.materials,floors,buildings:asset.interior?.buildings??[],floorHeight:4.8,keepEntry:true,keepFootprint:true,qualityGate:{navigation:true,collision:true,materialCoverage:true,lod:true}},status:'designed_candidate'};
}
