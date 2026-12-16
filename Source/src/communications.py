"""Terminator City • DS-04 tracking station.

The elevation bearing is the origin of the moving reflector. Its optical
axis is local +Z. The reflector is a paraboloid of revolution, with the
feed at its focus. Motors have independent azimuth and elevation axes.
All geometry is in metres. No prefab, physics or running script required.
"""
from math import cos, sin, sqrt, tau

R = 4.47
F = 3.30
OFFSET = .88
PIVOT = 5.44
SECTORS = 20


def _z(r):
    return OFFSET + r*r/(4*F)


def _xy(r, a, z):
    return (r*cos(a), r*sin(a), z)


def _xz(r, a, y):
    return (r*sin(a), y, r*cos(a))


def _plate(s, material, r0, r1, a0, a1, nr, na, offset=0, back=False):
    """Annular off-axis patch with analytical vertex normals."""
    verts, normals, faces, uv = [], [], [], []
    for i in range(nr+1):
        radius = r0+(r1-r0)*i/nr
        sign = (-1 if back else 1) / sqrt(radius**2+(2*F)**2)
        for j in range(na+1):
            angle = a0+(a1-a0)*j/na
            x, y, z = _xy(radius, angle, _z(radius)+offset)
            verts.append((x,y,z))
            normals.append((-x*sign,-y*sign,2*F*sign))
            uv.append((x*.6, y*.6))
            if j < na and i < nr:
                a = i*(na+1)+j
                b = a+na+1
                faces.extend([(a,a+1,b),(b,a+1,b+1)] if back else [(a,b,a+1),(b,b+1,a+1)])
    s.mesh(material, verts, faces, uv=uv, normals=normals)


def _reflector(s):
    # Recessed sub-reflector under the individual laser-cut panels.
    n = SECTORS * 3
    _plate(s, 'grey', .31, R, 0, tau, 8, n, -.035)
    _plate(s, 'hull', .31, R, 0, tau, 8, n, -.162, back=True)
    z = _z(R)
    s.cyl('steel',(0,0,z-.176),(0,0,z+.008),R,n,cap=False)
    s.ring('hull',(0,0,z-.015),(0,0,1),R,.049,n,6)
    s.ring('nickel',(0,0,z-.175),(0,0,1),R,.033,n,5)
    bands = [.35,1.378,2.406,3.434,R]
    palette = ['hull', ('hull','#DEDCD4'), ('hull','#E4E3DB'), 'hull', ('hull','#E0E1DF')]
    for i in range(SECTORS):
        a, b = tau*i/SECTORS, tau*(i+1)/SECTORS
        for k,(ri,ro) in enumerate(zip(bands,bands[1:])):
            m = palette[(i*11+k*3+i*k)%len(palette)]
            gap = .011 / ((ri+ro)*.5)
            _plate(s,m,ri+.010,ro-.010,a+gap,b-gap,2,3)
        # Two chords per spoke, plus crossed braces on the underside.
        p0 = _xy(1.095,a,.545)
        p1 = _xy(2.40,a,_z(2.40)-.324)
        p2 = _xy(R,a,z-.20)
        s.pipe('steel',[p0,p1,p2],.052,6)
        s.cyl('grey',p0,_xy(2.40,a,_z(2.40)-.16),.042,6,cap=False)
        s.cyl('nickel',p1,_xy(2.40,a,_z(2.40)-.15),.038,6,cap=False)
        s.cyl('grey',p1,_xy(3.55,b,_z(3.55)-.15),.029,5,cap=False)
        s.cyl('steel',p1,_xy(2.40,b,_z(2.40)-.324),.042,6,cap=False)
        s.cyl('grey',p2,_xy(3.55,a,_z(3.55)-.15),.029,5,cap=False)
        if i in (1,5,6,11,15,16):
            # Two asymmetric timing marks for photogrammetry.
            for j in range(3):
                sa, sb = a+(b-a)*j/3, a+(b-a)*(j+1)/3
                s.cyl('orange',_xy(R,sa,z-.080),_xy(R,sb,z-.080),.087,6)
    for rad in (.75,3.55):
        s.ring('steel',(0,0,_z(rad)-.18),(0,0,1),rad,.047,n,5)
    # Boresight alignment camera.
    s.cyl('ink',(0,0,.43),(0,0,.94),.417,24)
    s.cyl('nickel',(0,0,.93),(0,0,1.06),.32,24,.23)
    s.cyl('visor',(0,0,1.03),(0,0,1.08),.168,16)
    s.ring('ochre',(0,0,1.07),(0,0,1),.19,.026,16,5)


