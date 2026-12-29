"""Bake the original seated commander mesh, in metres in the rover frame.
Run with python3 Tools/driver.py (requires NumPy). The woven suit, visor,
backpack and pose take their cues from NASA's Apollo 15 Press Kit, p. 106
and https://www.nasa.gov/image-article/lunar-roving-vehicle-apollo-15-mission/
No scan, photograph or likeness of any person is used.
"""
from pathlib import Path
import struct
import numpy as np

V,I=[],[]
count=0
pi=np.pi
sin,cos=np.sin,np.cos
X,Y,Z=np.eye(3)
vec=lambda *args: np.array(args,float)
def norm(a):
    return a / np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-12)
def rgb(s,metal=0):
    return np.r_[np.frombuffer(bytes.fromhex(s),'u1')/255.,metal]
def tint(c,s):
    return np.append(c[:3]*s,c[3])
cloth=rgb('edeae2')
white=rgb('fbfaf2')
seam=rgb('bab8ae')
shadow=rgb('928f81')
gray=rgb('717573')
dark=rgb('323635')
black=rgb('181918')
steel=rgb('bac1c6',.8)
bronze=rgb('b38a52',.64)
red=rgb('b72924')
blue=rgb('264576')
gold=rgb('f5b651',1.5)
rubber=rgb('696767')
dust=rgb('928f89')
def surface(p,c,n,wrap=True,shade=1.):
    global count
    p=np.asarray(p)
    w,h=p.shape[:2]
    ids=np.arange(w*h).reshape(w,h)+count
    a=ids[:-1];b=ids[1:]
    if wrap:
        a=np.c_[a,a[:,0]]
        b=np.c_[b,b[:,0]]
    a0,a1,b0,b1=a[:,:-1],a[:,1:],b[:,:-1],b[:,1:]
    idx=np.array([a0,b0,b1,a0,b1,a1]).transpose(1,2,0).reshape(-1,3)
    du=np.gradient(p,axis=0)
    dv=(np.roll(p,-1,axis=1)-np.roll(p,1,axis=1)) if wrap else np.gradient(p,axis=1)
    nn=norm(np.cross(du,dv))
    if (nn*n).sum()<0:
        nn=-nn
        idx=idx[:,::-1]
    colors=np.broadcast_to(c,(w,h,4)).copy()
    colors[...,:3]=np.clip(colors[...,:3]*np.asarray(shade)[...,None],0,1)
    V.append(np.dstack((p,nn,colors)).reshape(-1,10))
    I.append(idx)
    count+=w*h
def cub(p,d,c,ax=np.eye(3)):
    p=np.array(p)
    for i in range(3):
        for side in [-1,1]:
            n=ax[i]*side
            off=np.array([-1.,1.])
            a,b=(i+1)%3,(i+2)%3
            q=p+n*d[i]/2+(off[:,None,None]*ax[a]*d[a]+off[None,:,None]*ax[b]*d[b])/2
            surface(q,c,n,False)
def power(a,k):
    return np.sign(a)*np.abs(a)**k
def egg(p,d,c,n=16,m=9,k=1.,ax=np.eye(3),wrinkle=0.):
    u,v=np.meshgrid(np.arange(n)*2*pi/n,np.linspace(-1.567,1.567,m+1))
    q=np.dstack((power(cos(v)*cos(u),k),power(sin(v),k),power(cos(v)*sin(u),k)))
    wr=wrinkle*(sin(16*v+sin(5*u+5*v))+.35*sin(23*v+6*u))
    q=(q*np.array(d)*(1+wr)[...,None])@ax
    surface(p+q,c,q,shade=.95+.05*sin(v)+wr*1.2)
def path(pts,m):
    """A Catmull-Rom curve, including the two endpoints."""
    ctrl=np.array([pts[0],*pts,pts[-1]])
    t=np.linspace(0,len(pts)-1,m+1)
    j=np.minimum(t.astype(int),len(pts)-2)
    t=(t-j)[:,None]
    a,b,c,d=[ctrl[j+i] for i in range(4)]
    return b+t/2*((c-a)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d)))
