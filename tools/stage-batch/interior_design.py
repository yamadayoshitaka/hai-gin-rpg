"""Room-specific authored furnishing recipes, dimensions in metres."""
RECIPES={
"living":("floor_wood",["table","bench","chest","rug"]),
"bedroom":("floor_wood",["bed","chest","rug"]),
"kitchen":("stone_floor",["counter","hearth","table"]),
"shop":("floor_wood",["counter","shelf","table"]),
"forge":("stone_floor",["hearth","counter","rack"]),
"library":("floor_wood",["shelf","table","rug"]),
"hall":("stone_floor",["bench","rug","table"]),
"storage":("stone_floor",["chest","shelf"]),
"guest":("floor_wood",["bed","chest","rug"]),
"chapel":("stone_floor",["bench","rug"]),
}
PLANS={"house":[["living","kitchen","bedroom"]],"inn":[["hall","kitchen","storage"],["guest","guest","guest"]],"castle":[["hall","hall","storage"],["bedroom","living","bedroom"],["library","library","hall"]],"manor":[["hall","living","kitchen"],["bedroom","library","bedroom"]],"weapon_shop":[["shop","forge","storage"],["living","bedroom","storage"]],"item_shop":[["shop","storage","kitchen"],["living","bedroom","storage"]],"church":[["chapel"]]}
def furnish(family,floor,unit,g,cube):
    z=float(floor["elevation"]);plans=PLANS[family];roles=plans[min(floor["level"],len(plans)-1)]
    audit=[]
    for i,room in enumerate(floor["rooms"]):
        x,y,w,d=[v*unit for v in room["rect"]];role=roles[i%len(roles)];material,items=RECIPES[role]
        if min(w,d)<2:continue
        def part(name,c,size):return cube(name,(c[0],c[1],z+c[2]),size,g)
        part(material,(x+w/2,y+d/2,.018),(w-.2,d-.2,.025))
        # Keep the west entrance and central aisle clear; furniture occupies east wall bays.
        for j,item in enumerate(items):
            cy=y+d*(j+1)/(len(items)+1);cx=x+w-.65;bay=d/(len(items)+1)
            if item=="rug":
                part("fabric_room_rug",(x+w*.5,cy,.045),(min(w*.55,4),min(bay*.8,3),.025));continue
            if bay<.85 or w<2.5:continue
            sy=min(1.1,bay*.8)
            if item=="bed":
                part("wood_bed_frame",(cx,cy,.25),(1.05,sy,.5));part("fabric_mattress",(cx,cy,.57),(1.0,sy,.14))
            elif item=="table" or item=="bench":
                h=.75 if item=="table" else .48
                part("wood_"+item,(cx,cy,h),(1.0,sy,.12))
                for dx in (-.36,.36):
                    for dy in (-sy*.35,sy*.35):part("wood_"+item+"_leg",(cx+dx,cy+dy,h/2),(.09,.09,h-.12))
            elif item in ("shelf","rack"):
                for dx in (-.4,.4):part("wood_"+item+"_side",(cx+dx,cy,.9),(.08,sy,1.8))
                for k in range(4):part("wood_"+item+"_shelf",(cx,cy,.15+k*.5),(.8,sy,.08))
            elif item=="hearth":
                for dy in (-sy*.4,sy*.4):part("stone_hearth_side",(cx,cy+dy,.55),(.8,.16,1.1))
                part("stone_hearth_lintel",(cx,cy,1.1),(.85,sy,.2))
            else:part("wood_"+item,(cx,cy,.45),(.85,sy,.9))
        audit.append({"room":room["id"],"role":role,"floor":material,"items":items})
    return audit
