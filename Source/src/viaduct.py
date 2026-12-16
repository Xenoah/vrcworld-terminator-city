"""EVA 07 | The eastern observation walk.

All measurements are metres in station coordinates (Y up, north = -Z).
A chain of level deck sections and overlapping guards is independent of the
artwork. Run this module directly to check the two walk routes and platform.
"""
from math import pi, cos, sin, atan2, degrees, hypot, ceil, radians
import numpy as np

# Non-overlapping footprints. The three crossways share edges with the
# main span. The first two sockets attach to the station at x=13.5 and 18.
DECKS = (
    ('South span',13.5,32.8,30.2,33.8),
    ('Gallery spur',18.,32.8,-1.8,1.8),
    ('Meridian span',32.8,36.4,-20.,33.8),
    ('East overlook',30.,39.,-29.,-20.),
)

# Endpoints are on the guard centreline, 14 cm in from the nominal deck.
# Directions keep local +Z facing inwards so plaques are always legible.
GUARDS = (
    ((13.34,30.34),(32.94,30.34)),
    ((36.26,33.66),(13.34,33.66)),
    ((36.26,-20.14),(36.26,33.66)),
    ((32.94,30.34),(32.94,1.66)),
    ((32.94,-1.66),(32.94,-20.14)),
    ((18.,-1.66),(32.94,-1.66)),
    ((32.94,1.66),(18.,1.66)),
    ((30.14,-28.86),(38.86,-28.86)),
    ((38.86,-28.86),(38.86,-20.14)),
    ((38.86,-20.14),(36.26,-20.14)),
    ((32.94,-20.14),(30.14,-20.14)),
    ((30.14,-20.14),(30.14,-28.86)),
)


def _quad(s,m,a,b,c,d,y=.006):
    # Arbitrary horizontal markings using just two triangles, normal +Y.
    points=[(u,y,v) for u,v in [a,b,c,d]]
    reverse=(b[0]-a[0])*(c[1]-a[1])>(b[1]-a[1])*(c[0]-a[0])
    s.mesh(m,points,[(0,2,1),(0,3,2)] if reverse else [(0,1,2),(0,2,3)])


def _stripe(s,m,x,z,w,d,y=.006):
    _quad(s,m,(x-w*.5,z-d*.5),(x+w*.5,z-d*.5),
              (x+w*.5,z+d*.5),(x-w*.5,z+d*.5),y)


def _line(s,m,x1,z1,x2,z2,w,y=.006):
    scale=.5*w/hypot(x2-x1,z2-z1)
    u=(z2-z1)*scale;v=(x1-x2)*scale
    _quad(s,m,(x1-u,z1-v),(x2-u,z2-v),(x2+u,z2+v),(x1+u,z1+v),y)


def _arrow(s,x,z,w=.73,m='ochre',forward=True,y=.008):
    f=1 if forward else -1
    for d in (-1,1):
        _quad(s,m,(x,z-.21*w*f),(x+w*.5*d,z+.073*w*f),
                 (x+w*.5*d,z+.24*w*f),(x,z-.042*w*f),y)


def _ring(s,m,x,z,r,t,n=64,y=.008,lo=0,hi=360):
    # Radial marks start on north and run clockwise.
    v=[];f=[]
    for j in range(n+1):
        a=radians(lo+(hi-lo)*j/n)
        for k in [r-t*.5,r+t*.5]:
            v.append((x+k*sin(a),y,z-k*cos(a)))
        if j:
            i=2*j-2
            f.extend([(i,i+2,i+1),(i+1,i+2,i+3)])
    s.mesh(m,v,f)


def _floor_word(s,text,x,z,w,h,m='frost',y=.011):
    s.label(text,(x,y,z),w,h,(-90,0,0),m)


