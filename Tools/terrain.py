"""Generate a deterministic Hadley-inspired mesh, collision heights and regolith material.
Run from the project root with numpy and scipy. All distances are metres.
"""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter

out = Path('Resources')
rng = np.random.default_rng(19710731)
def noise(x,z,w):
    field = rng.uniform(-1,1,(317,317))
    return map_coordinates(field, [z/w, x/w], mode='grid-wrap', order=3)
# High-resolution central square with progressively longer steps outside the course.
a = np.arange(-352,353)*.32
b = a[-1]+np.cumsum(.34*1.027**np.arange(173))
axis = np.r_[-b[::-1],a,b]
x,z = np.meshgrid(axis,axis)
r = np.hypot(x,z)
angle = np.arctan2(z,x)
def sat(t):
    k=t.clip(0,1)
    return k*k*(3-2*k)
# Long rocky spurs and eroded mountains, ridged multifractal detail.
wx = x+noise(x,z,87)*21
wz = z+noise(x,z,87)*21
ridged = sum((1-abs(noise(wx,wz,s)))*s**.80 for s in [107,57,25,12,6,3,1.5])
range1 = np.exp(-((r-315-noise(x,z,130)*64)/125)**2)
range2 = np.exp(-((r-685)/196)**2)
sil = (np.cos(5*angle+1)+np.sin(11*angle-.4))*.22+1.02
mount = (range1*(ridged*.62+6)*sil + range2*(ridged*1.6+20)*(2-sil))*sat((r-95)/136)
h = mount + (noise(x,z,32)*1.95+noise(x,z,12)*.52+noise(x,z,5)*.21)*sat(r/23)
h += noise(x,z,2)*.068 + noise(x,z,.88)*.03 + noise(x,z,.40)*.014
def crater(px,pz,radius,depth):
    i,j=np.searchsorted(axis,[px-2*radius,px+2*radius])
    k,l=np.searchsorted(axis,[pz-2*radius,pz+2*radius])
    d = np.hypot(x[k:l,i:j]-px,z[k:l,i:j]-pz)/radius
    bowl = -np.maximum(1-d**2,0)**1.6
    lip = .26*np.exp(-((d-1.03)/.22)**2)
    h[k:l,i:j] += depth*(bowl+lip)
for _ in range(680):
    px,pz=rng.uniform(-128,128,2)
    radius=min(.55*rng.pareto(1.03)+.55,7.8)
    if np.hypot(px,pz) > radius+4 and np.hypot(px-11,pz-20)>radius+5:
        crater(px,pz,radius,radius*rng.uniform(.12,.29))
for c in [(-9,-29,7.3,1.8),(7,-49,10,2.3),(42,-30,7.5,1.95),(-7,5,2.1,.41),(5,5,2.2,.35),(6,-7,2.8,.6),(-12,17,4.9,.84)]:
    crater(*c)
h *= sat(r/4)*sat((np.hypot(x-11,z-20)-4.75)/6)
h = gaussian_filter(h,.54)
h[173:-173,173:-173].astype('<f4').tofile(out/'Height.raw')
# The terrain is stored as a height field. The renderer regenerates normals and indices.
with open(out/'Range.raw','wb') as f:
    axis.astype('<f4').tofile(f)
    h.astype('<f4').tofile(f)
# Tileable grain and normal map, plus tiny impact pits. One repeating patch is 6 m square.
n = 1536
def octaves(scale):
    a = rng.standard_normal((n,n))
    a = gaussian_filter(a,scale,mode='wrap')
    return a/a.std()
y = np.zeros((n,n))
value = np.zeros_like(y)
for s in [1,2,4,8,16,32,64,112]:
    f = octaves(s)
    y += f*s**.82
    value += f*.022
for _ in range(2700):
    i,j = rng.integers(0,n,2)
    a = min(48,2+rng.exponential(5))
    t = np.arange(-int(1.65*a),int(1.65*a)+1)
    d = np.hypot(t[:,None],t[None,:])/a
    q=np.ix_((t+i)%n,(t+j)%n)
    y[q] += a*(.65*np.exp(-((d-1)/.21)**2) - 2*np.maximum(1-d**2,0)**1.75)
    value[q] += .06*np.exp(-((d-1)/.27)**2)-.06*np.maximum(1-d**2,0)
dy,dx=np.gradient(y)
fine = rng.standard_normal(y.shape)
tex = np.stack([.5-dx*.111,.5-dy*.111,.52+value+fine*.056,.5+fine*.155],-1)
(tex.clip(0,1)*255).astype('u1').tofile(out/'Dust.raw')
