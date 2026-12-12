"""Grid occupancy is independent from walkability and visual geometry."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Placement:
    id: str
    x: int
    z: int
    width: int
    depth: int
    rotation: int=0
    def cells(self):
        if self.rotation not in (0,90,180,270) or min(self.width,self.depth)<1:
            raise ValueError("invalid footprint")
        w,d=(self.depth,self.width) if self.rotation in (90,270) else (self.width,self.depth)
        return {(self.x+i,self.z+j) for i in range(w) for j in range(d)}
def validate(placements,width,depth):
    occupied={}
    for p in placements:
        for cell in p.cells():
            x,z=cell
            if not (0<=x<width and 0<=z<depth): raise ValueError(f"{p.id}: out of bounds {cell}")
            if cell in occupied: raise ValueError(f"{p.id}: overlaps {occupied[cell]} at {cell}")
            occupied[cell]=p.id
    return occupied
def damage_state(hp,max_hp):
    if max_hp<=0: raise ValueError("max_hp must be positive")
    ratio=max(0,min(1,hp/max_hp))
    return "broken" if ratio==0 else "critical" if ratio<=.3 else "damaged" if ratio<=.75 else "intact"
def transition(hp,max_hp,damage):
    if damage<0: raise ValueError("negative damage")
    new=max(0,min(max_hp,hp)-damage)
    old_state,new_state=damage_state(hp,max_hp),damage_state(new,max_hp)
    return {"hp":new,"state":new_state,"changed":old_state!=new_state,"refresh_collision_and_navigation":old_state!=new_state}