def _deck(s,name,x1,x2,z1,z2):
    cx=(x1+x2)*.5;cz=(z1+z2)*.5
    w=x2-x1;d=z2-z1
    s.solid('EVA floor '+name,(cx,-.21,cz),(w,.42,d))
    # The walking volume ends at y=0. Compliant seam seal sits below plates.
    s.box('carbon',(cx,-.206,cz),(w,.272,d))
    s.box('ink',(cx,-.396,cz),(w-.18,.172,d-.13))


def _pedestal(s,z,kind):
    """Seat bearings, expansion slides, splayed legs and a buried spreader."""
    s.box('basalt',(0,-3.015,z),(2.73,1.19,1.74),b=.14)
    s.box('grey',(0,-2.35,z),(2.49,.22,1.19))
    s.box('steel',(0,-.537,z),(3.48,.227,.71))
    for side in (-1,1):
        x=side*.89
        s.box('ink',(x,-2.24,z),(.54,.27,.81))
        s.box('steel',(x,-1.38,z),(.34,1.61,.49))
        s.box('ochre' if kind else 'grey',(x,-.73,z),(.53,.24,.65))
        s.cyl('grey',(x,-2.03,z),(side*1.51,-.63,z),.124,6)
        s.cyl('steel',(side*.79,-2.08,z),(-side*.74,-.72,z),.101,6)
        if kind:
            for t in [-1,1]:
                s.box('nickel',(side*1.19,-2.31,z+t*.41),(.13,.27,.13))


def _span(s,name,x,z,length,yaw,index):
    """Local -Z leads to the overlook. Surface rhythm follows support bays."""
    g=s.child(name,(x,0,z),(0,yaw,0))
    count=round(length/1.49)
    d=length/count
    for k in range(count):
        zz=-(k+.5)*d
        i=k+index
        # Alternating heel-safe chequer plate and removable service covers.
        g.box('deck' if i%9 not in (4,5) else 'grating',(0,-.042,zz),
              (2.18,.084,d-.026),b=.012)
        for sign in [-1,1]:
            sx=sign*1.451
            g.box('grating',(sx,-.052,zz),(.667,.098,d-.031))
            _stripe(g,'ochre',sign*1.031,zz,.062,d-.047,.003)
            _stripe(g,'steel',sign*.967,zz,.026,d-.047,.003)
            for end in [-1,1]:
                _stripe(g,'ink',.883*sign,zz+end*(d*.5-.121),.091,.047,.004)
            if (k+(sign==1)+index)%3==1:
                # Black gasket, flush lamp bezel and protected illuminated core.
                g.box('ink',(sign*1.283,-.019,zz),(.195,.04,.916))
                _stripe(g,'steel',sign*1.283,zz,.159,.874,.002)
                _stripe(g,'ice' if i%4 else 'amber',sign*1.283,zz,.093,.772,.004)
                for end in [-1,1]:
                    _stripe(g,'nickel',sign*1.283,zz+end*.29,.132,.039,.005)
        if i%4==0 and k not in (0,count-1):
            # Paired restrained chevrons mark the outbound side of the path.
            for shift in [-.089,.089]:
                _arrow(g,-.644,zz+shift,.267,'ochre',True,.006)
                _arrow(g,.644,zz+shift,.267,'hull',False,.006)
        if k%4==3:
            for end in (-1,1):
                _stripe(g,'steel',0,zz+end*(d*.5-.067),1.72,.049,.005)
                for sign in [-1,1]:
                    _stripe(g,'ochre',sign*1.294,zz+end*(d*.5-.063),.26,.073,.005)
    for sign in [-1,1]:
        # Continuous dry service trunk, recessed and separated from the lane.
        g.box('steel',(1.75*sign,-.26,-length*.5),(.099,.32,length-.013))
        g.cyl('nickel',(1.66*sign,-.54,0),(1.66*sign,-.54,-length),.082,7)
        g.cyl('ink',(1.49*sign,-.659,0),(1.49*sign,-.659,-length),.063,7)
    steps=ceil(length/6.8)
    for k in range(steps):
        t=-(k+.5)*length/steps
        _pedestal(g,t,k%2==1)
        for sign in [-1,1]:
            g.box('steel',(sign*1.583,-.591,t-.481),(.38,.389,.129))
            g.box('ochre',(sign*1.741,-.537,t-.481),(.104,.216,.206))