def _feed(s):
    fz = OFFSET + F
    for i in range(4):
        theta = (i+.5)*tau/4
        foot = _xy(3.40,theta,_z(3.40)+.055)
        end = _xy(.35,theta,fz+.47)
        s.cyl('ink',foot,end,.059,8,.038)
        s.cyl('steel',_xy(3.40,theta,_z(3.40)-.055),foot,.166,10,.14)
        s.cyl('nickel',foot,_xy(3.18,theta,_z(3.40)+.28),.085,8,.074)
        # Tension members and a separately sleeved cryogenic return.
        s.cyl('grey',_xy(3.40,theta+.128,_z(3.40)-.023),
              _xy(2.21,theta,_z(3.40)+1.175),.026,6)
        s.cyl('steel',_xy(.45,theta,fz+.46),_xy(.29,theta,fz+.46),.076,8)
        if i == 2:
            s.pipe('ochre',[_xy(3.48,theta+.04,_z(3.48)-.014),
                             _xy(3.32,theta+.04,_z(3.48)+.191),
                             _xy(.47,theta+.17,fz+.50),
                             _xy(.22,theta+.3,fz+.43)],.042,7)
    # Mouth of the receive horn faces -Z. A thermal blanket wraps the receiver.
    for mat,z1,z2,r1,r2 in (
        ('seal',-.02,.01,.26,.269), ('nickel',.01,.24,.275,.093),
        ('steel',.23,.33,.12,.12), ('hull',.32,.49,.352,.352),
        ('gold',.49,.96,.31,.31), ('ink',.95,1.035,.329,.287),
        ('frost',1.035,1.097,.27,.25), ('amber',1.097,1.123,.079,.079)
    ):
        s.cyl(mat,(0,0,fz+z1),(0,0,fz+z2),r1,16,r2)
    for z in (.064,.12,.18):
        s.ring('steel',(0,0,fz+z),(0,0,1),.27-.76*(z-.01),.012,16,4)
    for z in (.515,.76,.95):
        s.ring('nickel',(0,0,fz+z),(0,0,1),.31,.013,16,4)


def _elevation(s):
    # Central torque tube and rear balance mass, all co-rotating with the dish.
    s.cyl('steel',(-1.86,0,0),(1.86,0,0),.395,24)
    s.cyl('ink',(0,0,-.75),(0,0,.30),.705,24)
    s.cyl('grey',(0,0,-.17),(0,0,.562),.83,24,1.13)
    s.cyl('nickel',(0,0,.43),(0,0,.54),1.136,24)
    s.cyl('steel',(0,0,-.72),(0,0,-1.14),.63,20,.48)
    s.box('ink',(0,0,-1.58),(2.40,1.35,1.03),b=.10)
    for sign in (-1,1):
        x = sign*.675
        s.box('hull',(x,0,-1.60),(1.12,1.48,1.185),b=.09)
        s.box('ochre',(x,0,-1.72),(1.17,1.49,.116),b=.04)
        s.cyl('hull',(sign*.85,0,0),(sign*1.18,0,0),.505,20)
        s.cyl('gold',(sign*1.175,0,0),(sign*1.50,0,0),.44,20)
        s.cyl('grey',(sign*1.44,0,0),(sign*1.57,0,0),.52,20)
        for z in (-1.25,-1.97):
            s.box('seal',(sign*1.236,.01,z),(.045,1.11,.12))
        for j in range(7):
            s.box('carbon',(x,-.445+.149*j,-2.197),(.792,.081,.033))
        s.pipe('seal',[(x,.48,-1.59),(x,1,-1.44),(x,.99,-.48),
                       (x,.70,-.11),(x,.32,-.035)],.073,8)
    _reflector(s)
    _feed(s)


