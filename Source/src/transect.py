"""The south science transect. Elevated arrival, accessible descent, lunar ground."""
from math import degrees,atan2,hypot,cos,sin,pi
import numpy as np
from fabricate import rot,unit

X=-17.5
NORTH=33.8
SOUTH=49.2
DROP=2.60
BASE=-DROP
ANGLE=degrees(atan2(DROP,SOUTH-NORTH))
LENGTH=hypot(DROP,SOUTH-NORTH)
def fence(s,p,q,kind='ramp'):
    if not hasattr(s,'_survey_posts'):s._survey_posts=set()
    def new_post(point):
        key=(kind,*point.round(4))
        if key in s._survey_posts:return False
        s._survey_posts.add(key)
        return True
    a=np.array(p);b=np.array(q);delta=b-a
    w=np.linalg.norm(delta[[0,2]])
    direction=degrees(atan2(-delta[2],delta[0]))
    if kind=='ramp':
        s.solid('Fall guard',(a+b)*.5+[0,1.,0],(w+.064,3.98+abs(delta[1]),.117),(0,direction,0))
        for y in (.1,.48,1.048):
            m='ochre' if y>.8 else 'grey'
            s.cyl(m,a+[0,y,0],b+[0,y,0],.042 if y>.8 else .026,8)
        for j,c in enumerate(np.linspace(a,b,int(w/2.157)+2)):
            if not new_post(c):continue
            s.box('grey',c+[0,.529,0],(.079,1.11,.079),b=.009)
            s.box('ink',c+[0,.083,0],(.132,.234,.121))
            s.box('amber',c+[0,.94,0],(.093,.069,.093))
    else:
        s.solid('Transect guard',(a+b)*.5+[0,1.928,0],(w+.044,3.928,.119),(0,direction,0))
        pts=np.linspace(a,b,int(w/3.11)+2)
        for i,c in enumerate(pts):
            if new_post(c):
                s.cyl('ink',c-[0,.061,0],c+[0,.087,0],.124,8,.091)
                s.cyl('ochre',c,c+[0,.895,0],.031,8)
                s.cyl('seal',c+[0,.773,0],c+[0,.822,0],.048,8)
                s.cyl('ice',c+[0,.841,0],c+[0,.931,0],.034,8)
            if i>0:
                p0=pts[i-1]
                for h in (.434,.777):
                    s.pipe('ochre' if h>.55 else 'ink',[p0+(c-p0)*t+[0,h-.149*4*t*(1-t),0] for t in (0,.25,.5,.75,1.)],.011,5)
def descent(s):
    s.solid('Transect mezzanine floor',(-16.4,-.155,32),(5.8,.31,3.60))
    s.box('grey',(-16.4,-.201,32),(5.8,.298,3.60),b=.028)
    for j in range(5):
        s.box('grating',(-13.5-(j+.5)*1.16,-.066,32),(1.147,.132,3.558),b=.015)
    for x in (-15.91,-19.035):
        for z in (30.49,33.51):
            s.box('ink',(x,-1.626,z),(.282,2.946,.273))
            s.cyl('nickel',(x,-2.56,z),(x,-2.148,z),.249,8,.218)
    fence(s,(-19.21,0,30.29),(-13.44,0,30.29))
    fence(s,(-19.21,0,30.29),(-19.21,0,NORTH))
    fence(s,(-15.79,0,NORTH),(-13.44,0,NORTH))
    mid=np.array([X,-DROP/2,(NORTH+SOUTH)/2])
    axis=rot((ANGLE,0,0))
    g=s.child('Incline',mid,(ANGLE,0,0))
    g.solid('Descent floor',(0,-.124,0),(3.61,.248,LENGTH))
    g.box('ink',(0,-.159,0),(3.547,.244,LENGTH),b=.022)
    for i in range(20):
        t=((i+.5)/20-.5)*LENGTH
        g.box('grating',(0,-.037,t),(3.507,.074,LENGTH/20-.014),b=.011)
        g.box('steel',(0,.002,t-.364),(3.453,.006,.032))
        for j in (-1,1):
            g.box('ochre',(1.404*j,.003,t),(.047,.008,.776))
            if i%4==0:
                g.box('lamp',(1.501*j,.006,t),(.039,.012,.242))
    for j in (-1,1):
        g.box('steel',(1.704*j,-.112,0),(.211,.336,LENGTH),b=.025)
        g.cyl('ink',(1.439*j,-.39,-LENGTH*.49),(1.439*j,-.39,LENGTH*.493),.11,8)
        fence(s,(X+j*1.71,0,NORTH),(X+j*1.71,BASE,SOUTH))
        for f in [.05,.34,.68]:
            x,y,z=mid+axis@np.array([1.444*j,-.215,(f-.5)*LENGTH])
            s.cyl('grey',(x,-3.064,z),(x,y,z),.109,8)
            s.cyl('ink',(x,-2.99,z),(x,-2.4,z),.227,8,.195)
    s.label('C R A T E R     /     0 7',(-17.538,.008,32.724),1.887,.187,(-90,0,180),'frost')
