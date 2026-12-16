"""Kestrel 06 • mobile lunar maintenance unit.

Local +X is forward, +Z is starboard. A reversible electric drivetrain decelerates
at each end of its route, where a three-axis arm inspects the regolith. All
animation channels are absolute-time curves for independent VRChat playback.
"""
from math import sin, cos, radians, degrees, atan2, pi
import random

R = .66          # distance from axle to the tip of a grouser
TRACK = 1.255    # half the track width
GROUSERS = 28
# Each ramp lasts 3 s at 0.50 m/s^2, so it covers 2.25 m.
ARRIVAL = (32.0/1.5+1.5, 32.0/1.5+1.5+11.0+39.0)
A, B = ARRIVAL
DRIVE = [(0.,0.), (A-3,29.75), (A,32.), (A+11,32.), (A+14,29.75),
         (B-3,-19.75), (B,-22.), (B+11,-22.), (B+14,-19.75), (100.,0.)]
SPEED = [1.5,1.5,0.,0.,-1.5,-1.5,0.,0.,1.5,1.5]


def _plate(s,m,profile,z0,z1):
    """Extrude a convex CCW outline in XY, with planar face normals."""
    n = len(profile)
    points = [(x,y,z) for z in (z0,z1) for x,y in profile]
    tris = [(0,i+1,i) for i in range(1,n-1)]
    tris.extend((n,n+i,n+i+1) for i in range(1,n-1))
    for i in range(n):
        j = (i+1)%n
        tris.extend([(i,j,j+n),(i,j+n,i+n)])
    s.mesh(m,points,tris)


def _band(s,m,rin,rout,z0,z1,n=32):
    """Hollow alloy rim with a visible inner wall."""
    pts, faces = [], []
    for i in range(n):
        c,d = cos(2*pi*i/n),sin(2*pi*i/n)
        pts.extend((r*c,r*d,z) for r,z in ((rin,z0),(rout,z0),(rout,z1),(rin,z1)))
    for i in range(n):
        a,b = i*4, ((i+1)%n)*4
        for j in range(4):
            k = (j+1)%4
            faces.extend([(a+j,b+j,b+k),(a+j,b+k,a+k)])
    s.mesh(m,pts,faces)


def _wheel(parent,x,side,num):
    w = parent.child('Hub_%02d'%num,(x,R,side*TRACK))
    ratio = -degrees(1/R)
    w.animate('rz',[(t,dx*ratio) for t,dx in DRIVE],[v*ratio for v in SPEED])
    # The wheels have identical pitch but their axles are not one pitch apart.
    # Pre-phase each rim so its imprints coincide with the established ruts.
    w = w.child('Rim',(0,0,0),(0,0,(-degrees((x-5)/R))%(360/GROUSERS)))
    # A metallic spring tyre with paired offset grousers; no inflatable rubber.
    _band(w,'ink',.488,.625,-.213,.213,56)
    _band(w,'steel',.425,.501,-.177,.177)
    for h in [-1,1]:
        _band(w,'steel',.503,.542,.208*h-.011,.208*h+.011)
        _band(w,'steel',.590,.610,.214*h-.010,.214*h+.010)
    for i in range(GROUSERS):
        a = i*360/GROUSERS
        ar = radians(a)
        for h in [-1,1]:
            w.box('steel',(.642*cos(ar),.642*sin(ar),h*.110),
                  (.036,.047,.243),
                  _grouser_basis(ar,h))
        if i%2==0:
            w.box('steel',(.562*cos(ar),.562*sin(ar),side*.217),
                  (.055,.029,.014),(0,0,a+18))
    for i in range(8):
        a = i*45
        ar = radians(a)
        w.box('steel',(.303*cos(ar),.303*sin(ar),side*.099),
              (.31,.062,.111),(0,0,a-11))
        w.box('ink',(.302*cos(ar),.302*sin(ar),side*.156),
              (.17,.024,.009),(0,0,a-11))
        w.cyl('steel',(.143*cos(ar),.143*sin(ar),side*.178),
              (.143*cos(ar),.143*sin(ar),side*.204),.017,n=6)
    w.cyl('ink',(0,0,-.22*side),(0,0,.18*side),.188,20)
    w.cyl('steel',(0,0,side*.17),(0,0,side*.22),.111,16,.085)
    w.cyl('ink',(0,0,side*.218),(0,0,side*.224),.065,12)
    w.box('steel',(.024,0,side*.226),(.056,.017,.006))


def _grouser_basis(angle,h):
    # Rz(angle) @ Rx(22 degrees * h) keeps every bar tangent to its tread.
    c,d = cos(angle),sin(angle)
    e,f = cos(radians(22)),h*sin(radians(22))
    return ((c,-d*e,d*f),(d,c*e,-c*f),(0,f,e))