def _mount(s):
    # Azimuth origin is at y=1.89. The crown gear seats in its lower race.
    az = s.child('Azimuth',(0,1.89,0),(0,-66,0))
    az.animate('ry',[(0,0),(12,20),(16,20),(32,-12),(36,-12),(48,0)])
    y = PIVOT-1.89
    az.cyl('ink',(0,-.07,0),(0,.165,0),1.928,36)
    az.cyl('steel',(0,.165,0),(0,.27,0),1.889,36)
    az.box('grey',(0,.35,0),(3.98,.325,1.662),b=.11)
    for sign in (-1,1):
        x = 1.79*sign
        az.box('ink',(x,.47,0),(.72,.48,1.70),b=.08)
        az.box('hull',(x,(y+.52)/2,0),(.536,y-.42,1.169),b=.104)
        az.box('ink',(x+.267*sign,1.71,0),(.033,1.97,.60))
        az.box('ochre',(x+.287*sign,1.68,0),(.026,1.82,.31))
        az.cyl('steel',(x-sign*.219,y,0),(x+sign*.392,y,0),.636,24)
        az.cyl('hull',(x+sign*.371,y,0),(x+sign*.50,y,0),.614,24)
        az.cyl('grey',(x+sign*.499,y,0),(x+sign*.56,y,0),.424,20,.341)
        az.cyl('seal',(x+sign*.557,y,0),(x+sign*.594,y,0),.215,16)
        for j in range(8):
            a = tau*j/8
            yy, zz = y+.51*cos(a),.51*sin(a)
            az.cyl('nickel',(x+sign*.49,yy,zz),(x+sign*.554,yy,zz),.046,6)
        az.pipe('seal',[(x,.35,-.395),(x,.86,-.83),(x,y-.58,-.83),
                        (x,y-.253,-.62),(x,y-.119,-.379)],.078,8)
        az.pipe('nickel',[(x,.35,.415),(x,.835,.69),(x,y-.647,.69),
                           (x,y-.40,.521),(x,y-.2,.31)],.056,8)
        # Independent azimuth servo housings share the crown gear.
        az.box('hull',(sign*1.11,.53,-.94),(.76,.556,.722),b=.06)
        az.cyl('ink',(sign*1.11,.48,-.94),(sign*1.11,1.078,-.94),.265,12)
        az.cyl('steel',(sign*1.11,1.078,-.94),(sign*1.11,1.216,-.94),.288,12)
    elev = az.child('Elevation',(0,y,0),(-32,0,0))
    elev.animate('rx',[(0,0),(12,7),(16,7),(32,-8),(36,-8),(48,0)])
    _elevation(elev)