def tube(pts,r,c,n=9,m=15,guide=X,wr=0,seed=0,ribs=0,shape=1.,stripe=None):
    spine=path(pts,m)
    t=np.linspace(0,1,m+1)[:,None]
    theta=np.arange(n)[None,:]*2*pi/n
    u=norm(np.gradient(spine,axis=0))
    if np.max(abs(u@guide))>.975:
        guide=np.eye(3)[np.argmin(np.max(np.abs(u),axis=0))]
    y=norm(np.cross(u,guide))
    x=np.cross(y,u)
    radius=np.atleast_1d(r)
    b=np.interp(t,np.linspace(0,1,len(radius)),radius)
    ring=.5+.5*cos(2*pi*ribs*t) if ribs else 0.
    folds=wr*(.44*sin(2.3*t*m+2*sin(3*theta+9*t)+seed)+.5*sin(1.34*t*m+3*theta+seed)+.31*cos(5*theta+1.7*seed+11*t))
    off=cos(theta)[...,None]*x[:,None,:]+shape*sin(theta)[...,None]*y[:,None,:]
    q=off*(b*(1+folds-.08*ring))[...,None]
    grid=spine[:,None,:]+q
    shade=.984+1.22*folds-.20*ring
    if stripe is None:
        surface(grid,c,q,shade=shade)
    else:
        start,end=stripe
        for lo,hi,color in [(0,start,c),(start,end,red),(end,m,c)]:
            surface(grid[lo:hi+1],color,q[lo:hi+1],shade=shade[lo:hi+1])
def rod(a,b,r,c,n=12):
    u=norm(np.subtract(b,a))
    x=norm(np.cross(u,Y if abs(u[1])<.92 else X))
    y=np.cross(u,x)
    th=np.arange(n)*2*pi/n
    q=r*(cos(th)[:,None]*x+sin(th)[:,None]*y)
    surface(np.array([a,b])[:,None,:]+q,c,q)
    for p,normal in [(a,-u),(b,u)]:
        surface(np.array([p+.001*q,p+q]),c,normal)
def plug(p,axis,r,sections,n=14):
    a=np.array(p)
    for length,scale,c in sections:
        b=a+axis*length
        rod(a,b,r*scale,c,n)
        a=b
def pipe(pts,r,c,**kwargs):
    tube(pts,r,c,**kwargs)

# All coordinates are relative to the centreline of the left seat.
def body():
    tube([(0,.74,.11),(0,.855,.11),(0,1.02,.134),(0,1.236,.179),(0,1.328,.193),(0,1.417,.19)],
         [.11,.206,.198,.178,.2,.226,.208,.143,.112],cloth,36,41,wr=.042,shape=.809)
    for i in [-1,1]:
        tube([(.144*i,1.054,-.002),(.124*i,1.24,.02),(.126*i,1.35,.078),
              (.151*i,1.371,.173),(.149*i,1.35,.338)],.021,seam,10,16,shape=.37)
        cub((.137*i,1.321,.039),(.051,.030,.024),steel)
        cub((.137*i,1.323,.026),(.036,.015,.003),gray)
    # Layered neck seal
    plug((0,1.37,.19),Y,.131,[(.026,1.,seam),(.013,1.01,bronze),(.013,.99,dark),(.016,1.01,cloth)],32)
    # Suit connectors and paired air and water lines
    for side in [-1,1]:
        for j in range(2):
            y=1.117-.073*j
            x=side*(.086+.024*j)
            plug((x,y,.031),-Z,.034,[(.045,1.21,seam),(.015,1.,red if side<0 else blue),(.013,.88,steel),(.014,.57,gray)])
            hose=[(x,y,-.051),(x*1.65,y-.007,-.087),(side*.226,y-.012,-.008),(side*.214,y-.027,.157),(side*.205,y+.045,.305),(side*.17,1.227-.061*j,.413)]
            pipe(hose,.018 if j==0 else .014,seam,n=8,m=68,guide=Y,ribs=33)
    # Remote control unit and chest-mounted 70 mm camera
    cub((0,1.245,-.015),(.224,.161,.092),seam)
    cub((0,1.245,-.055),(.215,.145,.035),cloth)
    cub((0,1.264,-.079),(.103,.118,.047),dark)
    cub((-.059,1.264,-.104),(.052,.087,.074),steel)
    cub((.053,1.277,-.105),(.055,.108,.081),cloth)
    plug((.011,1.275,-.099),-Z,.048,[(.04,1.1,steel),(.024,1.,dark),(.041,.85,steel),(.008,.91,black),(.005,.72,gray),(.004,.64,black)],20)
    cub((0,1.192,-.103),(.072,.028,.064),dark)
    for side in [-1,1]:
        for j in range(3):
            rod((.089*side,1.26-j*.028,-.06),(.089*side,1.26-j*.028,-.084),.008,gray,8)

