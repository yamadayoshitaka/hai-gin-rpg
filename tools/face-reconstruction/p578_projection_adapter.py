from pathlib import Path
import ast
R=Path(__file__).resolve().parent
def patch(n,a,b):
    p=R/n;s=p.read_text();assert s.count(a)==1,(n,a);s=s.replace(a,b,1);ast.parse(s);p.write_text(s)
patch("p562_hair.py",'sheet.save(O/"P527_precarve_alignment.jpg",quality=94)', '''sheet.save(O/"P527_precarve_alignment.jpg",quality=94)
# Actual source RGB projected onto visible ear-free head surface, before hair geometry.
P=320
sheet=Image.new("RGB",(5*P,4*(P+24)),(28,33,39));dr=ImageDraw.Draw(sheet)
for n,v in V.items():
    k=expected.index(n);x=k%5*P;y=(k//5)*2*(P+24)
    grid=np.linspace(-.75,.75,P);U,Z=np.meshgrid(grid,grid[::-1])
    world=(v["r"][None,None,:]*U[:,:,None]+v["u"][None,None,:]*(Z[:,:,None]+(-.48 if k<8 else 0))).reshape(-1,3)
    depth=depths(v,world);body=depth>-1.5
    uv=project(v,world)
    rgb=np.column_stack([ndi.map_coordinates(v["hair_rgb"][:,:,c],[uv[:,1],uv[:,0]],order=1,mode="nearest") for c in range(3)])
    mask=sample(v,"sdf",world)>0
    source=np.full((len(world),3),35,np.uint8);source[mask]=rgb[mask]
    projected=np.full_like(source,35);projected[body]=[205,172,157];projected[body&mask]=rgb[body&mask]
    for j,(im,label) in enumerate(((source,"source"),(projected,"head projection"))):
        yy=y+j*(P+24);dr.text((x+4,yy+4),n+" | "+label,fill="white")
        sheet.paste(Image.fromarray(im.reshape(P,P,3)),(x,yy+24))
sheet.save(O/"P578_hair_projection.jpg",quality=95)''')
# Fit periodic spline to measured rear cross sections rather than polygonal angular outline.
patch("p562_hair.py",'ext2=ndi.gaussian_filter1d(ext,5.5,mode="wrap")','''from scipy.interpolate import CubicSpline
        knots=np.arange(0,len(ext),5)
        filtered=ndi.gaussian_filter1d(ext,3.0,mode="wrap")
        ext2=CubicSpline(np.r_[knots,len(ext)],np.r_[filtered[knots],filtered[0]],bc_type="periodic")(np.arange(len(ext)))''')
print("P578_PROJECTION_SPLINE_READY",flush=True)