def _railing(s,i,a,b):
    x,z=a;X,Z=b;w=hypot(X-x,Z-z)
    angle=degrees(atan2(z-Z,X-x))
    g=s.child('Guard %02d'%i,(x,0,z),(0,angle,0))
    g.solid('EVA guard %02d'%i,(w*.5,1.925,0),(w+.163,3.85,.312 if i<2 else .239))
    g.box('ink',(w*.5,.102,0),(w,.216,.208))
    g.box('steel',(w*.5,.181,.101),(w-.014,.047,.036))
    g.cyl('steel',(0,.52,0),(w,.52,0),.029,7)
    g.cyl('nickel',(0,.985,0),(w,.985,0),.042,9)
    n=max(1,round(w/(1.79 if i>=7 else 2.12)))
    step=w/n
    for j in range(1,n):
        t=j*step
        g.box('grey',(t,.561,0),(.086,.893,.089))
        g.box('steel',(t,.233,0),(.211,.279,.198))
        g.box('ink',(t,.962,0),(.187,.119,.134))
        g.box('ochre' if j%3 else 'hull',(t,.923,.01),(.118,.222,.141))
        if (i+j)%3==0:
            g.box('amber',(t,.946,.086),(.083,.042,.025))
            g.box('grey',(t,.552,0),(.139,.14,.131))
            g.box('ink',(t,.329,.082),(.144,.164,.087))
            g.box('lamp',(t,.293,.121),(.083,.046,.032))
        if j%2==1 and i<7:
            g.cyl('ochre',(t+.17,.985,0),(t+.49,.985,0),.045,9)
    # Two colour-coded removable cassettes per long section.
    if w>9:
        for q in [1,n-2]:
            if q<1: continue
            t=(q+.5)*step
            g.box('grey',(t,.352,-.043),(step-.16,.34,.133))
            g.box('hull',(t,.351,.032),(step-.23,.256,.054))
            g.box('teal',(t-.5*step+.267,.353,.064),(.25,.248,.016))
            for u in range(3):
                g.box('steel',(t+.19+.127*u,.352,.061),(.072,.16,.023))
            g.label('E%02d'%(i*10+(q%10)),(t-.133,.361,.069),.48,.176,m='ink')


def _corner(s,x,z,signal):
    s.box('steel',(x,.545,z),(.171,1.105,.171),b=.026)
    s.box('ink',(x,.172,z),(.256,.311,.256),b=.029)
    s.box('ochre',(x,.93,z),(.185,.243,.185))
    s.box('steel',(x,1.042,z),(.199,.062,.199))
    if signal:
        s.box('amber',(x,1.101,z),(.131,.065,.131),b=.017)
        s.box('ink',(x,1.159,z),(.153,.052,.153),b=.013)


def _tag(s,name,p,yaw,text,code,arrow=0):
    """Directional plate mounted between rails. Arrow -1 left, 1 right."""
    g=s.child(name,p,(0,yaw,0))
    g.box('steel',(0,.722,0),(2.09,.427,.129),b=.045)
    g.box('ink',(0,.718,.069),(2.01,.371,.061),b=.019)
    g.box('ochre',(-.799,.718,.101),(.374,.334,.013))
    g.label(code,(-.8,.727,.119),.307,.174,m='ink')
    g.label(text,(.058,.724,.116),1.133,.192,m='frost')
    for j in (-1,1):
        g.box('steel',(.859*j,.57,-.023),(.105,.832,.06))
        g.box('nickel',(.559*j,.877,.112),(.04,.04,.025))
    if arrow:
        for j in [-1,1]:
            g.box('amber',(.841,.726+j*.046,.122),(.153,.028,.024),
                  (0,0,-j*arrow*38))
        g.box('amber',(.773,.727,.122),(.241,.029,.023))