def helmet():
    p=vec(0,1.559,.197)
    egg(p+vec(0,.018,.018),(.164,.173,.162),white,36,24,k=.94)
    # Compound spherical visor and gasket, rounded at the four corners.
    def pane(radius,width,height,color):
        u,v=np.meshgrid(np.linspace(-1.,1.,33),np.linspace(-1.,1.,21))
        az=width*u*(1-.119*v**6)
        el=height*v*(1-.105*u**6)
        q=radius*np.dstack([sin(az)*cos(el),sin(el),-cos(az)*cos(el)])
        surface(p+q,color,q,False)
    pane(.182,1.196,.803,seam)
    pane(.1835,1.128,.746,dark)
    pane(.185,1.047,.686,gold)
    # Extended sunshade with a commander stripe and hinge plates
    az,el=np.meshgrid(np.linspace(-1.65,1.65,39),np.linspace(0,1,17))
    theta=.64+(.91*el)+.19*sin(az)**2
    q=np.dstack([.177*sin(az)*cos(theta),.188*sin(theta),-.221*cos(az)*cos(theta)])
    surface(p+q,white,q,False)
    edge=p+q[0,::3,:]
    pipe(edge,.005,cloth,guide=Y,n=6,m=32)
    az,el=np.meshgrid(np.linspace(-.121,.121,5),np.linspace(.648,2.842,29))
    q=np.dstack((.176*sin(az),.174*cos(az)*sin(el),-np.where(el<1.57,.224,.162)*cos(az)*cos(el)))
    q[...,1]+=.015
    q[...,2]+=.015*np.maximum(0,el-1.57)
    surface(p+q,red,q,False)
    for sign in [-1,1]:
        disc=p+vec(.14*sign,.025,.009)
        plug(disc,X*sign,.052,[(.026,1.23,seam),(.006,1.1,white),(.004,.59,seam),(.005,.29,steel)],24)
        cub(p+vec(.17*sign,-.009,-.017),(.016,.062,.023),shadow)
        pipe([disc+vec(.026*sign,-.013,0),(.173*sign,1.415,.171),(.237*sign,1.339,.231),(.24*sign,1.384,.372),(.158*sign,1.33,.397)],.006,cloth,n=7,m=18)

def pack():
    # Padded Beta-cloth cover and stowed oxygen purge system.
    ax=np.array([X,norm(vec(0,1,.221)),norm(vec(0,-.221,1))])
    x,y,z=ax
    def at(a,b,c):
        return vec(0,1.336,.428)+vec(a,b,c)@ax
    def box(center,ext,color):
        cub(at(*center),ext,color,ax)
    egg(at(0,-.046,0),(.221,.219,.105),cloth,32,22,k=.22,ax=ax,wrinkle=.022)
    egg(at(0,.196,0),(.207,.086,.092),white,32,17,k=.22,ax=ax,wrinkle=.022)
    box((0,.113,0),(.422,.023,.185),shadow)
    for j in [-.16,.078,.243]:
        for side in [-1,1]:
            box((side*.212,j,0),(.018,.026,.18),seam)
            box((side*.164,j,.109),(.029,.029,.012),gray)
            box((side*.164,j,.116),(.018,.016,.004),steel)
        box((0,j,.1),(.412,.022,.017),seam)
    for side in [-1,1]:
        box((side*.173,-.047,.1),(.029,.426,.014),seam)
        box((side*.211,.019,.003),(.027,.078,.11),cloth)
        box((side*.217,.034,.003),(.021,.012,.11),shadow)
        box((side*.203,.093,.005),(.052,.032,.123),gray)
        rod(at(side*.118,.269,.002),at(side*.118,.294,.002),.012,gray,10)
        tube([at(side*.116,-.227,.094),at(side*.158,-.19,.123),at(side*.174,-.09,.123),
              at(side*.177,.124,.11),at(side*.165,.222,.114),at(side*.093,.28,.042)],.0048,shadow,n=7,m=20)
    # PLSS identification panel and stitched/taped seams.
    box((0,.191,.094),(.224,.075,.011),seam)
    box((0,.191,.101),(.212,.067,.006),cloth)
    for a in [-.09,.09]:
        rod(at(a,.193,.1),at(a,.193,.106),.007,gray,8)
    for j in range(3):
        box((0,.2-j*.011,.104),(.099-j*.026,.004,.002),gray)
    for j in range(4):
        box((0,.038-j*.009,.108),(.16-j*.014,.004,.003),shadow)
    rod(at(.119,.281,0),at(.119,.51,.021),.0035,gray,8)
    rod(at(.119,.281,0),at(.119,.328,.004),.007,dark,10)
    # Stowed lunar sample bag
    egg(at(-.018,-.174,.123),(.143,.134,.046),seam,n=24,m=14,k=.38,ax=ax,wrinkle=.061)
    box((-.018,-.093,.17),(.247,.036,.009),cloth)
    box((-.018,-.113,.17),(.254,.008,.009),shadow)
    for i in [-1,1]:
        box((-.018+i*.093,-.122,.174),(.024,.084,.013),shadow)
        box((-.018+i*.093,-.123,.182),(.031,.026,.009),steel)