def field(s):
    s.solid('Transect floor',(-5.49,BASE-.157,(49.2+55)/2),(30.98,.314,5.8))
    for a,b in [((-20.78,49.28),(-19.21,49.28)),((-15.79,49.28),(9.82,49.28)),((-20.78,49.28),(-20.78,54.87)),((9.82,49.28),(9.82,54.87)),((-20.78,54.87),(9.82,54.87))]:
        fence(s,(a[0],BASE,a[1]),(b[0],BASE,b[1]),'rope')
    # Twin boot treads in compressed, disturbed soil. No atmosphere or dust particles.
    rng=np.random.default_rng(1382)
    for i in range(32):
        x=-17.52+i*.671;z=52.06+sin(i*.32)*.326+(-1)**i*.13
        g=s.child('Impression '+str(i),(x,BASE+.002,z),(0,rng.uniform(-8,8)-8*cos(i*.32),0))
        for a in (-.099,.067):
            w=.046 if a<0 else .082
            v=[(a+w*cos(t),0,.073*sin(t)) for t in np.arange(12)*2*pi/12]
            g.mesh(('regolith','#756e69'),v,[(0,j+1,j) for j in range(1,11)])
        for j in range(7):
            a=(j-3)*.041
            if j==2:continue
            v=[(a+f*.012,.0008,k*(.071 if abs(j-3)<3 else .048)) for f,k in [(-1,-1),(-1,1),(1,1),(1,-1)]]
            g.mesh(('regolith','#605b56'),v,[(0,1,2),(0,2,3)])
    for i,x in enumerate([-12.8,6.93]):
        g=s.child('Sampler'+str(i),(x,BASE,50.135),(0,175 if i else 7,0))
        g.solid('Sampling station',(0,.827,0),(1.527,1.796,1.25))
        for angle in (0,120,240):
            a=g.child(str(angle),(0,0,0),(0,angle,0))
            a.cyl('steel',(0,.128,.501),(0,1.027,.113),.031,8)
            a.cyl('ochre',(0,.098,.515),(0,.525,.329),.047,8)
            a.cyl('ink',(0,-.04,.526),(0,.146,.526),.103,8,.064)
            a.cyl('grey',(0,.48,.324),(0,.48,-.02),.024,8)
        g.cyl('steel',(0,.415,0),(0,1.05,0),.079,8)
        g.cyl('carbon',(0,.942,0),(0,1.029,0),.241,12)
        g.box('gold',(0,1.173,0),(.438,.256,.671),b=.043)
        g.box('frost',(0,1.363,0),(.533,.158,.736),b=.034)
        g.box('orange',(0,1.354,.379),(.407,.141,.044))
        g.label('R-'+str(14+i),(0,1.356,.404),.31,.083,m='ink')
        g.box('ink',(0,1.524,-.058),(.389,.186,.409),b=.037)
        for q in (-1,1):
            g.cyl('steel',(.137*q,1.525,.115),(.137*q,1.525,.242),.068,12)
            g.cyl('visor',(.137*q,1.525,.205),(.137*q,1.525,.251),.051,12)
            g.box('blue',(.454*q,1.189,0),(.352,.037,.584),(0,0,q*17))
        g.cyl('ink',(.192,1.333,-.256),(.192,1.91,-.256),.016,8)
        g.cyl('alert',(.192,1.884,-.256),(.192,1.952,-.256),.021,8)
    # Sample rack beside the rim, facing inward.
    g=s.child('Core lab',(-5.032,BASE,54.06),(0,180,0))
    g.solid('Core rack',(0,.611,0),(2.511,1.249,.915))
    for j in (-1,1):
        g.box('grey',(1.088*j,.43,0),(.142,1.138,.713),b=.038)
        g.box('carbon',(1.088*j,.061,0),(.472,.147,.872),b=.061)
    g.box('ochre',(0,.913,0),(2.437,.188,.811),b=.052)
    g.box('seal',(0,1.018,0),(2.318,.047,.757))
    g.label('S A M P L E    /    C O R E    0 7',(0,.913,.409),1.923,.158,m='ink')
    for i in range(9):
        x=(i-4)*.237
        g.cyl('nickel',(x,1.136,-.29),(x,1.136,.193),.084,12)
        g.cyl('teal' if i<5 else 'orange',(x,1.136,.186),(x,1.136,.306),.094,12)
        g.cyl('ink',(x,1.136,.233),(x,1.136,.255),.097,12)
        g.label(str(i+1),(x,1.136,.311),.065,.067,m='frost')
    g.light((0,1.46,.328),'#ffeac8',1.3,2.6)
def build(s):
    descent(s)
    field(s)
