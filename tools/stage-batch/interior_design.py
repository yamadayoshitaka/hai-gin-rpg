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
    z=float(floor["elevation"]);plans=PLANS[family];roles=plans[max(0,min(floor["level"],len(plans)-1))]
    audit=[]
    for i,room in enumerate(floor["rooms"]):
        x,y,w,d=[v*unit for v in room["rect"]];role=roles[i%len(roles)];material,items=RECIPES[role]
        if min(w,d)<2:continue
        def part(name,c,size):return cube(name,(c[0],c[1],z+c[2]),size,g)
        part(material,(x+w/2,y+d/2,.018),(w-.2,d-.2,.025))
        # Keep the entrance and central aisle clear; details share a damage assembly.
        for j,item in enumerate(items):
            cy=y+d*(j+1)/(len(items)+1);cx=x+w-.65;bay=d/(len(items)+1)
            key=f"furnish_{floor['level']}_{room['id']}_{j}"
            def piece(name,c,size,detail=False,independent=False):
                ob=part(name,c,size)
                if ob is not None:
                    ob["damageable"]=True
                    if not independent:ob["damage_group"]=key;ob["furniture_assembly"]=key
                    if detail:ob["visual_detail"]=2
                return ob
            if item=="rug":
                rw,rd=min(w*.55,4),min(bay*.8,3)
                piece("fabric_room_rug",(x+w*.5,cy,.045),(rw,rd,.025))
                for side in (-1,1):
                    piece("fabric_rug_border",(x+w*.5+side*(rw/2-.045),cy,.060),(.06,rd,.008),True)
                for side in (-1,1):piece("fabric_rug_end_border",(x+w*.5,cy+side*(rd/2-.045),.060),(rw,.06,.008),True)
                continue
            if bay<.85 or w<2.5:continue
            sy=min(1.1,bay*.8)
            if item=="bed":
                piece("wood_bed_frame",(cx,cy,.29),(1.05,sy,.32))
                for dx in (-.42,.42):
                    for dy in (-sy*.40,sy*.40):piece("wood_bed_leg",(cx+dx,cy+dy,.13),(.11,.11,.26))
                piece("fabric_mattress",(cx,cy,.52),(1.0,sy,.18))
                piece("wood_bed_headboard",(cx+.48,cy,.62),(.09,sy,.82))
                piece("wood_bed_headboard_cap",(cx+.48,cy,1.04),(.13,sy+.04,.07),True)
                piece("fabric_pillow",(cx+.32,cy,.66),(.28,sy*.72,.10))
                piece("fabric_bed_cover",(cx-.14,cy,.625),(.62,sy*.94,.035))
                piece("fabric_bed_cover_hem",(cx-.43,cy,.65),(.035,sy*.92,.018),True)
            elif item in ("table","bench","counter"):
                h=.75 if item=="table" else .48 if item=="bench" else 1.02
                piece("wood_"+item+"_top",(cx,cy,h),(1.0,sy,.12))
                for dx in (-.36,.36):
                    for dy in (-sy*.35,sy*.35):piece("wood_"+item+"_leg",(cx+dx,cy+dy,(h-.06)/2),(.09,.09,h-.06))
                for dx in (-.40,.40):piece("wood_"+item+"_apron",(cx+dx,cy,h-.12),(.07,sy*.80,.14))
                for dy in (-sy*.38,sy*.38):piece("wood_"+item+"_apron",(cx,cy+dy,h-.12),(.78,.065,.14))
                if item=="counter":
                    piece("wood_counter_front",(cx-.43,cy,.52),(.085,sy*.93,.85))
                    for dy in (-sy*.28,sy*.28):piece("wood_counter_panel",(cx-.49,cy+dy,.54),(.035,sy*.34,.54),True)
                if item=="table":
                    piece("paper_document",(cx+.16,cy,h+.071),(.24,.20,.014),True,True)
                    piece("wood_book_cover",(cx-.19,cy,h+.09),(.22,.16,.045),True,True)
                    piece("paper_book_edge",(cx-.19,cy-.075,h+.09),(.19,.015,.028),True,True)
            elif item in ("shelf","rack"):
                for dx in (-.40,.40):piece("wood_"+item+"_side",(cx+dx,cy,.9),(.08,sy,1.8))
                piece("wood_"+item+"_back",(cx+.38,cy,.9),(.06,sy,1.8))
                for k in range(4):piece("wood_"+item+"_shelf",(cx,cy,.15+k*.5),(.8,sy,.08))
                for k in range(3):
                    for n in range(3):
                        yy=cy+(n-1)*sy*.25
                        if item=="rack":
                            piece("metal_weapon_display",(cx-.12,yy,.52+k*.50),(.045,.05,.32),True,True)
                        else:
                            piece("wood_book_spine",(cx-.20,yy,.34+k*.50),(.18,sy*.19,.28),True,True)
                            piece("paper_book_pages",(cx-.095,yy,.34+k*.50),(.035,sy*.15,.23),True,True)
            elif item=="hearth":
                for dy in (-sy*.4,sy*.4):piece("stone_hearth_side",(cx,cy+dy,.55),(.8,.16,1.1))
                piece("stone_hearth_lintel",(cx,cy,1.1),(.85,sy,.2))
                piece("stone_hearth_base",(cx,cy,.065),(.90,sy,.13))
                piece("stone_hearth_back",(cx+.34,cy,.56),(.12,sy,.92))
                piece("charred_hearth_inner",(cx+.265,cy,.46),(.025,sy*.65,.65),True)
                for dy in (-sy*.18,sy*.18):piece("wood_hearth_log",(cx-.04,cy+dy,.17),(.48,.10,.10))
                piece("stone_hearth_mantel",(cx-.02,cy,1.23),(.94,sy+.12,.10),True)
            else:
                piece("wood_chest_body",(cx,cy,.40),(.85,sy,.70))
                piece("wood_chest_lid",(cx,cy,.78),(.88,sy+.025,.09))
                piece("wood_chest_base_trim",(cx,cy,.065),(.89,sy+.035,.06),True)
                for dy in (-sy*.34,sy*.34):piece("metal_chest_strap",(cx-.44,cy+dy,.42),(.035,.07,.73),True)
                piece("metal_chest_lock",(cx-.46,cy,.65),(.05,.13,.16),True)
                for dy in (-sy*.30,sy*.30):piece("metal_chest_hinge",(cx+.43,cy+dy,.72),(.045,.10,.13),True)
        audit.append({"room":room["id"],"role":role,"floor":material,"items":items})
    return audit