def arm(side):
    right=side>0
    a=vec(side*.183,1.292,.167)
    b=vec(side*.267,1.029,.061 if right else .089)
    d=vec(.342,1.012,-.108) if right else vec(-.256,.974,-.132)
    s=norm(b-a)
    w=norm(d-b)
    # The two arms have different sleeve compression and elbow flexion.
    tube([a-s*.067,a,a*.44+b*.56,b,b+w*.048],
         [.023,.093,.108,.104,.092,.089,.088,.077,.042],cloth,n=28,m=40,wr=.048,seed=side,stripe=(18,22))
    tube([b-w*.051,b,b*.55+d*.45,d,d+.027*w],
         [.023,.082,.092,.086,.074,.068,.058,.054,.046],cloth,n=24,m=36,wr=.052,seed=5*side)
    tube([b+w*.011,b+w*.093,b+w*.135],[.096,.087,.079],seam,n=22,m=18,ribs=8)
    plug(d-.014*w,w,.065,[(.018,1.05,seam),(.017,1.,red if right else blue),(.01,.99,dark),(.009,.986,steel)])
    if not right:
        # Flag on left upper arm, wrapped on the curved sleeve.
        for j in range(13):
            alpha,u=np.meshgrid(np.linspace(-.58,.58,11),np.linspace(.013+.006*j,.019+.006*j,2))
            q=np.dstack((-cos(alpha),np.zeros_like(u),sin(alpha)))
            surface(a+u[...,None]*s+.112*q,red if j%2==0 else white,q,False)
        alpha,u=np.meshgrid(np.linspace(-.58,-.014,8),np.linspace(.013,.055,2))
        q=np.dstack((-cos(alpha),np.zeros_like(u),sin(alpha)))
        surface(a+u[...,None]*s+.113*q,blue,q,False)
        for j in range(4):
            for k in range(6):
                theta=-.532+.084*k+.033*(j%2)
                egg(a+(.018+.01*j)*s+vec(-.113*cos(theta),0,.113*sin(theta)),(.0016,.0016,.0016),white,4,3)
        # Wrist checklist with ruled pages
        cub((-.322,1.016,-.054),(.017,.11,.115),gray)
        cub((-.333,1.016,-.054),(.012,.105,.107),cloth)
        for k in range(7):
            cub((-.341,1.047-.011*k,-.054),(.002,.003,.086 if k%2 else .065),shadow)
    else:
        disc=a+vec(.108,-.027,.006)
        plug(disc,X,.043,[(.015,1.,seam),(.005,.9,blue)],20)
        egg(disc+vec(.022,0,0),(.004,.008,.034),white,n=10,m=5)
    # Palm, curved individual fingers and thumb around the T-handle.
    g=vec(.366,.998,-.195) if right else vec(-.256,.951,-.216)
    egg(g,(.067,.052,.067),rubber,18,12,k=.77,wrinkle=.023)
    egg(g+.017*Y,(.064,.043,.063),seam,18,12,k=.77,wrinkle=.023)
    for j in range(4):
        start=g+vec((j-1.5)*.026,.011,-.031+abs(j-1.5)*.006)
        tube([start,start+vec(0,-.011,-.033),start+vec(-.005,-.048,-.041),start+vec(-.004,-.067,-.017),
              start+vec(-.004,-.06,.008)], [.014,.016,.015,.014,.003],rubber,9,12,wr=.023)
        egg(start+vec(0,.006,-.015),(.015,.017,.03),seam,n=9,m=5)
    tube([g-side*.048*X,g+vec(-side*.071,-.013,-.016),g+vec(-side*.061,-.037,-.036),
          g+vec(-side*.033,-.047,-.043)],[.026,.021,.019,.006],rubber,11,10)