def _running_gear(s):
    s.box('carbon',(0,1.174,0),(5.78,.436,1.57),b=.135)
    s.box('grey',(-.05,1.01,0),(5.1,.22,1.64),b=.073)
    s.box('ink',(-.041,1.393,0),(5.93,.19,2.09),b=.052)
    s.box('steel',(-.041,1.491,0),(6.02,.09,2.14),b=.029)
    for k,h in enumerate((1,-1)):
        s.box('orange',(-.041,1.511,h*1.059),(5.81,.031,.041))
        for j,x in enumerate((-2.26,0,2.26)):
            _wheel(s,x,h,3*k+j+1)
            axle = (x,R,h*.997)
            s.cyl('ink',(x,R,h*.71),axle,.162,n=14)
            s.cyl('grey',(x,R,h*.893),(x,R,h*1.039),.199,n=12)
            for side in (1,-1):
                s.cyl('steel',axle,(x+side*.595,1.18,h*.833),.069,n=8)
                s.cyl('carbon',(x+side*.277,.903,h*.921),
                      (x+side*.57,1.172,h*.835),.106,n=10)
            # Split self-cleaning wheel guards with an amber alignment mark.
            for deg in (56,73,90,107,124):
                a = radians(deg)
                s.box('grey' if deg!=90 else 'hull',(x+.751*cos(a),R+.751*sin(a),h*1.25),
                      (.051,.226,.50),(0,0,deg))
                s.box('ink',(x+.745*cos(a),R+.745*sin(a),h*1.497),
                      (.08,.229,.031),(0,0,deg))
            s.box('amber',(x,R+.75,h*1.517),(.12,.034,.024))
            s.box('steel',(x,1.439,h*1.15),(.219,.041,.39))
            for sx in (-.071,.071):
                s.cyl('ink',(x+sx,1.456,h*1.248),(x+sx,1.479,h*1.248),.018,n=6)
        for x in (-1.14,1.14):
            s.box('grey',(x,.988,h*.89),(.676,.616,.333),b=.047)
            s.box('ink',(x,.983,h*1.072),(.577,.44,.059),b=.018)
            for j in range(5):
                s.box('steel',(x,.837+.072*j,h*1.106),(.491,.027,.043))
            s.pipe('ochre',[(x-.265,.839,h*1.086),(x-.265,.68,h*1.312),
                            (x+.265,.68,h*1.312),(x+.265,.839,h*1.086)],.028)


def _window_frame(s,m,outer,clear,z0,z1):
    """Extruded convex window ring. The bore is open through both skins."""
    assert len(outer)==len(clear)
    n=len(outer)
    z0,z1=sorted((z0,z1))
    vertices=[(x,y,z) for z in (z0,z1) for outline in (outer,clear) for x,y in outline]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        for a,b,c,d in ((i,j,j+2*n,i+2*n), (n+j,n+i,n*3+i,n*3+j),
                        (i,n+i,n+j,j), (2*n+i,2*n+j,3*n+j,3*n+i)):
            faces.extend([(a,b,c),(a,c,d)])
    s.mesh(m,vertices,faces)