def _plinth(s):
    # Footing below the most pessimistic regolith datum.
    s.cyl('basalt',(0,-3.30,0),(0,-1.895,0),3.60,32,3.33)
    s.cyl('steel',(0,-1.895,0),(0,-1.74,0),3.44,32)
    s.cyl('ink',(0,-1.74,0),(0,1.24,0),2.25,32,1.50)
    for i in range(12):
        q = s.child('Bay%02d'%i,(0,0,0),(0,30*i,0))
        q.box('hull',(.01,-.245,1.89),(.865,2.886,.25),(-14.1,0,0),b=.052)
        q.box('grey',(-.504,-.218,1.87),(.108,2.98,.192),(-14.1,0,0))
        q.box('steel',(0,-1.625,2.43),(.612,.243,1.10),b=.055)
        q.box('grey',(0,-1.423,2.74),(.336,.169,.328),b=.045)
        q.cyl('hull',(0,-1.36,2.74),(0,1.016,2.324),.136,10)
        q.cyl('ink',(0,-1.38,2.74),(0,-.622,2.613),.178,10)
        q.cyl('ochre',(0,-.728,2.63),(0,-.61,2.61),.193,10)
        q.box('steel',(0,1.023,2.282),(.306,.205,1.284))
        if i%2 == 1:
            q.box('carbon',(.02,-.38,2.064),(.60,1.356,.076),(-14.1,0,0))
            for j in range(6):
                q.box('steel',(.02,-.86+.176*j,2.23-.044*j),(.56,.064,.107),(-14.1,0,0))
        else:
            q.pipe('seal',[(.309,-1.74,2.857),(.309,-1.42,2.857),
                           (.309,-1.145,2.492),(.309,.84,2.02),(.309,1.14,2.05)],.066,6)
    # Maintenance platform, fall protection and painted post caps.
    s.cyl('steel',(0,1.08,0),(0,1.25,0),3.019,36)
    s.cyl('grating',(0,1.25,0),(0,1.311,0),3.112,36)
    s.ring('ink',(0,1.184,0),(0,1,0),3.04,.105,36,6)
    for i in range(18):
        a, b = i*tau/18,(i+1)*tau/18
        s.cyl('grey',_xz(3.008,a,1.236),_xz(3.008,a,2.363),.044,6)
        s.cyl('ochre',_xz(3.008,a,2.18),_xz(3.008,a,2.382),.058,6)
        if i != 13:
            s.cyl('ochre',_xz(3.008,a,2.34),_xz(3.008,b,2.34),.048,6,cap=False)
            s.cyl('grey',_xz(3.008,a,1.83),_xz(3.008,b,1.83),.03,6,cap=False)
        if i in (0,3,6,9,12,15):
            s.cyl('ink',_xz(3.008,a,2.375),_xz(3.008,a,2.501),.095,8)
            s.cyl('amber',_xz(3.008,a,2.501),_xz(3.008,a,2.67),.076,8)
        if i in (0,6,12):
            # Eased sharp corners only where the silhouette benefits.
            angle = 20*i-10
            q = s.child('Placard%d'%i,(0,0,0),(0,angle,0))
            q.box('ink',(0,.897,3.063),(1.885,.784,.127),b=.034)
            q.box('ochre',(0,1.198,3.136),(1.675,.073,.035))
            q.label('DS-04',(0,.871,3.135),1.59,.508,m='frost')
    # Small ice-white fixtures under deck, aimed at service panels.
    for i in range(4):
        q = s.child('Light%d'%i,(0,0,0),(0,90*i+15,0))
        q.box('ink',(0,1.023,2.648),(.70,.119,.237))
        q.box('ice',(0,.944,2.649),(.637,.055,.192))
        q.light((0,.729,2.628),'#C8E6FF',3.2,2.9)
    # Ladder on -X side aligns with gap in outer guardrail.
    for z in (-.336,.336):
        s.pipe('steel',[(-3.19,-1.756,z),(-3.35,-1.518,z),(-3.35,2.159,z),
                        (-3.22,2.34,z),(-2.916,2.34,z)],.046,6)
    for i in range(10):
        s.cyl('nickel',(-3.345,-1.47+.3*i,-.336),(-3.345,-1.47+.3*i,.336),.033,6)
    s.cyl('ink',(0,1.305,0),(0,1.61,0),2.145,36)
    s.cyl('hull',(0,1.61,0),(0,1.78,0),2.11,36)
    s.ring('ochre',(0,1.74,0),(0,1,0),2.108,.045,36,5)
    s.cyl('steel',(0,1.78,0),(0,1.84,0),2.01,36)
    for i in range(18):
        a = tau*i/18
        s.cyl('nickel',_xz(2.015,a,1.78),_xz(2.015,a,1.851),.065,6)