def _joint(s,tee):
    x=34.6;z=0 if tee else 32.
    g=s.child('Interchange' if tee else 'Turn',(x,0,z))
    g.box('deck',(0,-.054,0),(3.576,.108,3.576),b=.015)
    # Junction bearing pads prevent long open spans at turns.
    _pedestal(g,0,True)
    _ring(g,'ink',0,0,1.216,.167,40,.003)
    _ring(g,'ochre',0,0,1.212,.052,40,.004)
    for j in range(12):
        a=j*pi/6
        _line(g,'steel',1.32*sin(a),1.32*cos(a),1.42*sin(a),1.42*cos(a),.064,.004)
    _arrow(g,0,-.724,.752)
    _floor_word(g,'N',0,-.265,.28,.294)
    _floor_word(g,'VISTA',0,.167,1.39,.292)
    _floor_word(g,'24 M' if tee else '56 M',0,.568,.95,.19,'ochre')
    for yaw in ([90,180] if tee else [90]):
        q=g.child('Inbound '+str(yaw),(0,0,0),(0,yaw,0))
        _arrow(q,0,-1.46,.409,'aqua')
    for yaw in ([-90] if tee else [-90,180]):
        q=g.child('Bumper '+str(yaw),(0,0,0),(0,yaw,0))
        for t in [-1.,1.]:
            _stripe(q,'ink',t,-1.379,.822,.185,.003)
            for k in range(5):
                u=t+(k-2)*.15
                _line(q,'ochre',u-.054,-1.31,u+.055,-1.45,.074,.005)


def _chart(s):
    """A low, engraved chart on the west parapet. North lies to the right."""
    g=s.child('Pilot chart',(30.43,0,-26.54),(0,90,0))
    g.solid('Chart frame',(0,.541,-.014),(2.61,1.082,.66))
    for x in [-.924,.924]:
        g.box('steel',(x,.416,-.032),(.153,.832,.19),b=.027)
        g.cyl('nickel',(x,.197,-.27),(x,.73,.159),.044,8)
        g.box('ink',(x,.205,-.059),(.284,.274,.398),b=.041)
        g.box('ochre',(x,.583,-.031),(.16,.097,.214))
    panel=g.child('Bearing plot',(0,.857,.053),(-49,0,0))
    panel.box('hull',(0,0,0),(2.52,.68,.132),b=.044)
    panel.box('ink',(0,0,.066),(2.438,.603,.033),b=.011)
    panel.box('teal',(-.796,.203,.084),(.738,.125,.009))
    panel.label('07   OVERLOOK',(-.795,.205,.094),.688,.094,m='frost')
    panel.label('WEST VIEW',(-.787,.052,.094),.72,.119,m='warm')
    panel.label('DS 04    22 M',(-.79,-.088,.094),.703,.072,m='ice')
    panel.label('NORTH   >',(-.793,-.211,.094),.692,.063,m='frost')
    for x in [-1.207,-.392,1.207]:
        for y in [-.26,.26]:
            panel.cyl('nickel',(x,y,.081),(x,y,.098),.014,7)
    panel.box('steel',(-.389,0,.089),(.01,.478,.009))
    # Use a 1:87.7 reduced site drawing, matching station coordinates exactly.
    def pt(x,z):
        return (.269-.0114*z,.0114*(16-x))
    def bar(x,z,w,d,mat,t=.091):
        u,v=pt(x,z)
        panel.box(mat,(u,v,t),(.0114*d,.0114*w,.013))
    for j in range(7):
        panel.box('teal',(-.277+.18*j,0,.084),(.004,.487,.003))
    for k in range(3):
        panel.box('teal',(.294,-.18+.18*k,.084),(1.221,.004,.003))
    bar(15.,0,3.4,10,'grey')
    bar(10.3,0,14.6,9.8,'hull',.093)
    bar(11.5,32,4,10,'grey')
    bar(24,32,21,2.02,'ochre',.095)
    bar(34.6,4,2.03,56,'ochre',.095)
    bar(25.3,0,16.6,2.04,'ochre',.095)
    bar(19,-14,20,1.13,'grey')
    for x,z,r,mat in [(34.6,-24,.051,'orange'),(13,-24,.044,'teal'),(19,-14,.019,'ice')]:
        u,v=pt(x,z)
        panel.cyl(mat,(u,v,.097),(u,v,.109),r,12)
    panel.label('DS 04',(.553,.134,.101),.206,.056,m='ice')
    panel.label('ROVER',(.451,-.115,.104),.172,.045,m='frost')
    panel.label('OBS',(.267,.223,.104),.163,.056,m='frost')
    panel.label('07',(.543,-.211,.112),.071,.041,m='frost')
    panel.label('N',(.971,.129,.101),.153,.132,m='amber')
    panel.label('>',(1.097,.129,.101),.121,.121,m='amber')
    panel.box('grey',(.849,0,.089),(.011,.47,.009))
    panel.label('EVA',(.998,-.084,.102),.24,.079,m='frost')
    panel.label('EAST',(.998,-.193,.102),.24,.066,m='ice')