def _cab_shell(s):
    """Hollow pressure shell, using separate wall skins around the actual openings."""
    # Both sides retain the original silhouette and canted nose. Above the sill,
    # segment 3 is deliberately absent along the centre section for the windscreen.
    contour=[(.207,1.536),(2.694,1.536),(3.003,1.79),(3.003,2.205),
             (2.510,3.005),(2.219,3.204),(.642,3.204),(.207,2.864)]
    inner=[(.285,1.611),(2.668,1.611),(2.928,1.825),(2.928,2.205),
           (2.431,3.005),(2.192,3.126),(.672,3.126),(.285,2.824)]
    # Section between sidewalls. Bevel-like returns terminate under the front seal.
    points=[(x,y,z) for z in (-.925,.925) for outline in (contour,inner) for x,y in outline]
    faces=[]
    for i in (4,5,6,7,0,1,2):
        j=(i+1)%8
        for a,b,c,d in ((i,j,j+16,i+16),(j+8,i+8,i+24,j+24),
                        (i,i+8,j+8,j),(i+16,j+16,j+24,i+24)):
            faces.extend([(a,b,c),(a,c,d)])
    for a,b,c,d in [(3,11,27,19),(12,4,20,28)]:
        faces.extend([(a,b,c),(a,c,d)])
    s.mesh('hull',points,faces)

    # Split side panel at the B pillar. A hand-built annulus around each window
    # preserves the true shape even where the outer contour has additional corners.
    rear=[(.634,2.389),(1.301,2.389),(1.301,2.841),(.891,2.841),(.634,2.625)]
    front=[(1.629,2.294),(2.817,2.294),(2.42,2.956),(1.629,2.956)]
    back_cut=[(.608,2.368),(1.327,2.368),(1.327,2.861),(.885,2.861),(.608,2.635)]
    fore_cut=[(1.602,2.27),(2.853,2.27),(2.434,2.977),(1.602,2.977)]
    profile=[contour[0],(1.527,1.536),*contour[1:6],(1.527,3.204),*contour[6:]]
    vertices=profile+back_cut+fore_cut
    count=len(vertices)
    for h in (-1,1):
        z0,z1=sorted((.925*h,.994*h))
        points=[(x,y,z) for z in (z0,z1) for x,y in vertices]
        faces=[]
        for outside,inside in (([0,1,7,8,9],[10,11,12,13,14]),
                               ([1,2,3,4,5,6,7],[15,16,16,16,17,18,18])):
            for i in range(len(outside)):
                j=(i+1)%len(outside)
                a,b,c,d=outside[i],outside[j],inside[j],inside[i]
                faces.extend([(a,c,b),(a+count,b+count,c+count)])
                if c!=d:
                    faces.extend([(a,d,c),(a+count,c+count,d+count)])
        for start,n in ((0,10),(10,5),(15,4)):
            for i in range(n):
                a,b=start+i,start+(i+1)%n
                if start:
                    a,b=b,a
                faces.extend([(a,b,b+count),(a,b+count,a+count)])
        s.mesh('hull',points,faces)
        def frame(m,outer,opening,d,t):
            _window_frame(s,m,outer,opening,h*d,h*(d+t))
        frame('ink',[(.45,1.684),(1.49,1.684),(1.49,3.058),(.803,3.058),(.45,2.756)],back_cut,.994,.030)
        frame('frost',[(.493,1.728),(1.448,1.728),(1.448,3.014),(.83,3.014),(.493,2.733)],back_cut,1.024,.033)
        frame('ink',[(.584,2.34),(1.351,2.34),(1.351,2.887),(.874,2.887),(.584,2.641)],rear,1.057,.028)
        frame('ink',[(1.559,2.212),(2.962,2.212),(2.457,3.031),(1.559,3.031)],front,.994,.022)
        frame('ink',[(.576,2.338),(1.364,2.338),(1.364,2.896),(.868,2.896),(.576,2.648)],rear,.908,.017)
        frame('ink',[(1.572,2.242),(2.887,2.242),(2.447,3.0),(1.572,3.0)],front,.908,.017)
        # One glass surface per aperture, avoiding duplicate transparency passes.
        for aperture,depth in ((rear,1.068),(front,1.006)):
            n=len(aperture)
            glass=[(x,y,h*depth) for x,y in aperture]
            tris=[(0,i,i+1) if h>0 else (0,i+1,i) for i in range(1,n-1)]
            s.mesh('glass',glass,tris)

    slope=degrees(atan2(.493,.8))
    pane=s.child('Windscreen',(2.7565,2.605,0),(0,0,slope))
    for side in (1,-1):
        pane.box('ink',(0,side*.422,0),(.135,.108,1.987),b=.014)
        pane.box('ink',(0,0,side*.934),(.135,.747,.12),b=.016)
        pane.box('steel',(-.065,side*.374,0),(.013,.026,1.76))
        lo,hi=sorted((side*.04,side*.876))
        pane.mesh('glass',[(.046,-.371,lo),(.046,.371,lo),
                           (.046,.371,hi),(.046,-.371,hi)],[(0,1,2),(0,2,3)])
        pane.box('nickel',(.075,.073,side*.894),(.028,.597,.021))
        pane.box('grey',(.081,-.332,side*.466),(.051,.029,.736))
        pane.box('ink',(.068,-.351,side*.794),(.074,.072,.073),b=.009)
    pane.box('ink',(0,0,0),(.136,.754,.097),b=.012)
    pane.box('hull',(.097,0,0),(.104,.826,.085),b=.026)
    pane.box('ink',(.125,.43,0),(.336,.069,2.156),b=.029)
    pane.box('orange',(.26,.435,0),(.081,.054,2.132),b=.016)


def _pilot_seat(s):
    """Empty suspension seat: restrained harness, lumbar pads and egress grip."""
    chair=s.child('Pilot seat',(1.515,1.611,.362))
    for h in (-1,1):
        chair.box('steel',(0,.027,h*.197),(.932,.054,.063),b=.012)
        chair.box('grey',(-.042,.064,h*.197),(.505,.047,.064))
        chair.cyl('steel',(-.23,.074,h*.176),(.13,.262,h*.176),.024,n=8)
        chair.cyl('ink',(.175,.074,h*.201),(-.201,.261,h*.201),.031,n=8)
    chair.box('carbon',(-.025,.266,0),(.581,.086,.528),b=.035)
    chair.box('teal',(.011,.357,0),(.574,.132,.486),b=.056)
    for h in (-1,1):
        chair.box('ink',(.013,.397,h*.237),(.53,.113,.088),b=.033)
        chair.box('grey',(-.13,.48,h*.302),(.063,.29,.05),b=.019)
        chair.box('carbon',(-.028,.642,h*.306),(.357,.076,.078),b=.028)
        chair.box('orange',(.106,.655,h*.306),(.048,.055,.085),b=.01)
    spine=chair.child('Recline',(-.239,.35,0),(0,0,11))
    spine.box('hull',(-.053,.38,0),(.118,.87,.552),b=.046)
    spine.box('ink',(-.057,.707,0),(.124,.229,.572),b=.053)
    for y in (.146,.312,.478,.644):
        spine.box('teal',(.037,y,0),(.146,.156,.414),b=.041)
    for h in (-1,1):
        spine.box('ink',(.038,.401,h*.235),(.18,.654,.082),b=.034)
        spine.cyl('nickel',(-.034,.73,h*.115),(-.034,.901,h*.115),.019,n=8)
        spine.box('ochre',(.119,.423,h*.142),(.02,.709,.052),(h*-4,0,0),b=.008)
        spine.box('steel',(.134,.527,h*.136),(.039,.067,.077),b=.011)
        spine.box('ink',(.032,.778,h*.118),(.218,.046,.082))
    spine.box('carbon',(.003,.919,0),(.21,.213,.422),b=.062)
    spine.box('teal',(.068,.915,0),(.158,.176,.354),b=.062)
    spine.box('orange',(-.104,.902,0),(.014,.037,.286))
    # Buckled lap belt lies across the unoccupied cushion.
    chair.box('ochre',(-.037,.431,0),(.052,.012,.429))
    chair.box('grey',(-.037,.439,-.031),(.076,.031,.075),b=.01)
    chair.box('orange',(-.04,.458,-.031),(.036,.008,.04))
    chair.pipe('ochre',[(-.375,.752,.259),(-.436,.752,.342),(-.49,1.026,.342),
                         (-.435,1.026,.239)],.016,n=6)
    # Folded analyst station opposite the pilot.
    s.box('grey',(1.216,1.88,-.625),(.596,.464,.56),b=.047)
    s.box('ink',(1.216,2.128,-.625),(.616,.065,.585),b=.021)
    for i in range(5):
        s.box('steel',(1.225,1.76+.059*i,-.339),(.434,.023,.029))
    s.box('orange',(1.54,1.942,-.596),(.044,.085,.346),b=.017)
    for x in (1.02,1.424):
        s.box('hull',(x,2.149,-.644),(.041,.045,.439))