def _relay(s):
    # Self-supporting octagonal electronics and timing cabin.
    s.box('basalt',(0,-2.61,0),(5.53,1.388,7.923),b=.21)
    s.box('steel',(0,-1.742,0),(5.324,.41,7.775),b=.106)
    s.box('ink',(0,-.038,0),(5.07,3.472,7.54),b=.625)
    for j in range(5):
        z = 1.45*(j-2)
        s.box('hull',(0,-.014,z),(5.29,3.635,1.399),b=.597)
        for sign in (-1,1):
            x = sign*2.64
            s.box('grey',(x,-.238,z),(.105,1.444,1.11),b=.033)
            s.box('ink',(x+sign*.054,-.212,z),(.045,1.318,1.036))
            if j%2 == 1:
                s.box('gold',(x+sign*.078,-.228,z),(.078,1.239,.918),b=.025)
                for k in (-1,0,1):
                    s.box('steel',(x+sign*.13,-.235,z+k*.399),(.035,1.341,.042))
            else:
                for k in range(8):
                    s.box('deck',(x+sign*.106,-.798+.164*k,z),(.127,.075,.942),(0,0,sign*18))
            s.box('ochre' if j in (0,1) else 'teal',(x+sign*.007,.909,z),(.041,.296,1.287))
            s.box('steel',(sign*2.32,1.496,z),(.48,.119,1.184),(0,0,-sign*45))
    # Front control facade.
    s.box('hull',(0,.014,3.796),(4.982,3.389,.402),b=.177)
    s.box('ink',(-.17,-.266,4.019),(4.105,2.159,.073),b=.026)
    s.box('ink',(.139,1.089,4.025),(4.493,.474,.098),b=.043)
    s.box('ochre',(-1.616,1.087,4.098),(.971,.411,.061))
    s.label('04',(-1.611,1.084,4.136),.838,.409)
    s.label('RELAY',(.473,1.081,4.082),2.709,.432,m='frost')
    for sign in (-1,1):
        x = -.901+.589*sign
        s.box('hull',(x,-.264,4.089),(1.111,2.055,.143),b=.037)
        s.box('steel',(x,-.143,4.171),(.112,.83,.059))
        s.box('seal',(x,-.963,4.178),(.424,.086,.038))
        for k in range(4):
            s.box('ink',(x,.315+k*.084,4.168),(.775,.033,.049))
    s.box('teal',(1.01,-.259,4.087),(1.379,2.071,.10),b=.042)
    s.box('carbon',(1.018,.157,4.159),(1.067,.755,.049))
    for k in range(5):
        s.box('aqua' if k<4 else 'amber',(.685,.414-.129*k,4.188),(.249,.040,.021))
        s.box('grey',(1.264,.414-.129*k,4.188),(.428,.047,.024))
    s.box('grey',(1.018,-.737,4.16),(1.09,.732,.048),b=.015)
    s.label('RF',(.969,-.74,4.191),.827,.327)
    s.box('ink',(0,1.474,4.081),(4.163,.112,.58),b=.04)
    s.box('lamp',(0,1.399,4.253),(3.774,.047,.16))
    s.light((0,1.149,4.488),'#FCE9CC',3.8,3.06)
    for sign in (-1,1):
        s.pipe('steel',[(sign*2.159,-1.753,3.694),(sign*2.159,-1.753,3.982),
                        (sign*2.159,-1.633,4.11),(sign*2.159,.563,4.11),
                        (sign*2.051,.736,4.11),(sign*1.941,.737,4.006)],.081,8)
        s.box('ochre',(sign*2.16,-.91,4.11),(.256,.239,.232),b=.04)
        s.cyl('seal',(sign*2.159,-1.753,3.788),(sign*2.159,-1.753,3.915),.149,10)
        s.box('steel',(sign*2.159,-.91,4.004),(.17,.143,.29))
    # Roof-mounted heat rejection plates in two raked banks.
    for sign in (-1,1):
        x = sign*1.19
        s.box('steel',(x,1.894,-.736),(1.593,.214,4.924),b=.044)
        for j in range(8):
            z = -2.937+.624*j
            s.box('grey',(x,2.124,z),(1.605,.163,.623),(-22,0,0),b=.030)
            s.box('frost',(x,2.229,z-.035),(1.46,.068,.523),(-22,0,0))
        s.pipe('nickel',[(x,.803,-3.68),(x,1.79,-3.965),(x,2.038,-3.731),
                          (x,2.038,-3.075)],.079,8)
    # Low-gain local relay and collinear backup aerials.
    for x,h in ((-1.504,2.64),(-.992,1.62)):
        s.cyl('steel',(x,1.774,2.834),(x,2.077,2.834),.197,10)
        s.cyl('hull',(x,2.04,2.834),(x,h+1.695,2.834),.083,8,.044)
        s.cyl('orange',(x,h+1.679,2.834),(x,h+1.842,2.834),.057,8)
        s.cyl('alert',(x,h+1.842,2.834),(x,h+1.939,2.834),.046,8)
    s.cyl('steel',(1.045,1.755,2.635),(1.045,2.03,2.635),.788,20)
    s.cyl('ochre',(1.045,2.021,2.635),(1.045,2.124,2.635),.682,20)
    s.ball('hull',(1.045,2.334,2.635),(1.27,1.24,1.27),20,9)