def _overlook(s):
    g=s.child('Survey disc',(34.5,0,-24.5))
    for ix in range(-3,4):
        for iz in range(-3,4):
            t=9/7
            m='grating' if max(abs(ix),abs(iz))==3 else 'deck'
            g.box(m,(ix*t,-.048,iz*t),(t-.026,.096,t-.026),b=.014)
            if m=='grating':
                for side in [-1,1]:
                    _stripe(g,'seal',ix*t+.49*side,iz*t+.49*side,.131,.062,.004)
    for j in [-1,1]:
        frame=g.child('Support '+str(j),(j*2.701,0,0))
        for z in [-3,3]:_pedestal(frame,z,True)
        frame.box('steel',(0,-.512,0),(.421,.251,8.81))
    for yaw in [0,90,180,270]:
        p=g.child('Edge '+str(yaw),(0,0,0),(0,yaw,0))
        for i in [-1,1]:
            _stripe(p,'ochre',i*2.91,-3.98,2.111,.071,.005)
            _stripe(p,'ink',i*2.91,-3.89,2.111,.06,.005)
            p.box('ink',(3.66*i,-.009,-3.74),(.261,.028,.42))
            _stripe(p,'ice',3.66*i,-3.74,.111,.31,.007)
        if yaw!=180:
            _stripe(p,'ochre',0,-3.98,3.7,.071,.005)
    # A painted azimuth rose is flush with the walking plane. Clockwise
    # bearings and N/E/S/W remain correct when the world is handed to Unity.
    _ring(g,'carbon',0,0,2.385,.472,96,.004)
    _ring(g,'hull',0,0,2.121,.041,96,.005)
    _ring(g,'steel',0,0,1.518,.038,80,.005)
    _ring(g,'ochre',0,0,2.67,.043,96,.005)
    _ring(g,'ink',0,0,.857,.116,56,.004)
    for k in range(72):
        a=k*pi/36;u=sin(a);v=-cos(a)
        inner=2.184 if k%9==0 else (2.257 if k%3==0 else 2.416)
        m='amber' if k==0 else ('ochre' if k%9==0 else 'frost')
        _line(g,m,inner*u,inner*v,2.566*u,2.566*v,.064 if k%3==0 else .028,.007)
    for i,direction in enumerate('NESW'):
        p=g.child('Cardinal '+direction,(0,0,0),(0,-90*i,0))
        _floor_word(p,direction,0,-1.825,.57,.422,'ochre' if i==0 else 'frost')
        _arrow(p,0,-2.956,.669,'ochre' if i==0 else 'grey')
        for sign in [-1,1]:
            _stripe(p,'grey',sign*.494,-1.76,.241,.035,.007)
    for i in [45,135,225,315]:
        p=g.child('Bearing '+str(i),(0,0,0),(0,-i,0))
        _floor_word(p,str(i).zfill(3),0,-1.839,.603,.184,'hull')
    _floor_word(g,'07',0,-.146,.89,.53,'ochre')
    _floor_word(g,'SURVEY',0,.279,.876,.135,'frost')
    # West and south-west sight lines to the relay and rover terminus.
    for a,title in [(268.67,'DS 04'),(215.54,'ROVER')]:
        p=g.child('Target '+title,(0,0,0),(0,-a,0))
        _floor_word(p,title,0,-3.455,1.16,.184,'frost')
        _stripe(p,'aqua',0,-3.685,1.19,.033,.009)
    _chart(s)
    _tag(s,'Vista identification',(34.51,0,-28.803),0,'OVERLOOK','07')
    _tag(s,'Return route',(38.793,0,-22.451),-90,'GALLERY','03',1)


