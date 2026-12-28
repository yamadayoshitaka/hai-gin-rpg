"""Shared tile geometry contract, independent of Blender."""
import math

def validate_spec(spec, cell_size):
    size=spec.get('sizeMeters')
    if size != [cell_size,cell_size]:
        raise ValueError('tile must match canonical square cell')
    n=spec.get('meshResolution',24)
    if type(n)!=int or n<4 or n>96 or n%4:
        raise ValueError('resolution must be divisible by four')
    corners=spec.get('cornerOffsetsM',[0,0,0,0])
    if len(corners)!=4 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in corners):
        raise ValueError('invalid corner heights')
    if abs(corners[0]+corners[3]-corners[1]-corners[2])>1e-7:
        raise ValueError('non-planar slope requires explicit shared edge profile')
    if max(abs(corners[1]-corners[0]),abs(corners[2]-corners[0]))>cell_size:
        raise ValueError('slope exceeds existing editor 45-degree per-axis limit')
    return n,corners

def height(u,v,corners,relief):
    a,b,c,d=corners
    base=(1-u)*(1-v)*a+u*(1-v)*b+(1-u)*v*c+u*v*d
    # Squared envelope has zero height AND zero first derivative on all four edges.
    envelope=(math.sin(math.pi*u)*math.sin(math.pi*v))**2
    return base+relief*envelope*(0.5*math.sin(u*math.pi*4)*math.sin(v*math.pi*3)+0.25*math.sin(u*math.pi*9+v*math.pi*7))

def edge(corners,side):
    a,b,c,d=corners
    return {'north':(a,b),'south':(c,d),'west':(a,c),'east':(b,d)}[side]

def compatible(a,side_a,b,side_b,offset_a=0,offset_b=0,tol=1e-6):
    return all(abs(x+offset_a-y-offset_b)<=tol for x,y in zip(edge(a,side_a),edge(b,side_b)))