def _utility_skid(s):
    # Twin dewars share a common manifold and a shock-isolated skid.
    s.box('basalt',(0,-2.643,0),(3.218,1.47,2.207),b=.19)
    s.box('steel',(0,-1.832,0),(3.019,.249,2.06),b=.067)
    for i,x in enumerate((-.765,.765)):
        s.cyl('steel',(x,-1.76,0),(x,-1.36,0),.631,16)
        s.cyl('ink',(x,-1.625,0),(x,-1.379,0),.659,16)
        s.cyl('hull',(x,-1.381,0),(x,.40,0),.609,20)
        s.cyl('teal' if i else 'orange',(x,-1.18,0),(x,-.83,0),.621,20)
        s.cyl('ink',(x,.363,0),(x,.472,0),.63,20)
        s.ball('hull',(x,.45,0),(1.221,.875,1.221),20,8)
        s.cyl('steel',(x,.804,0),(x,.934,0),.171,12)
        s.cyl('nickel',(x,.934,0),(x,1.116,0),.105,12)
        s.box('ink',(x,-.012,.604),(.60,.447,.14),b=.035)
        s.label('C%d'%(i+1),(x,-.012,.681),.566,.396,m='frost')
        for z in (-.705,.705):
            s.cyl('steel',(x-.41,-1.707,z),(x-.41,.417,z),.045,7)
            s.cyl('steel',(x+.41,-1.707,z),(x+.41,.417,z),.045,7)
            for y in (-1.359,.28):
                s.box('grey',(x,y,z),(.90,.084,.121))
        for y in (.289,-1.349):
            s.ring('nickel',(x,y,0),(0,1,0),.611,.046,20,5)
        s.pipe('nickel',[(x,-1.537,.608),(x,-1.537,.856),
                         (x,-1.409,.961),(x,-.615,.961)],.067,7)
        s.cyl('grey',(x,-.749,.96),(x,-.437,.96),.145,10)
        s.cyl('steel',(x,-.60,.95),(x,-.60,1.19),.049,8)
        s.ring('red',(x,-.60,1.21),(0,0,1),.151,.024,12,5)
        for j in range(3):
            a = j*tau/3
            s.cyl('red',(x,-.60,1.21),(x+.15*cos(a),-.60+.15*sin(a),1.21),.017,5)
        s.pipe('grey',[(x,-.477,.96),(x,-.387,.95),(x,-.362,.85),
                       (x,-.362,.561)],.058,8)
        s.cyl('nickel',(x,-.362,.583),(x,-.362,.709),.098,10)
    s.pipe('steel',[(-.76,1.077,0),(-.76,1.247,0),(-.644,1.391,0),
                    (.644,1.391,0),(.76,1.247,0),(.76,1.077,0)],.085,8)
    s.pipe('hull',[(0,1.391,0),(0,1.391,-.641),(0,1.168,-.825),
                   (0,-1.089,-.825),(0,-1.223,-1.002),(0,-1.223,-1.305)],.114,10)
    for y in (-.85,.236,1.048):
        s.cyl('steel',(0,y,-.825),(0,y+.073,-.825),.137,10)


