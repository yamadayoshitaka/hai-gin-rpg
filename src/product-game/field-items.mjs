// DEV field item rules. The save is written by the host before combat state commits.
const effects={potion:{stat:'hp',amount:40,max:'maxHp'},ether:{stat:'mp',amount:35,max:'maxMp'}};
export function prepareFieldItem(game,player,id){
 const e=effects[id];if(!e||!game?.inventory||!player?.alive||!Number.isInteger(game.inventory[id])||game.inventory[id]<1)return null;
 if(!Number.isFinite(player[e.stat])||!Number.isFinite(player[e.max])||player[e.stat]>=player[e.max])return null;
 const next=structuredClone(game),value=Math.min(player[e.max],player[e.stat]+e.amount);next.inventory[id]--;
 return {next,stat:e.stat,value};
}
export function canUseFieldItem(game,player,id){return !!prepareFieldItem(game,player,id);}
