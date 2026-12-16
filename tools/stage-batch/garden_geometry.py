import math

def garden_factory(cube, cylinder, small_lathe):
    def garden_tile(name,x,y,z,w,d,g,thickness=.08):
        ob=cube(name,(x,y,z-thickness/2),(w,d,thickness),g)
        ob["map_tile"]=True;ob["tile_width"]=w;ob["tile_depth"]=d
        return ob
    def garden_surface(name,x,y,z,w,d,g,step=2):
        if min(w,d,step)<=0:raise ValueError("invalid garden surface dimensions")
        nx=math.ceil(w/step);ny=math.ceil(d/step)
        for ix in range(nx):
            for iy in range(ny):
                garden_tile(name,x-w/2+(ix+.5)*w/nx,y-d/2+(iy+.5)*d/ny,z,w/nx,d/ny,g)
    def garden_fountain(x,y,z,g,r=2.1):
        small_lathe("stone_fountain_basin",(x,y,z),[(0,.0),(r*.94,0),(r,.12),(r,.48),(r*.92,.56),(r*.84,.48),(r*.84,.18),(0,.18)],g,48)
        cylinder("water_fountain_surface",(x,y,z+.43),r*.83,.025,g,48)
        small_lathe("stone_fountain_pedestal",(x,y,z),[(0,.18),(.48,.18),(.48,.32),(.25,.45),(.20,1.25),(.43,1.42),(0,1.42)],g,32)
        small_lathe("stone_fountain_upper_bowl",(x,y,z),[(0,1.35),(.32,1.35),(.75,1.55),(.85,1.72),(.78,1.8),(.68,1.66),(0,1.52)],g,48)
        cylinder("water_fountain_surface",(x,y,z+1.65),.65,.02,g,40)
        small_lathe("stone_fountain_rim_trim",(x,y,z),[(r*.89,.48),(r*.96,.48),(r*.96,.53),(r*.89,.53),(r*.89,.48)],g,32)
        small_lathe("stone_fountain_pedestal_trim",(x,y,z),[(.25,.40),(.32,.40),(.32,.46),(.25,.46),(.25,.40)],g,24)
    return garden_tile, garden_surface, garden_fountain