def _console(s):
    """Raised flight deck with independently legible service and telemetry panels."""
    s.box('ink',(2.685,1.901,0),(.461,.541,1.803),b=.061)
    s.box('carbon',(2.57,2.174,0),(.647,.131,1.804),b=.042)
    s.box('steel',(2.239,2.181,0),(.028,.041,1.757))
    s.box('warm',(2.307,2.102,0),(.043,.021,1.445))
    for z in (.249,.475):
        s.box('steel',(2.361,1.733,z),(.203,.043,.154),(0,0,33),b=.011)
        for i in range(4):
            s.box('carbon',(2.312+i*.032,1.729+i*.021,z),(.022,.018,.11),(0,0,33))
    # A controlled, low-light operator display viewed over the pilot's shoulder.
    for j,z in enumerate((-.479,.389)):
        panel=s.child('Console '+str(j),(2.467,2.338,z),(0,0,-18))
        panel.box('ink',(0,0,0),(.124,.364,.613),b=.033)
        panel.box('visor',(-.068,.009,0),(.023,.262,.532),b=.01)
        panel.box('grey',(.064,0,0),(.024,.269,.522),b=.009)
        panel.box('ochre',(.079,.069,.014),(.011,.032,.417))
        for i in range(5):
            panel.box('carbon',(.08,-.043+i*.016,.012),(.012,.008,.296))
        panel.label(('TRAVERSE','E 06')[j],(-.082,.086,-.072),.318,.059,(0,-90,0),'ice')
        for i in range(8):
            h=.026+.062*(.5+.5*sin(i*1.169+j*3))
            panel.box('aqua' if i<6 else 'amber',(-.081,-.087+h*.5,-.181+.041*i),(.004,h,.028))
        panel.box('ice',(-.081,-.017,.179),(.006,.154,.009))
        for i in range(3):
            panel.box('warm',(-.067,-.148,.107+.046*i),(.013,.013,.027))
        for h in (-1,1):
            panel.cyl('steel',(-.053,-.145,h*.265),(-.078,-.145,h*.265),.019,n=8)
    # Outboard inclination display visible from the gallery.
    s.box('ink',(2.469,2.327,.731),(.386,.247,.059),(0,0,-18),b=.018)
    s.box('visor',(2.469,2.327,.764),(.319,.179,.011),(0,0,-18))
    s.label('NAV',(2.445,2.377,.773),.156,.052,(0,0,-18),'ice')
    for i in range(6):
        s.box('aqua' if i<4 else 'amber',(2.353+i*.04,2.327-i*.013,.774),
              (.028,.019,.006),(0,0,-18))
    # Split steering yoke and a guarded manual control lever.
    s.cyl('grey',(2.306,2.158,.36),(2.08,2.277,.36),.046,n=10)
    s.box('grey',(2.091,2.276,.36),(.064,.057,.418),b=.016)
    for h in (-1,1):
        s.box('carbon',(2.066,2.322,.36+.2*h),(.061,.159,.054),(0,0,17),b=.021)
        s.box('orange',(2.047,2.395,.36+.2*h),(.042,.028,.039))
    s.box('carbon',(1.954,1.953,-.113),(.385,.634,.229),b=.043)
    s.box('grey',(1.954,2.274,-.113),(.371,.039,.205))
    s.cyl('steel',(1.89,2.283,-.113),(1.858,2.431,-.113),.018,n=8)
    s.box('ink',(1.846,2.446,-.113),(.078,.073,.114),b=.025)
    s.box('amber',(2.052,2.298,-.109),(.063,.013,.116))


