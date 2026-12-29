"""Bake Apollo 15 geodata into a metre-scale, local east/up/south Metal mesh.

Run at the project root. Originals and byte ranges are cached under .build/maps.
NASA/GSFC/ASU LROC, NASA/MIT/JAXA SLDEM2015. See CREDITS.md.
"""
import numpy as np
from scipy.ndimage import map_coordinates
from pathlib import Path
import subprocess
import struct

cache=Path('.build/maps')
cache.mkdir(parents=True,exist_ok=True)
out=Path('Resources')
PDS='https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/DATA/SDP/NAC_DTM/APOLLO15/NAC_DTM_APOLLO15_'
MIT='https://imbrium.mit.edu/DATA/SLDEM2015/TILES/FLOAT_IMG/SLDEM2015_512_00N_30N_000_045_FLOAT.IMG'

def source(name,url,shape,offset=0,start=0):
    dest=cache/(name+'.img')
    size=offset+np.prod(shape)*4
    if not dest.exists():
        cmd=['curl','--fail','--location','--retry','2',url,'-o',str(dest)]
        if start: cmd+=['--range',f'{start}-{start+size-1}']
        subprocess.run(cmd,check=True)
    if dest.stat().st_size != size: raise ValueError(f'Unexpected byte count for {name}')
    return np.memmap(dest,'<f4',mode='r',offset=offset,shape=shape)

local=source('nac',PDS+'E261N0036.IMG',(14311,2555),offset=10220)
regional=source('sldem',MIT,(2048,23040),start=1024*23040*4)
nacPhoto=source('ortho',PDS+'M111578606_50CM.IMG',(1302,10218),start=23833*40872)
# Original broadband samples, unscaled. Shader applies a restrained contrast
# contribution so the shadows in the orbiter image are not lit twice.
nacPhoto[140:1164,6608:7632].astype("<f2").tofile(out/'Orbital.raw')

R=1737400.
lat0,lon0=np.radians([26.13239,3.63330])
sin0,cos0=np.sin(lat0),np.cos(lat0)
def read(field,i,j):
    return map_coordinates(field,[i,j],order=1,mode='nearest').astype(np.float64)

def elevation(x,z):
    # Inverse azimuthal equidistant projection at the descent stage.
    d=np.hypot(x,z)
    a=d/R
    c=np.cos(a)
    k=np.sinc(a/np.pi)/R
    lat=np.arcsin(sin0*c-z*k*cos0)
    lon=lon0+np.arctan2(x*k,cos0*c+z*k*sin0)
    column=2405168.5+R/2*np.cos(np.radians(26.))*(lon-np.pi)
    row=402331.5-R/2*lat
    near=read(local,row,column)
    far=read(regional,(28.-np.degrees(lat))*512-.5,np.degrees(lon)*512-.5)*1000
    # Transition inside the valid NAC footprint, outside the playable area.
    k=np.clip((d-620)/355,0,1)
    k=k*k*(3-2*k)
    if np.any(near[d<975]<-1e5): raise ValueError('Missing near-field coverage')
    h=np.where(k>=1,far,near*(1-k)+k*far)
    return (R+h)*c-R

# Sample the 2 m NAC DTM at 1 m for steering and subdivided mesh interpolation.
extent=240
n=2*extent+1
axis=np.arange(-extent,extent+1,dtype=float)
gx,gz=np.meshgrid(axis,axis)
inner=elevation(gx,gz)
base=inner[extent,extent]
(inner-base).astype('<f4').tofile(out/'Height.raw')
# Outside the inner square the LOD rings use the exact same boundary vertices.
table=np.arange(n*n,dtype=np.uint32).reshape(n,n)
edge=np.r_[table[0,:-1],table[:-1,-1],table[-1,:0:-1],table[:0:-1,0]]
# Constant angular sampling on all four sides. Keep corners inside the DEM.
radii=np.geomspace(extent,38000,186)[1:]
sx=gx.ravel()[edge]/extent
sz=gz.ravel()[edge]/extent
ox,oz=radii[:,None]*sx,radii[:,None]*sz
x=np.r_[gx.ravel(),ox.ravel()]
z=np.r_[gz.ravel(),oz.ravel()]
y=np.r_[inner.ravel(),elevation(ox,oz).ravel()]-base
assert np.isfinite(y).all() and np.max(abs(y))<8000
# Local normals preserve real elevation slopes. Radius scales with source spacing.
step=np.clip((np.hypot(x,z)-900)*.008,1,45)
nx=(elevation(x-step,z)-elevation(x+step,z))/(2*step)
nz=(elevation(x,z-step)-elevation(x,z+step))/(2*step)
unit=np.sqrt(1+nx**2+nz**2)
v=np.ones((len(x),10),dtype='<f4')
v[:,:6]=np.column_stack([x,y,z,nx/unit,1/unit,nz/unit])
v[:,9]=0
def cells(a,b,c,d):
    return np.stack([a,c,b,b,c,d],axis=-1).astype('<u4').ravel()
i=cells(table[:-1,:-1],table[:-1,1:],table[1:,:-1],table[1:,1:])
rings=np.vstack([edge,np.arange(n*n,len(x)).reshape(-1,len(edge))])
shift=np.roll(rings,-1,axis=1)
j=cells(rings[:-1],shift[:-1],rings[1:],shift[1:])
with open(out/'Range.bin','wb') as file:
    file.write(struct.pack('<II',len(v),i.size+j.size))
    v.tofile(file)
    i.tofile(file)
    j.tofile(file)
print('Landing site elevation:',base,'inner range',inner.min(),inner.max(),'relative extent',y.min(),y.max())
print('Mesh:',len(v),'vertices,',(len(i)+len(j))//3,'triangles')
print('Skyline angles by azimuth')
for az in range(0,360,30):
    dist=np.arange(200,37000,20.)
    direction=np.radians(az)
    slope=(elevation(dist*np.sin(direction),-dist*np.cos(direction))-base-1.6)/dist
    print(az,round(np.degrees(np.arctan(slope.max())),2),dist[slope.argmax()])
