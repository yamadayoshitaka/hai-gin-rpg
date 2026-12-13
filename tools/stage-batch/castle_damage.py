"""Deterministic damage simulation for stage objects."""
from collections import deque
class DamageWorld:
    def __init__(self, objects, materials):
        self.objects={o["id"]:dict(o) for o in objects}
        self.materials=materials
        self.events=[]
        for o in self.objects.values():
            o.setdefault("hp",materials.get(o["material"],{}).get("hp",100))
            o.setdefault("supports",[])
            o.setdefault("destroyed",False)
    def damage(self,id,amount,kind):
        if amount<0:raise ValueError("negative damage")
        o=self.objects[id]
        if o["destroyed"]:return []
        rule=self.materials.get(o["material"],{})
        o["hp"]=max(0,o["hp"]-amount*rule.get("damageMultipliers",{}).get(kind,1))
        events=[]
        queue=deque([id] if o["hp"]==0 else [])
        while queue:
            key=queue.popleft();part=self.objects[key]
            if part["destroyed"]:continue
            part.update(destroyed=True,hp=0,collision=False)
            events.append({"id":key,"event":"destroyed","collision":False})
            for child in self.objects.values():
                supports=child["supports"]
                if supports and not child["destroyed"] and all(self.objects[s]["destroyed"] for s in supports):
                    queue.append(child["id"])
        self.events.extend(events)
        return events
if __name__=="__main__":
    w=DamageWorld([{"id":"pillar","material":"stone"},{"id":"floor","material":"wood","supports":["pillar"]}],{"stone":{"hp":10,"damageMultipliers":{"sword":.1}}})
    assert not w.damage("pillar",10,"sword")
    assert len(w.damage("pillar",100,"sword"))==2
    assert not w.objects["floor"]["collision"]
    assert not w.damage("pillar",100,"sword")