def build(s):
    for args in DECKS:_deck(s,*args)
    # Eastbound sections, then the two sections leading north.
    _span(s,'South crossover',13.5,32,19.3,-90,0)
    _span(s,'Spur',18,0,14.8,-90,1)
    _span(s,'Meridian south',34.6,30.2,28.4,0,3)
    _span(s,'Meridian north',34.6,-1.8,18.2,0,5)
    _joint(s,False)
    _joint(s,True)
    _overlook(s)
    points=[]
    for i,(a,b) in enumerate(GUARDS):
        _railing(s,i,a,b)
        for p in (a,b):
            if p not in points:points.append(p)
    for x,z in points:
        if x>18:_corner(s,x,z,x>35 or z<-18)
    # Side plates are always outside the clear lane.
    for side in [-1,1]:
        for y in [.52,.985]:
            s.box('steel',(13.34,y,32+1.73*side),(.137,.121,.221))
    _tag(s,'Turn north',(36.191,0,31.89),-90,'VISTA 56 M','07',-1)
    _tag(s,'Spur east',(36.191,0,0),-90,'VISTA 24 M','07',-1)
    _tag(s,'Turn west',(34.59,0,33.597),180,'HAB 03','03',1)
    _tag(s,'Gallery approach',(30.17,0,1.602),180,'GALLERY','03',1)
    _tag(s,'South approach',(17.84,0,30.398),0,'EVA WALK','07',1)
    _tag(s,'Rover marker',(33.,0,-14),90,'ROVER','06')
    for i,(x,z,text) in enumerate([(15.88,32,'EAST WALK'),(20.21,0,'OVERLOOK')]):
        g=s.child('Threshold '+str(i),(x,0,z),(0,-90,0))
        _stripe(g,'ink',0,0,1.537,.841,.006)
        _stripe(g,'ochre',0,.322,1.487,.063,.007)
        _floor_word(g,text,0,-.037,1.341,.184)
        _arrow(g,0,-.737,.521,'ochre')
    # Route numbers on the broad centreline, clear of edge guidance.
    for i,z in enumerate([24.,9.,-7.,-17.]):
        _stripe(s,'teal',34.6,z,.983,.493,.006)
        _floor_word(s,str(round(z+24))+' M',34.6,z,.79,.225)