def leg(side):
    a=vec(side*.095,.852,.098)
    b=vec(side*.145,.854,-.313)
    c=vec(side*.141,.572,-.523)
    v=norm(b-a)
    u=norm(c-b)
    tube([a-v*.103,a,a*.5+b*.5,b,b+v*.069],[.036,.126,.124,.122,.119,.11,.099,.089,.017],cloth,24,36,wr=.05,seed=side)
    tube([b-u*.092,b,b*.5+c*.5,c,c+.033*u],[.019,.088,.102,.102,.093,.087,.078,.071,.04],tint(cloth,.877),24,30,wr=.063,seed=side)
    tube([b-.081*v,b-.057*v,b-.024*v],[.117,.115,.113],red,22,6,wr=.023)
    # Equipment pocket and boot
    egg((side*.219,.843,-.123),(.051,.086,.093),seam,16,12,k=.35,wrinkle=.044)
    cub((side*.269,.865,-.125),(.013,.054,.165),cloth)
    cub((side*.277,.842,-.125),(.009,.015,.155),shadow)
    tube([c-.185*u,c-.085*u,c],[.099,.097,.093],dust,20,17,wr=.047)
    tube([c-.16*u,c-.135*u],.102,rubber,20,4,wr=.024)
    e=norm(vec(0,.776,-.655))
    h=norm(np.cross(X,e))
    ax=np.array([X,h,e])
    egg(c+.072*e-.009*h,(.091,.077,.165),dust,20,14,k=.48,ax=ax,wrinkle=.037)
    cub(c+.069*e-.086*h,(.175,.023,.303),rubber,ax)
    for j in range(10):
        cub(c+(-.072+.031*j)*e-.099*h,(.172,.009,.015),gray,ax)
    tube([c+.114*e-.03*h-.073*X,c+.114*e+.024*h-.089*X,c+.114*e+.072*h-.059*X,c+.114*e+.08*h,c+.114*e+.072*h+.059*X,c+.114*e+.024*h+.089*X,c+.114*e-.03*h+.073*X],.022,rubber,n=8,m=21,guide=e,shape=.23)

def occlude(verts):
    """Bake soft contact shading from coarse solid-angle approximations."""
    proxy=[(0,1.558,.197,.157),(0,1.245,.15,.175),(0,1.,.136,.154),
           (0,.859,.102,.134),(0,1.369,.434,.156),(0,1.244,-.065,.086)]
    for side in [-1,1]:
        proxy.extend([(.203*side,1.261,.159,.116),(.267*side,1.04,.076,.095),
                      (.116*side,.853,-.12,.124),(.144*side,.833,-.318,.098),
                      (.145*side,.711,-.423,.103),(.139*side,.586,-.545,.116)])
    covered=np.zeros(len(verts))
    for x,y,z,r in proxy:
        q=np.array([x,y,z])-verts[:,:3]
        d=np.maximum(np.linalg.norm(q,axis=1),1e-6)
        span=np.minimum(1,r/d)
        alignment=np.sum(verts[:,3:6]*q,axis=1)/d
        covered+=np.maximum(0,alignment+.23*span)*span**2
    verts[:,6:9]*=(.62+.38*np.exp(-1.36*covered))[:,None]

def bake():
    body()
    helmet()
    pack()
    for side in [-1,1]:
        arm(side)
        leg(side)
    verts=np.vstack(V).astype('<f4')
    occlude(verts)
    verts[:,0]-=.37
    tris=np.vstack(I).astype('<u4')
    assert np.isfinite(verts).all()
    assert tris.max()<len(verts) and len(tris)<85000
    assert np.allclose(np.linalg.norm(verts[:,3:6],axis=1),1,atol=.001)
    target=Path(__file__).resolve().parents[1]/'Resources/Driver.bin'
    target.parent.mkdir(exist_ok=True)
    with target.open('wb') as f:
        f.write(struct.pack('<II',len(verts),tris.size))
        f.write(verts.tobytes())
        f.write(tris.tobytes())
    print(target.name,len(verts),'vertices',len(tris),'triangles')
    print('Bounds:',verts[:,:3].min(axis=0),verts[:,:3].max(axis=0))

if __name__ == '__main__':
    bake()