def _backplane(s):
    """Rear service bay and protected umbilicals, clear of both egress hatches."""
    s.box('ink',(.32,2.227,0),(.074,1.18,1.785),b=.032)
    for z in (-.607,.023,.608):
        s.box('grey',(.406,2.188,z),(.136,.874,.523),b=.024)
        s.box('carbon',(.492,2.22,z),(.056,.565,.449),b=.024)
        for i in range(6):
            s.box('steel',(.518,2.125+.051*i,z),(.035,.017,.332))
        for i in range(4):
            s.box('aqua' if i<3 else 'amber',(.523,2.003,z-.134+.083*i),(.014,.031,.052))
        s.box('orange',(.492,2.556,z),(.051,.056,.371))
    for h in (-1,1):
        for j,m in enumerate(('ochre','carbon','steel','orange')):
            z=h*(.732-.076*j)
            y=2.759+.032*j
            x=.485+.037*j
            s.pipe(m,[(.424,2.598,z),(x,2.722,z),(.725,y,z),(.843,y,z),
                      (.91,y-.033,z),(.983,2.631,z),(.983,2.12,z)],.018,n=6)
        for y in (2.284,2.539):
            s.box('ink',(.983,y,.618*h),(.065,.032,.332),b=.011)
        # Support behind the loom prevents an unsupported cable end.
        s.box('grey',(.915,1.894,.62*h),(.232,.484,.441),b=.032)
        s.box('grey',(1.571,3.097,.627*h),(1.153,.049,.123),b=.018)
        s.box('ice',(1.571,3.066,.627*h),(1.058,.016,.069))
        s.box('ink',(.744,3.077,.463*h),(.13,.113,.569),b=.019)
        s.box('warm',(.744,3.016,.463*h),(.099,.021,.534))
    # The reading light travels with the cabin, in the same local reference
    # frame as the seat. Its falloff stays within the vehicle.
    s.light((1.862,2.916,.217),'#D4ECFF',1.8,1.82)
    s.box('steel',(1.862,3.073,.217),(.231,.128,.174),b=.023)
    s.box('ice',(1.862,3.002,.217),(.165,.019,.116))
    # Centreline overhead service strip.
    s.box('ink',(1.51,3.083,0),(1.491,.113,.391),b=.041)
    for j in range(6):
        s.box('grey',(1.054+j*.133,3.025,0),(.082,.036,.154))
    for z in (-.136,.136):
        s.box('amber',(1.877,3.025,z),(.369,.017,.013))


def _cabin(s):
    _cab_shell(s)
    crew=s.child('Pressure cabin',(0,0,0))
    _pilot_seat(crew)
    _console(crew)
    _backplane(crew)
    s.box('ink',(1.515,3.222,0),(1.614,.166,1.819),b=.07)
    s.box('frost',(1.515,3.295,0),(1.501,.111,1.75),b=.045)
    for i in range(6):
        s.box('grey',(1.045+i*.137,3.352,0),(.045,.022,1.368))
    for h in (1,-1):
        # Side pressure hatches, complete with frame seals, hinge pins and grab bars.
        def slab(m,prof,d,t):
            _plate(s,m,prof,min(h*d,h*(d+t)),max(h*d,h*(d+t)))
        slab('orange',[(.492,1.795),(1.449,1.795),(1.449,2.15),(.492,2.15)],1.056,.01)
        s.box('steel',(2.058,2.618,h*1.033),(.055,.755,.047),(0,0,-8))
        for y in (1.788,2.587):
            s.cyl('steel',(.463,y,h*1.069),(.463,y+.134,h*1.069),.037,8)
        s.pipe('ink',[(1.101,2.229,h*1.045),(1.101,2.229,h*1.128),
                     (1.341,2.229,h*1.128),(1.341,2.229,h*1.045)],.019,8)
        r = (0,0,0) if h==1 else (0,180,0)
        s.label('06',(.975,1.973,h*1.069),.607,.288,r,'frost')
        s.label('KESTREL',(2.112,1.943,h*1.0),1.028,.181,r,'ink')
        s.label('FIELD SERVICE',(2.127,1.762,h*1.0),1.064,.087,r,'ink')
        s.box('teal',(2.764,1.937,h*1.002),(.104,.419,.016),(0,0,-19))
        s.box('teal',(2.896,1.975,h*1.002),(.04,.352,.016),(0,0,-19))
        s.box('ink',(3.031,1.956,h*.728),(.176,.266,.461),b=.051)
        for dz in (-.084,.084):
            s.cyl('steel',(3.115,1.958,h*.728+dz),(3.152,1.958,h*.728+dz),.071,12)
            s.cyl('ice',(3.152,1.958,h*.728+dz),(3.161,1.958,h*.728+dz),.056,12)
        s.box('amber',(3.075,1.955,h*.963),(.068,.115,.028))
        s.box('steel',(2.956,1.419,h*.846),(.341,.151,.245),b=.039)
        # Crew foothold and portal seal indicators.
        s.pipe('ochre',[(.747,1.495,h*1.033),(.747,1.368,h*1.287),
                          (1.365,1.368,h*1.287),(1.365,1.495,h*1.033)],.024,8)
        s.box('grating',(1.054,1.37,h*1.223),(.425,.035,.179),b=.012)
        s.box('ink',(.314,2.353,h*.999),(.099,.251,.041),b=.015)
        for j in range(3):
            s.box('aqua' if j==2 else 'steel',(.314,2.29+.062*j,h*1.028),
                  (.06,.021,.015))
        for x in (.617,1.355):
            for y in (1.766,2.179):
                s.cyl('steel',(x,y,h*1.054),(x,y,h*1.071),.018,6)
        s.box('grey',(1.974,3.102,h*.996),(.633,.068,.026),b=.011)
        for dx in (-.221,.221):
            s.cyl('ink',(1.974+dx,3.102,h*1.004),(1.974+dx,3.102,h*1.017),.019,n=8)
        for x in (.55,1.042,1.541,2.026,2.496):
            s.cyl('grey',(x,1.612,h*.992),(x,1.612,h*1.005),.015,6)
        # Low-profile roof grab rail.
        s.pipe('steel',[(1.044,3.309,h*.779),(1.044,3.436,h*.779),
                        (1.918,3.436,h*.779),(1.918,3.309,h*.779)],.018,8)
        s.cyl('ink',(1.186,3.436,h*.779),(1.635,3.436,h*.779),.025,8)
    s.box('carbon',(3.037,1.944,0),(.111,.271,.808),b=.038)
    for i in range(4):
        s.box('grey',(3.094,1.846+.065*i,0),(.031,.032,.714))
    s.pipe('ochre',[(2.923,1.351,-.905),(3.159,1.47,-.905),
                    (3.159,1.47,-.12),(3.056,1.282,-.12)],.043,10)
    # Star tracker and hazard beacon on the roof.
    s.box('grey',(2.105,3.385,0),(.295,.127,.738),b=.042)
    s.box('ink',(2.196,3.409,0),(.168,.159,.674),b=.064)
    for z in (-.218,.218):
        s.cyl('nickel',(2.237,3.413,z),(2.313,3.413,z),.065,12)
        s.cyl('visor',(2.298,3.413,z),(2.336,3.413,z),.051,12)
    s.cyl('carbon',(.81,3.291,.622),(.81,3.441,.622),.095)
    s.cyl('amber',(.81,3.434,.622),(.81,3.561,.622),.079)
    s.cyl('steel',(.81,3.561,.622),(.81,3.575,.622),.087)