def verify(with_station=True):
    """Pure geometry test for this module, plus optional real station sockets.

    Checks analytic BoxCollider projections and swept route samples, including
    bends, side lanes, the survey chart and the rover viewpoint. This does not
    replace Unity/ClientSim testing.
    """
    from fabricate import Part
    from scipy.spatial.transform import Rotation
    root=Part()
    build(root)
    d=root.collect()
    cols=list(d['solids'])
    floors=[q for q in cols if 'floor' in q['name'].lower()]
    guards=[q for q in cols if q['name'].startswith('EVA guard')]
    assert len(floors)==4 and len(guards)==12
    assert all(abs(c['p'][1]+.5*c['size'][1])<1.e-6 for c in floors)
    assert all(abs(c['p'][1]-.5*c['size'][1])<1.e-6 and c['size'][1]>=3.85 for c in guards)
    assert len({q['name'] for q in cols})==len(cols)
    assert root.count()<60000
    verts=np.vstack([v for blocks in d['geometry'].values() for v,*_ in blocks])
    assert np.isfinite(verts).all()
    assert verts[:,1].min()<=-3.2
    rover_x=float(verts[(verts[:,2]>=-16.1)&(verts[:,2]<=-11.9),0].min())
    assert rover_x>=32.6
    assert verts[:,0].max()<=39.001 and verts[:,2].min()>=-29.001
    # Horizontal projection of the axis-aligned boxes and their yaws.
    def bounds(c):
        p=np.asarray(c['p'])
        R=Rotation.from_quat(c['q']).as_matrix()
        assert np.allclose(np.abs(R).max(axis=0),1)
        h=np.abs(R)@(np.asarray(c['size'])*.5)
        return p-h,p+h
    def joined(c,b):
        l,h=bounds(c);L,H=bounds(b)
        return (np.minimum(h,H)-np.maximum(l,L)>1.e-7).all()
    for i,(a,b) in enumerate(GUARDS):
        count=sum(joined(guards[i],q) for q in guards)-1
        assert count>=2-sum(p[0]<=18 for p in [a,b]),(guards[i]['name'],count)
    if with_station:
        import station
        out=Part()
        station.build(out)
        station_cols=out.collect()['solids']
        # Both sockets need a sealed side wall or a continuation of each guard.
        for k in [0,1,5,6]:
            assert any('floor' not in c['name'].lower() and c['p'][1]>.5
                       and joined(guards[k],c) for c in station_cols),('socket',k)
        cols.extend(station_cols)
    def emit(a,b):
        return np.linspace(a,b,1+ceil(hypot(b[0]-a[0],b[1]-a[1])/.05))
    routes=[]
    for offset in [-.92,0,.92]:
        x=34.6+offset
        routes.append(emit((12.35 if with_station else 13.5,32+offset),(x,32+offset)))
        routes.append(emit((17 if with_station else 18,offset),(x,offset)))
        routes.append(emit((x,32+offset),(x,-24.5)))
    loop=[(34.6,-24.5),(31.37,-24.5),(31.37,-27.79),(37.8,-27.79),
          (37.8,-21.23),(31.37,-21.23),(31.37,-24.5)]
    routes.extend(emit(a,b) for a,b in zip(loop,loop[1:]))
    routes.append(emit((34.6,-14),(33.61,-14)))
    points=np.vstack(routes)
    covered=np.zeros(len(points),bool)
    closest=np.inf
    for c in cols:
        p=np.asarray(c['p'])
        h=.5*np.asarray(c['size'])
        if p[1]-h[1]>=2.25 or p[1]+h[1]<-.035:continue
        R=Rotation.from_quat(c['q']).as_matrix()
        if not np.allclose(np.abs(R).max(axis=0),1):
            # The only non-cardinal supports must be outside the walk.
            assert p[0]+np.linalg.norm(h)<11 or p[2]<-30
            continue
        lo,hi=bounds(c)
        delta=np.maximum(0,np.maximum(lo[[0,2]]-points,points-hi[[0,2]]))
        rr=np.linalg.norm(delta,axis=1)
        if 'floor' in c['name'].lower() and abs(hi[1])<1.e-5:
            covered |= rr<=1.e-6
        elif hi[1]>.035 and lo[1]<2.25:
            assert rr.min()>=.45,(c['name'],points[rr.argmin()],rr.min())
            closest=min(closest,float(rr.min()))
    assert covered.all(),points[~covered][:4]
    return dict(module='viaduct',station=with_station,triangles=int(root.count()),
        floor_boxes=len(floors),guard_boxes=len(guards),guard_height_m=3.85,
        route_samples=len(points),max_sample_spacing_m=.05,minimum_clear_radius_m=round(closest,4),
        tested_height_m=2.25,minimum_rover_zone_mesh_x_m=round(rover_x,5))


if __name__=='__main__':
    import json
    print(json.dumps(verify(),indent=2))