def _umbilicals(s):
    # Shielded trunk from cylinder skid back to compressors.
    for i,dx in enumerate((-.269,0,.292)):
        x = -5.056+dx
        s.pipe(('teal','hull','ochre')[i],[(x,-1.224,2.773),(x,-1.224,-2.414),
                (x,-1.331,-2.658),(x,-1.715,-2.658)],(.078,.111,.084)[i],9)
    s.box('steel',(-5.056,-1.224,2.60),(.818,.342,.432),b=.041)
    s.box('steel',(-5.056,-1.561,-2.686),(.823,.285,.376),b=.042)
    s.box('ink',(-5.056,-1.696,-2.686),(.806,.196,.357))
    for i in range(4):
        z = 1.978-1.158*i
        s.box('basalt',(-5.056,-2.534,z),(1.106,1.504,.52),b=.080)
        s.box('steel',(-5.056,-1.612,z),(.69,.401,.248))
        s.box('ink',(-5.056,-1.363,z),(.984,.121,.266))
        for dx in (-.269,0,.292):
            x = -5.056+dx
            s.cyl('nickel',(x,-1.224,z-.077),(x,-1.224,z+.077),.135,9)
    # Compressors at ground level west of the hub.
    s.box('basalt',(-5.162,-2.622,-3.713),(2.778,1.445,3.411),b=.166)
    s.box('steel',(-5.162,-1.789,-3.713),(2.67,.264,3.306),b=.071)
    for i,x in enumerate((-5.89,-4.45)):
        s.box('ink',(x,-.918,-3.752),(1.157,1.561,2.658),b=.153)
        for j in range(2):
            z = -4.328+j*1.187
            s.box('hull',(x,-.929,z),(1.227,1.674,1.126),b=.129)
            s.cyl('steel',(x,-.117,z),(x,.014,z),.475,12)
            s.cyl('carbon',(x,.013,z),(x,.04,z),.406,12)
            for k in range(5):
                s.box('grey',(x-.292+.146*k,.054,z),(.075,.047,.717))
        s.box('grey',(x,-.902,-2.448),(.967,1.27,.254),b=.057)
        s.box('ink',(x,-.826,-2.302),(.827,.578,.059))
        for j in range(4):
            s.box('steel',(x,-1.028+j*.133,-2.256),(.739,.061,.068))
        s.box('aqua',(x,-.351,-2.420),(.60,.037,.24))
        s.pipe('seal',[(x,-.451,-4.98),(x,-.616,-5.388),
                       (x,-1.417,-5.388),(x,-1.787,-5.048)],.098,7)
    # Broad transfer line and thinner insulated return behind the plinth.
    for j,(rad,m) in enumerate(((.154,'hull'),(.112,'steel'),(.105,'gold'))):
        z = -4.163-j*.34
        y = -1.132+j*.081
        s.pipe(m,[(-4.113,y,z),(-3.504,y,z),(-3.27,y+.197,z),
                  (-3.14,y+.288,z),(2.776,y+.288,z),(3.17,y,z),
                  (3.81,y,z+.067),(4.08,y,z+.24),(4.08,y,z+.86)],rad,10)
        for x in (-2.838,-.711,1.458,2.711):
            s.cyl('steel',(x-.092,y+.288,z),(x+.092,y+.288,z),rad+.045,10)
    for x in (-2.838,-.711,1.458,2.711):
        s.box('basalt',(x,-2.598,-4.448),(.687,1.431,1.437),b=.080)
        s.box('steel',(x,-1.427,-4.448),(.192,.912,.727))
        s.box('ink',(x,-1.036,-4.448),(.331,.141,1.289))
    # Two stepped elbow assemblies connect the timing skid to the receiver.
    for j in range(2):
        z = 1.061-1.762*j
        s.pipe('steel',[(3.93,.533,z),(3.32,.533,z),(3.199,.433,z),
                         (3.199,-.421,z),(3.054,-.583,z),(1.50,-.583,z)],.121,9)
        s.cyl('ochre',(3.199,.347,z),(3.199,-.215,z),.158,10)
        s.cyl('seal',(3.199,.324,z),(3.199,.243,z),.186,10)
        s.cyl('seal',(3.199,-.146,z),(3.199,-.227,z),.186,10)
        s.cyl('grey',(3.37,.533,z),(3.62,.533,z),.18,10)
        s.cyl('steel',(2.874,-.58,z),(2.711,-.58,z),.171,10)


def build(s):
    station = s.child('DS04',(13,0,-24))
    _plinth(station)
    _mount(station)
    _relay(station.child('Relay',(6.40,0,-.84)))
    _utility_skid(station.child('Dewars',(-5.056,0,3.815)))
    _umbilicals(station)
