// Source: tower_twin_complex_001.glb, Actions artifact 17000416710.
// Deck POSITION bounds and circular_tower parent transforms.
export const twinTowerFloors=Object.freeze([0,30].flatMap((x,tower)=>Array.from({length:5},(_,level)=>Object.freeze({id:'twin-'+tower+'-'+level,tower,level,center:[x,level*4.8,0],radius:8.7,enemyCount:10,bossCount:level===4?1:0}))));
