"""Deterministic, mobile-budgeted forest-floor litter geometry.
Microgeometry uses actual CC0 photo PBR sampled by generated UVs in Blender.
This creates UNAPPROVED research candidates only; no placement or review mutation.
"""
import math
import random

STATIONS=(0.0,.14,.32,.50,.68,.86,1.0)
WIDTH=(.02,.44,.84,1.0,.81,.37,.01)

def generate_leaf_litter(count, seed, terrain_height, uv_accept=None):
    """Return combined low-profile curved leaf meshes and per-vertex UV samples."""
    if type(count) is not int or not 0 <= count <= 1800:
        raise ValueError("FOREST_LEAF_COUNT_BUDGET")
    rng=random.Random(seed)
    vertices=[];faces=[];uvs=[]
    for n in range(count):
        ox=rng.uniform(-3.69,3.69)
        oy=rng.uniform(-3.69,3.69)
        theta=rng.random()*math.tau
        dx,dy=math.cos(theta),math.sin(theta)
        px,py=-dy,dx
        length=rng.uniform(.065,.185)
        width=length*rng.uniform(.38,.66)
        bend=rng.uniform(-.21,.21)*length
        arch=rng.uniform(.004,.019)
        twist=rng.uniform(-.38,.38)
        # Select leaf-colored pixels only from the verified source photo, never from fake assets.
        for attempt in range(16):
            photo_u=rng.uniform(.15,.85)
            photo_v=rng.uniform(.15,.85)
            if uv_accept is None or uv_accept(photo_u,photo_v):
                break
        uv_angle=rng.random()*math.tau
        du,dv=math.cos(uv_angle),math.sin(uv_angle)
        edge_phase=rng.random()*math.tau
        base=len(vertices)
        for j,t in enumerate(STATIONS):
            along=(t-.46)*length
            shift=bend*math.sin(math.pi*t)
            cx=ox+dx*along+px*shift
            cy=oy+dy*along+py*shift
            serration=1+.065*math.sin(7.3*t*math.pi+edge_phase)*math.sin(math.pi*t)
            span=width*WIDTH[j]*.5*serration
            for k,side in enumerate((-1,0,1)):
                x=cx+px*span*side
                y=cy+py*span*side
                # Leaf tips settle close to the ground, and curled midsections cast shadows.
                z=(terrain_height(x,y)+.004
                   +arch*math.sin(math.pi*t)**2
                   +.005*abs(side)*math.sin(math.pi*t)**2
                   +twist*.011*side*(t-.5)
                   +.0045*(1-abs(side))*math.sin(math.pi*t))
                vertices.append((x,y,max(terrain_height(x,y)+.002,z)))
                uv_span=.12
                uvs.append((photo_u+du*(t-.5)*uv_span-dv*side*width*.40,
                            photo_v+dv*(t-.5)*uv_span+du*side*width*.40))
        for j in range(len(STATIONS)-1):
            for k in range(2):
                a=base+j*3+k
                b=base+(j+1)*3+k
                faces.extend(((a,b,b+1),(a,b+1,a+1)))
    return vertices,faces,uvs


def generate_twig_litter(count, seed, terrain_height):
    """Short irregular branches close to ground, combined into a single mesh."""
    if type(count) is not int or not 0 <= count <= 130:
        raise ValueError("FOREST_TWIG_COUNT_BUDGET")
    rng=random.Random(seed)
    vertices=[];faces=[];uvs=[]
    sides=5
    for i in range(count):
        x,y=rng.uniform(-3.70,3.70),rng.uniform(-3.70,3.70)
        theta=rng.random()*math.tau
        dx,dy=math.cos(theta),math.sin(theta)
        length=rng.uniform(.065,.23)
        radius=rng.uniform(.0025,.007)
        base=len(vertices)
        # Multiple bent segments, but no high-poly cylinders per branch.
        for j,t in enumerate((0,.52,1)):
            cx=x+dx*length*(t-.5)-dy*.017*math.sin(t*math.pi)
            cy=y+dy*length*(t-.5)+dx*.017*math.sin(t*math.pi)
            ground=terrain_height(cx,cy)+radius*.95
            for k in range(sides):
                a=math.tau*k/sides
                vx=cx-dy*radius*math.cos(a)
                vy=cy+dx*radius*math.cos(a)
                vz=ground+radius*math.sin(a)
                vertices.append((vx,vy,vz))
                uvs.append((rng.uniform(.09,.91),rng.uniform(.09,.91)))
        for j in range(2):
            for k in range(sides):
                a=base+j*sides+k
                nxt=base+j*sides+(k+1)%sides
                b=base+(j+1)*sides+k
                bn=base+(j+1)*sides+(k+1)%sides
                faces.extend(((a,b,bn),(a,bn,nxt)))
    return vertices,faces,uvs