def _rack(s):
    """Removable foil-wrapped instruments, pressure vessels and radiator."""
    s.box('ink',(-1.415,1.71,0),(2.975,.398,1.949),b=.069)
    s.box('gold',(-2.199,2.247,0),(1.288,1.273,1.824),b=.137)
    s.box('carbon',(-.712,2.082,0),(1.435,.827,.845),b=.095)
    for side in (1,-1):
        z = side*.955
        for i in range(3):
            x = -.226-i*.455
            # Wrapped, capped cylinders retained by metal straps.
            s.cyl('gold',(x,1.905,.671*side),(x,2.61,.671*side),.201,16)
            for y in (1.905,2.61):
                s.ball('grey',(x,y,.671*side),(.399,.255,.399))
                s.cyl('steel',(x,y-.039,.671*side),(x,y+.039,.671*side),.214,16)
            s.cyl('ink',(x,2.697,.671*side),(x,2.81,.671*side),.061,10)
            s.pipe('steel',[(x,2.807,.671*side),(x,2.871,.671*side),
                            (x,2.871,.346*side),(x,2.45,.346*side)],.034)
        for y in (1.675,2.583):
            s.box('grey',(-2.21,y,z),(1.27,.079,.099),b=.015)
        for x in (-2.732,-2.18,-1.629):
            s.box('steel',(x,2.193,z),(.055,1.141,.068),b=.018)
        s.box('hull',(-2.452,2.187,z),(.437,.564,.051),b=.021)
        s.box('ink',(-2.452,2.175,side*.984),(.312,.333,.021))
        for j in range(5):
            s.box('steel',(-2.452,2.055+.06*j,side*.998),(.269,.028,.014))
        s.box('orange',(-2.462,2.412,side*.987),(.306,.045,.012))
        for x in (-2.91,-1.449,.06):
            s.box('hull',(x,2.211,z),(.098,1.343,.129),b=.03)
            s.box('ink',(x,2.741,z),(.139,.104,.161),b=.017)
        s.pipe('ochre',[(.023,1.558,side*1.019),(.023,1.941,side*1.071),
                         (-1.405,1.941,side*1.071),(-1.405,1.558,side*1.019)],.031)
        s.pipe('steel',[(-2.911,2.692,z),(-2.911,2.927,z),
                        (.06,2.927,z),(.06,2.586,z)],.044)
        s.box('carbon',(-2.976,1.694,side*.665),(.136,.223,.492),b=.047)
        s.box('alert',(-3.044,1.704,side*.665),(.032,.077,.324),b=.01)
        s.box('amber',(-2.977,1.694,side*.994),(.104,.053,.028))
        for j in range(5):
            s.box('ochre',(-1.281+.249*j,1.67,side*.979),(.104,.162,.023),
                  (0,0,-28))
        s.box('teal',(-1.125,2.405,side*.877),(.216,.099,.025))
        # Protected test-port feed and segmented thermal shields.
        s.pipe('carbon',[(-1.56,1.804,side*.97),(-1.774,1.89,side*1.046),
                         (-1.774,2.413,side*1.046),(-1.991,2.474,side*1.046),
                         (-1.991,2.692,side*1.046),(-1.832,2.761,side*.943)],.028)
        for y in (2.053,2.269):
            s.box('steel',(-1.774,y,side*1.028),(.092,.034,.114),b=.009)
        for y in (2.007,2.576):
            s.box('steel',(-1.543,y,side*1.001),(.178,.128,.052),b=.021)
            s.cyl('ink',(-1.543,y,side*1.019),(-1.543,y,side*1.061),.045,n=10)
            s.cyl('ochre',(-1.543,y,side*1.051),(-1.543,y,side*1.069),.025,n=6)
        # Hinged radiator, latched in transit.
        s.cyl('grey',(-2.918,2.681,side*.83),(-2.918,2.681,side*.42),.07)
        s.pipe('grey',[(-2.865,1.312,side*.838),(-3.112,1.312,side*.838),
                       (-3.112,2.724,side*.838),(-2.845,2.724,side*.838)],.045)
    s.box('ink',(-2.916,2.241,0),(.079,.774,1.4),b=.029)
    for j in range(10):
        s.box('nickel',(-2.969,1.951+.067*j,0),(.081,.024,1.203),(0,0,23))
    s.box('hull',(-1.456,2.962,0),(2.963,.11,1.788),b=.044)
    s.box('ink',(-1.456,3.017,0),(2.876,.045,1.655))
    for j in range(8):
        for k in range(4):
            s.box('blue',(-2.696+j*.354,3.041,-.611+.404*k),
                  (.336,.011,.384))
    for x in (-2.814,-1.497,-.091):
        s.box('steel',(x,3.039,0),(.037,.068,1.853))
    # Whip receiver and a separated, shielded patch antenna.
    s.cyl('ink',(-2.809,2.774,.924),(-2.809,3.202,.924),.078)
    s.cyl('nickel',(-2.809,3.153,.924),(-2.809,3.743,.924),.024,8,.011)
    s.ball('orange',(-2.809,3.741,.924),(.051,.074,.051),8,4)
    s.cyl('grey',(-1.509,3.05,.028),(-1.509,3.202,.028),.084)
    s.cyl('hull',(-1.509,3.172,.028),(-1.509,3.261,.028),.216,16,.175)
    s.ball('frost',(-1.509,3.25,.028),(.34,.185,.34),16,6)


