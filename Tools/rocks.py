"""Bake basalt fragments into one mesh using the bilinear playable height field."""
import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import map_coordinates
import struct
rng=np.random.default_rng(7115)
h=np.fromfile("Resources/Height.raw",'<f4').reshape(705,705)
def base(x,z):
    return map_coordinates(h,[[352+z/.32],[352+x/.32]],order=1)[0]
v=[]; idx=[]
templates=[]
for n in range(21):
    d=rng.normal(size=(9+n%7,3))
    d/=np.linalg.norm(d,axis=-1)[:,None]
    d*=rng.uniform(.68,1.3,size=(len(d),1))
    d[:,1]=np.minimum(d[:,1]+.16,.80)
    faces=ConvexHull(d).simplices
    templates.append(d[faces])
def rock(x,z,r):
    if np.hypot(x,z)<2.05 or np.hypot(x-11,z-20)<5: return
    tri=templates[rng.integers(len(templates))]*[r,r*rng.uniform(.46,1.05),r*rng.uniform(.5,1.3)]
    a,b,c=tri.transpose(1,0,2)
    normal=np.cross(b-a,c-a)
    normal*=np.sign(np.sum(normal*a,axis=1))[:,None]/np.linalg.norm(normal,axis=1)[:,None]
    fn=np.repeat(normal,3,axis=0)
    p=tri.reshape(-1,3)
    sn=p/np.linalg.norm(p,axis=-1)[:,None]
    norm=fn+sn*.45
    norm/=np.linalg.norm(norm,axis=-1)[:,None]
    rgb=(rng.uniform(.37,.69)+np.repeat(rng.normal(size=len(tri))*.026,3)[:,None]+(p[:,1:2]/r-.5)*.15)*[1.01,1,.98]
    v.append(np.hstack([p+[x,base(x,z)-.012,z],norm,rgb,np.full((len(p),1),.0)]))
for n,a,b in [(1400,17,.025),(2000,65,.06),(450,95,.12)]:
    for x,z in rng.uniform(-a,a,(n,2)):
        r=min(.56,b*(1+rng.pareto(1.5)))
        if abs(x)<3.3 and -41<z<4: r=min(.085,r)
        if np.hypot(x,z)<6: r=min(.145,r)
        rock(x,z,r)
for x,z,r in [(-4.2,3.1,.48),(6,1.5,.62),(4,-8,.44),(-4,-11,.58),(9,-32,1.3),(13,-25,.94),(22,-44,1.45),(-14,21,1.6)]:rock(x,z,r)
v=np.concatenate(v).astype('<f4')
with open('Resources/Basalt.bin','wb') as f:
    f.write(struct.pack('<II',len(v),len(v)));v.tofile(f);np.arange(len(v),dtype='<u4').tofile(f)