def _inspect_curve(degrees_to_sweep):
    keys = [(0.,0.)]
    for t in ARRIVAL:
        for dt,mul in ((.6,0.),(3.7,1.),(5.3,.92),(6.8,1.),(10.3,0.)):
            keys.append((t+dt,mul*degrees_to_sweep))
    return keys+[(100.,0.)]


def _joint(s,mat,radius,width):
    s.cyl(mat,(0,0,-width),(0,0,width),radius,n=16)
    for h in (1,-1):
        s.cyl('ink',(0,0,h*width),(0,0,h*(width+.026)),radius*.72,n=14)
        s.cyl('steel',(0,0,h*(width+.023)),(0,0,h*(width+.041)),radius*.43,n=12)


def _probe(s):
    # Wrist counter-rotates to keep the instrument nadir-pointing.
    s.box('ink',(3.047,1.33,.276),(.41,.35,.489),b=.067)
    root = s.child('Inspection',(3.166,1.349,.276))
    shoulder = root.child('Elevation',(0,0,0))
    shoulder.animate('rz',_inspect_curve(-63.5))
    boom = shoulder.child('Link_1',(0,0,0),(0,0,87))
    _joint(boom,'grey',.154,.184)
    boom.box('orange',(.472,0,0),(.836,.173,.214),b=.041)
    boom.box('hull',(.418,0,.104),(.413,.104,.041),b=.015)
    for h in (-1,1):
        boom.cyl('ink',(.128,h*.099,0),(.827,h*.099,0),.039,n=8)
        boom.cyl('steel',(.103,h*.099,0),(.487,h*.099,0),.056,n=8)
    elbow = shoulder.child('Reach',(.93*cos(radians(87)),.93*sin(radians(87)),0))
    elbow.animate('rz',_inspect_curve(77))
    stick = elbow.child('Link_2',(0,0,0),(0,0,-78))
    _joint(stick,'ochre',.131,.154)
    # Twin links flank the boom when it folds against the hull.
    for h in (-1,1):
        stick.box('grey',(.585,0,h*.141),(1.108,.118,.071),b=.027)
        stick.box('ochre',(.608,0,h*.166),(.521,.084,.031),b=.011)
        stick.cyl('steel',(.094,0,h*.192),(1.13,0,h*.192),.021,8)
    stick.pipe('ink',[(.117,.072,.109),(.248,.088,.19),(.404,.088,.19),
                      (.664,.074,.179),(.997,.074,.179),(1.174,.072,.119)],.016,n=6)
    for x in (.286,.984):
        stick.box('grey',(x,.073,.181),(.044,.075,.066),b=.011)
    wrist = elbow.child('Level',(1.2*cos(radians(-78)),1.2*sin(radians(-78)),0))
    wrist.animate('rz',_inspect_curve(-13.5))
    head = wrist.child('Optics',(0,0,0),(0,0,-90))
    _joint(head,'grey',.079,.122)
    head.box('gold',(.116,0,0),(.159,.205,.198),b=.05)
    head.cyl('ink',(.18,0,0),(.278,0,0),.088,12,.072)
    head.cyl('aqua',(.241,0,0),(.259,0,0),.091,12)
    head.cyl('visor',(.276,0,0),(.299,0,0),.049,12)


def _tracks(s):
    """Disturbed soil in the prepared lane. The chevrons match the tread pitch."""
    rnd = random.Random(68499)
    pitch = 2*pi*R/GROUSERS
    count = int(29.26/pitch)
    for side in (1,-1):
        z = -14+side*TRACK
        base,faces = [],[]
        # Irregular edges to the compacted strip, faded by the terrain texture.
        for i in range(-count-1,count+2,2):
            k = len(base)
            for h in (-1,1):
                base.append((i*pitch,-2.596,z+h*rnd.uniform(.22,.263)))
            if k:
                faces.extend([(k-2,k-1,k),(k-1,k+1,k)])
        s.mesh(('regolith','#76716d'),base,faces)
        tris,points = [],[]
        for i in range(-count,count+1):
            x = i*pitch + .045 + rnd.uniform(-.003,.003)
            # Local tread centre leads the edges by 9 cm in the direction of travel.
            for h in (-1,1):
                k = len(points)
                w = rnd.uniform(.02,.029)
                dz = rnd.uniform(.197,.226)*h
                points += [(x-w,-2.593,z),(x+w,-2.593,z),
                           (x-.089-w,-2.593,z+dz),(x-.089+w,-2.593,z+dz)]
                if h > 0:
                    tris.extend([(k,k+2,k+1),(k+1,k+2,k+3)])
                else:
                    tris.extend([(k,k+1,k+2),(k+1,k+3,k+2)])
        s.mesh(('regolith','#635f5c'),points,tris)


def build(s):
    """Build the route at grade, then the vehicle in its own local frame."""
    _tracks(s)
    unit = s.child('Kestrel_06',(-5.,-2.60,-14.))
    unit.animate('x',DRIVE,SPEED)
    _running_gear(unit)
    _cabin(unit)
    _rack(unit)
    _probe(unit)


def self_test():
    """Check the source geometry and authored curves without requiring Unity."""
    from fabricate import Part
    from scipy.interpolate import CubicHermiteSpline
    import numpy as np

    root=Part()
    build(root)
    data=root.collect()
    body=data['kids'][0]
    hubs=body['kids'][:6]
    shoulder=body['kids'][6]
    elbow=shoulder['kids'][0]
    wrist=elbow['kids'][0]
    nodes=[body]+hubs+[shoulder,elbow,wrist]
    t=np.linspace(0,100,24001)

    def channels(node):
        anim=node['anim']
        x,y=np.asarray(anim['keys']).T
        tangents=anim['mode'] if anim['mode']!='ease' else np.zeros_like(y)
        spline=CubicHermiteSpline(x,y,tangents)
        assert x[-1]==100 and abs(y[-1]-y[0])<1.e-10
        assert abs(spline(0,1)-spline(100,1))<1.e-9
        assert np.allclose(node['q'],[0.,0.,0.,1.])
        return spline(t),spline(t,1)

    dx,speed=channels(body)
    x=dx+body['p'][0]
    assert np.max(abs(speed))<1.50001 and np.allclose([x.min(),x.max()],[-27,27])
    slip=max(float(np.max(np.abs(dx+R*np.radians(channels(h)[0])))) for h in hubs)
    assert slip<1.e-8
    a,b,c=(channels(j)[0] for j in [shoulder,elbow,wrist])
    tilt=float(np.max(np.abs(a+b+c)))
    assert tilt<1.e-8
    assert np.max(abs(speed[a!=0])) < 1.e-7

    def vertices(node):
        return np.concatenate([v for group in node['geometry'].values() for v,_,_,_ in group])

    # The tip is the bottom of the real sensor mesh at the levelled pivot.
    clearance=(shoulder['p'][1]+.93*np.sin(np.radians(87+a))+
               1.2*np.sin(np.radians(-78+a+b))+vertices(wrist)[:,1].min())
    assert clearance.min()>.32
    angle=np.linspace(0,2*pi/GROUSERS,145)
    gaps=[]
    for hub in hubs:
        v=vertices(hub)
        gaps.append((v[:,0,None]*np.sin(angle)+v[:,1,None]*np.cos(angle)+R).min(axis=0))
    assert np.min(gaps)>-.004 and np.max(gaps)<.001

    for part in [data]+nodes:
        for group in part['geometry'].values():
            for v,tr,uv,n in group:
                assert np.all(np.isfinite(v))
                p,q,r=v[tr].transpose(1,0,2)
                assert np.all(np.linalg.norm(np.cross(q-p,r-p),axis=1)>1.e-10)
    return dict(stage='source',samples=len(t),triangles=root.count(),channels=len(nodes),
                loop_s=100,range_x_m=[float(x.min()),float(x.max())],
                max_speed_mps=round(float(np.max(abs(speed))),8),
                max_wheel_slip_m=slip,max_tip_tilt_deg=tilt,
                min_tip_clearance_m=round(float(clearance.min()),5),
                tread_contact_mm=[round(float(np.min(gaps)*1000),4),round(float(np.max(gaps)*1000),4)])


if __name__=='__main__':
    import json
    print(json.dumps(self_test(),indent=2))
