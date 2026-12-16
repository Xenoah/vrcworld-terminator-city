"""E2 sealed sample transfer demonstrator, 1 scene unit = 1 metre.

Look east (+X) from (0,1.62,24). Screen right is +Z. Hab side A is
at -Z and vacuum side B is at +Z. All motion is mechanical, evaluated as
one looping AnimationClip. The chamber pressure is an instrument animation,
not a physical gas model. The viewing window is part of station.py.

Run python freight.py to audit the actual animation schedule and geometry.
"""
from math import sin,cos,pi,radians

DURATION = 48.0
RAIL_X = 3.542
CENTER = 24.
STOP = 1.74
BULKHEAD = .87
LIFT = 1.096
FACE = (0,-90,0)

# Edge events are separated by at least 0.2 s. Only the centre chamber
# equalizes. Dwell in each end station permits a separate seal test.
CURVES = {
    'Sled': ('z', [(0,0),(6.4,0),(10.2,STOP),(17,STOP),(20.8,0),
                   (29.6,0),(33.4,-STOP),(40.2,-STOP),(44,0),(48,0)]),
    'GateA': ('y', [(0,0),(27.4,0),(29.2,LIFT),(33.8,LIFT),(35.6,0),
                    (38,0),(39.8,LIFT),(44.4,LIFT),(46.2,0),(48,0)]),
    'GateB': ('y', [(0,0),(4.2,0),(6,LIFT),(10.6,LIFT),(12.4,0),
                    (14.8,0),(16.6,LIFT),(21.2,LIFT),(23,0),(48,0)]),
    'Pressure': ('rx', [(0,0),(.2,0),(4,-166),(23.2,-166),(27.2,0),(48,0)]),
    'Direction': ('rx', [(0,0),(12.8,0),(14.4,180),(36,180),(37.6,0),(48,0)]),
}


def _joint(s,key,p):
    j = s.child('Lock '+key,p)
    axis,keys = CURVES[key]
    j.animate(axis,keys,'ease')
    return j


def _badge(s,text,x,y,z,w,h,m='frost'):
    s.label(text,(x,y,z),w,h,FACE,m)


def _hex(s,x,y,z,r=.012,material='nickel'):
    s.cyl(material,(x+.003,y,z),(x-.006,y,z),r,6)


def _capsule(s):
    # Two integral oxide slide pads ride the track. No exposed roller bearings.
    g = _joint(s,'Sled',(RAIL_X,0,CENTER))
    for sign in (-1,1):
        g.box('ink',(sign*.305,1.0443,0),(.113,.064,.620),b=.012)
        for j in (-1,1):
            g.box('steel',(sign*.305,1.064,j*.294),(.138,.074,.123),b=.011)
    g.box('steel',(0,1.111,0),(.806,.097,.803),b=.027)
    g.box('ink',(0,1.169,0),(.751,.058,.743),b=.023)
    g.cyl('steel',(0,1.186,0),(0,1.226,0),.363,24)
    g.box('ink',(-.404,1.11,0),(.015,.068,.507))
    for j in (-1,1):
        g.box('aqua',(-.414,1.11,j*.197),(.009,.026,.083))
        g.box('ochre',(0,1.114,j*.401),(.616,.038,.011))
    _badge(g,'E2-17',-.414,1.111,0,.238,.048)
    # Visible spun vessel, lower shock ring, redundant gasket and locking collar.
    for mat,a,b,r,r2 in (
        ('ink',1.220,1.269,.320,.320),('steel',1.260,1.283,.335,.335),
        ('ochre',1.282,1.318,.315,.301),('ochre',1.317,1.812,.301,.301),
        ('ochre',1.811,1.847,.301,.318),('ink',1.847,1.891,.319,.319),
        ('steel',1.887,1.918,.332,.332),('ochre',1.918,1.941,.319,.297),
        ('ink',1.940,1.947,.249,.242),('steel',1.947,1.956,.142,.133),
    ):
        g.cyl(mat,(0,a,0),(0,b,0),r,32,r2)
    for h,m,r in ((1.345,'ink',.008),(1.375,'ink',.005),(1.800,'steel',.012),
                  (1.870,'ochre',.008),(1.941,'steel',.006)):
        g.ring(m,(0,h,0),(0,1,0),.303 if h<1.83 else (.319 if h<1.90 else .29),r,28,6)
    for i in range(8):
        a = (i+.5)*pi/4
        x,z = cos(a),sin(a)
        rot = (0,-45*(i+.5),0)
        g.box('ink',(x*.312,1.864,z*.312),(.049,.137,.066),rot,b=.009)
        g.box('steel',(x*.337,1.867,z*.337),(.015,.079,.054),rot,b=.005)
        g.cyl('steel',(x*.317,1.830,z*.317),(x*.351,1.830,z*.351),.012,6)
        g.cyl('ink',(x*.264,1.934,z*.264),(x*.264,1.954,z*.264),.011,6)
        if i not in (3,4):
            g.box('steel',(x*.304,1.587,z*.304),(.019,.397,.036),rot,b=.005)
        if i%2:
            g.box('ink',(x*.323,1.25,z*.323),(.056,.112,.083),rot,b=.011)
            g.box('steel',(x*.351,1.239,z*.351),(.023,.061,.064),rot,b=.005)
    for side in (-1,1):
        z = side*.197
        g.pipe('steel',[(-.112,1.923,z),(-.112,1.985,z),(-.095,2.002,z),
                        (.095,2.002,z),(.112,1.985,z),(.112,1.923,z)],.014,8)
        g.cyl('ink',(-.078,2.002,z),(.078,2.002,z),.019,10)
        g.cyl('steel',(-.016,1.484,z*1.449),(-.016,1.705,z*1.449),.019,9)
        g.box('ink',(-.016,1.452,z*1.441),(.075,.089,.061),b=.01)
        g.box('ink',(-.016,1.735,z*1.441),(.075,.093,.061),b=.01)
    # Sample ID, tamper band, embossed registration patches and original code bars.
    g.box('ink',(-.293,1.585,0),(.035,.326,.292),b=.011)
    g.box('ochre',(-.315,1.695,0),(.009,.026,.261))
    _badge(g,'R-17',-.315,1.620,0,.246,.104)
    _badge(g,'MARE',-.315,1.530,0,.185,.053)
    for i in range(21):
        g.box('steel',(-.315,1.469,(i-10)*.0106),(.005,.038,.007 if i%3 else .0035))
    # Indication behind the glass sill follows the shuttle rigidly.
    g.box('ink',(-.965,.969,0),(.018,.050,.186))
    g.box('aqua',(-.977,.969,0),(.009,.032,.146))
    g.box('aqua',(-.981,.946,0),(.007,.014,.038))
    return g


def _gate(s,sign):
    tag = 'A' if sign<0 else 'B'
    z = CENTER+sign*BULKHEAD
    g = _joint(s,'Gate'+tag,(0,0,z))
    g.box('ink',(3.541,1.578,0),(1.268,1.118,.112),b=.018)
    g.box('ink',(3.541,1.027,0),(1.241,.028,.119))
    for side in (-1,1):
        g.box('hull',(3.541,1.573,.062*side),(1.17,1.013,.022),b=.008)
        g.box('steel',(3.541,1.572,.081*side),(.809,.686,.022),b=.009)
        g.box('ink',(3.541,1.572,.094*side),(.666,.536,.019),b=.007)
        g.label(tag,(3.541,1.576,.106*side),.41,.41,(0,180 if side<0 else 0,0),'frost')
        for k in (-1,1):
            g.box('ochre',(3.541,1.575+k*.452,.080*side),(1.04,.064,.017))
            g.box('steel',(3.541+k*.506,1.575,.079*side),(.049,.696,.016))
        for k in range(4):
            g.box('ink',(3.220+.21*k,1.123,.094*side),(.051,.062,.013),(0,0,18))
    # Mechanical semaphore strip, viewed through a narrow slot in the fixed
    # bezel. Lower cyan register reaches the window only at full opening.
    g.box('steel',(2.891,1.58,0),(.068,1.09,.099),b=.011)
    g.box('ink',(2.844,1.543,0),(.037,1.179,.210))
    g.box('amber',(2.818,2.083,0),(.018,.090,.191))
    g.box('aqua',(2.818,2.083-LIFT,0),(.018,.090,.191))
    _badge(g,'HOLD',2.805,2.086,.011*sign,.149,.061,'ink')
    _badge(g,'PASS',2.805,2.086-LIFT,.011*sign,.149,.061,'ink')
    for j in range(10):
        g.box('ochre',(2.819,1.063+.098*j,0),(.011,.034,.079),(21,0,0))
    return g


def _threshold(s,sign):
    z = CENTER+sign*BULKHEAD
    tag = 'A' if sign<0 else 'B'
    # Gland recess and separation bulkhead continue behind the rail tunnel.
    s.box('steel',(4.778,1.616,z),(1.18,3.217,.173))
    s.box('carbon',(3.525,.458,z),(1.39,.737,.197))
    s.box('ink',(2.707,1.046,z),(.149,1.964,.147))
    s.box('ink',(2.707,2.684,z),(.149,1.088,.147))
    s.box('grey',(4.232,1.589,z),(.09,1.30,.268),b=.019)
    for hand in (-1,1):
        z1 = z+hand*.168
        s.box('hull',(3.514,2.702,z1),(1.357,1.103,.090),b=.033)
        s.box('ink',(3.537,2.202,z1), (1.296,.085,.105),b=.009)
        s.box('steel',(3.536,2.152,z1),(1.28,.042,.104))
        s.box('hull',(2.901,1.574,z1),(.134,1.203,.086),b=.013)
        s.box('seal',(2.977,1.578,z1),(.025,1.120,.079))
        s.box('ochre',(2.898,1.609,z1+hand*.047),(.079,.913,.013))
        s.box('seal',(4.144,1.57,z1),(.061,1.129,.109),b=.014)
        s.box('hull',(4.236,1.575,z1),(.157,1.170,.135),b=.023)
        for y in (1.095,1.99,2.226):
            s.cyl('steel',(2.89,y,z1),(2.89,y,z1+hand*.062),.027,6)
        s.box('ink',(3.527,2.328,z1), (1.891,.184,.092),b=.021)
        s.box('grey',(3.561,2.427,z1),(1.216,.107,.087))
    s.box('ink',(2.745,1.529,z),(.087,1.011,.201),b=.016)
    s.box('hull',(2.642,1.522,z),(.065,.986,.187),b=.015)
    s.box('ink',(2.597,1.449,z),(.035,.395,.143),b=.013)
    s.box('ochre',(2.575,1.590,z),(.010,.062,.114))
    _badge(s,tag,2.574,1.408,z,.123,.16)
    for y in (1.195,1.927):
        s.box('steel',(2.602,y,z),(.026,.044,.139),b=.008)
    for h in (1.092,1.856):
        _hex(s,2.608,h,z,.016,'steel')
    for j in range(3):
        s.box('ink',(2.603,1.709+.043*j,z),(.017,.019,.111),(-16,0,0))
    # Slot is fully enclosed on four sides. Intermediate bars appear while moving.
    for side in (-1,1):
        s.box('ink',(2.764,2.077,z+.127*side),(.069,.146,.046))
        s.box('steel',(2.764,2.077+.065*side,z),(.069,.023,.210))
    s.box('steel',(2.758,2.689,z),(.088,1.084,.199))
    s.box('hull',(2.647,2.21,z),(.195,.117,.196),b=.029)
    s.box('ink',(2.572,2.198,z),(.080,.058,.128),b=.013)
    s.box('ice',(2.527,2.198,z),(.013,.019,.093))
    for h in (2.646,2.918):
        s.cyl('grey',(2.74,h,z),(2.624,h,z),.086,12)
        s.cyl('steel',(2.63,h,z),(2.592,h,z),.053,10)
        s.cyl('ink',(2.60,h,z),(2.581,h,z),.024,6)


def _rails(s):
    s.box('ink',(3.537,.709,24),(1.474,.368,5.169),b=.034)
    s.box('steel',(3.568,.924,24),(1.347,.093,5.18),b=.012)
    for i in range(10):
        z = 21.715+i*.508
        s.box('grey',(3.537,.974,z),(.365,.019,.483))
        s.box('ink',(3.537,.989,z),(.192,.019,.434))
        for j in range(4):
            s.box('steel',(3.537,1.001,z-.134+j*.089),(.155,.006,.028))
        for sign in (-1,1):
            s.box('ink',(3.537+.542*sign,.978,z),(.214,.023,.484))
            s.box('ochre',(3.537+.558*sign,.993,z),(.049,.012,.426))
            s.box('steel',(3.537+.628*sign,1.000,z),(.021,.017,.455))
        s.box('hull',(2.810,.761,z),(.076,.262,.482),b=.019)
    for sign in (-1,1):
        x = RAIL_X+sign*.305
        s.box('ink',(x,.982,24),(.177,.048,5.051))
        s.box('nickel',(x,1.003,24),(.128,.018,5.052))
        for z in (21.566,26.434):
            s.box('steel',(x,1.112,z),(.23,.207,.188),b=.024)
            q = 1 if z<24 else -1
            s.cyl('seal',(x,1.113,z+.077*q),(x,1.113,z+.155*q),.081,12)
            s.cyl('ochre',(x,1.113,z+.126*q),(x,1.113,z+.141*q),.089,12)
    for y in (.42,.548):
        s.cyl('ink',(2.865,y,21.417),(2.865,y,26.583),.046,8)
    for i in range(7):
        z=21.552+.816*i
        s.box('steel',(3.537,.382,z),(1.534,.604,.104),b=.019)
        s.box('ink',(3.537,.155,z),(1.721,.101,.234))


def _console(s):
    # Direction wheel and long linear position indicator built into the sill.
    s.box('ink',(2.654,.80,24),(.272,.261,4.301),b=.021)
    s.box('steel',(2.657,1.011,24),(.25,.027,4.270))
    s.box('ink',(2.624,.965,24),(.05,.077,4.262))
    for k in (-1,1):
        s.box('ink',(2.536,.964,24+k*2.007),(.049,.084,.272))
        s.box('grey',(2.544,.856,24+k*1.15),(.052,.129,1.863),b=.008)
        s.box('ink',(2.511,.862,24+k*1.146),(.021,.093,1.779))
        for i in range(17):
            z = 24+k*(.317+i*.105)
            s.box('ochre' if i%4==0 else 'steel',(2.495,.864,z),
                  (.012,.081 if i%4==0 else .035,.012))
    for z in (-1.74,-.87,0,.87,1.74):
        s.box('aqua' if z==0 else 'amber',(2.517,1.011,24+z),(.033,.016,.098))
    s.cyl('steel',(2.585,.826,24),(2.517,.826,24),.108,20)
    s.cyl('ink',(2.517,.826,24),(2.502,.826,24),.098,20)
    d = _joint(s,'Direction',(2.494,.826,24))
    d.box('aqua',(0,0,-.009),(.009,.025,.120))
    for sign in (-1,1):
        d.box('aqua',(0,sign*.020,.041),(.009,.025,.064),(sign*43,0,0))
    # Fixed readout assembly above the pressure bulkheads.
    s.box('ink',(2.682,2.474,24),(.239,.424,4.342),b=.042)
    s.box('steel',(2.646,2.732,24),(.262,.102,4.38),b=.022)
    for sign in (-1,1):
        z = 24+sign*1.495
        s.box('hull',(2.559,2.47,z),(.059,.357,1.223),b=.022)
        s.box('teal',(2.519,2.468,z-sign*.451),(.023,.286,.217),b=.008)
        _badge(s,'A' if sign<0 else 'B',2.501,2.461,z-sign*.451,.168,.22)
        _badge(s,'HAB' if sign<0 else 'EVA',2.519,2.539,z+sign*.122,.622,.156,'ink')
        _badge(s,'101 KPA' if sign<0 else '0 KPA',2.517,2.393,z+sign*.122,.699,.089,'ink')
        for j in (-1,1):
            _hex(s,2.526,2.466+.117*j,z+sign*.553,.015,'steel')
        s.box('grey',(2.565,2.481,24+sign*.600),(.088,.338,.487),b=.012)
        s.box('ink',(2.518,2.481,24+sign*.600),(.029,.304,.456),b=.008)
        _badge(s,'SAMPLE' if sign<0 else 'LOCK',2.500,2.565,24+sign*.6,.395,.080)
        _badge(s,'E2' if sign<0 else '17',2.500,2.413,24+sign*.6,.336,.153,'ice')
        for j in range(7):
            s.box('steel',(2.533,2.329+.052*j,24+sign*.316),(.062,.019,.049))
    # Differential pressure gauge. A mechanical needle sweeps 166 degrees.
    o = (2.566,2.453,24)
    s.cyl('steel',(2.713,o[1],24),(2.533,o[1],24),.274,36)
    s.cyl('ink',(2.536,o[1],24),(2.523,o[1],24),.249,36)
    s.ring('nickel',(2.522,o[1],24),(1,0,0),.246,.013,32,6)
    for i in range(21):
        a = -83+166*i/20
        r = radians(a)
        rr = .197 if i%5==0 else .208
        s.box('aqua' if i<2 else ('amber' if i>18 else 'frost'),
              (2.519,o[1]+rr*cos(r),24+rr*sin(r)),
              (.006,.047 if i%5==0 else .025,.010),(a,0,0))
    _badge(s,'KPA',2.514,2.351,24,.179,.064)
    _badge(s,'0',2.514,2.397,23.835,.060,.055,'aqua')
    _badge(s,'101',2.514,2.397,24.157,.112,.055,'amber')
    _badge(s,'50',2.514,2.578,24,.102,.052)
    v = _joint(s,'Pressure',(2.502,o[1],24))
    v.box('orange',(0,.0103,.0839),(.009,.214,.020),(83,0,0))
    v.cyl('nickel',(-.012,0,0),(.010,0,0),.021,12)


def _shell(s):
    # The pressure shell seals directly against station.py's aperture surround.
    s.box('ink',(3.99,.064,24),(3.02,.128,5.52))
    s.box('hull',(3.990,3.308,24),(3.020,.104,5.52))
    s.box('steel',(5.434,1.682,24),(.132,3.222,5.49))
    s.box('ink',(2.552,.396,24),(.144,.571,5.30))
    s.box('ink',(2.554,3.021,24),(.148,.504,5.31))
    for sign in (-1,1):
        z = 24+sign*2.687
        s.box('hull',(3.982,1.677,z),(2.965,3.246,.144))
        s.box('seal',(2.576,1.675,24+sign*2.417),(.191,3.226,.486))
        s.box('steel',(2.683,1.684,24+sign*2.241),(.164,2.209,.117),b=.013)
        s.box('hull',(2.805,1.682,24+sign*2.321),(.145,2.198,.193),b=.022)
        s.box('steel',(3.918,1.598,z-sign*.085),(2.802,3.193,.091))
        for y in (.745,1.49,2.161,2.785):
            x = 2.651
            s.box('grey',(x,y,24+sign*2.223),(.323,.102,.194),b=.020)
            _hex(s,x-.16,y,24+sign*2.194,.024)
        for i in range(3):
            x = 3.14+i*.644
            s.box('ink',(x,1.652,z-sign*.154),(.615,1.686,.056),b=.024)
            s.box('grey',(x,1.651,z-sign*.195),(.535,1.523,.040),b=.015)
            for j in range(7):
                s.box('seal',(x,1.280+.100*j,z-sign*.218),(.395,.043,.026))
        s.box('grey',(5.415,1.659,24+sign*2.05),(.156,3.274,.201),b=.037)
        # Exposed end-of-travel stops and longitudinal door inspection marks.
        for x in (3.09,3.984):
            s.box('ink',(x,1.812,z-sign*.222),(.078,1.234,.050),b=.011)
            for j in range(9):
                s.box('ochre',(x,1.262+j*.134,z-sign*.253),
                      (.076,.050,.016),(0,0,20))
        s.box('ink',(2.759,1.586,24+sign*2.184),(.058,1.073,.093),b=.013)
        s.box('ice',(2.722,1.582,24+sign*2.184),(.027,.819,.036))
    # Recessed rear service wall, each cell has its own isolated lines.
    for i in (-1,0,1):
        z = 24+i*1.74
        s.box('ink',(5.301,1.683,z),(.171,2.985,1.617),b=.048)
        for side in (-1,1):
            s.box('grey',(5.204,1.654,z+side*.369),(.091,2.656,.708),b=.036)
            s.box('ink',(5.126,1.633,z+side*.643),(.102,2.338,.124),b=.023)
            s.pipe('nickel' if side<0 else 'steel',
                   [(5.06,.326,z+side*.644),(5.06,1.997,z+side*.644),
                    (5.06,2.153,z+side*.527),(5.06,2.362,z+side*.527),
                    (5.06,2.537,z+side*.644),(5.06,2.808,z+side*.644),
                    (4.888,2.941,z+side*.644),(4.189,2.941,z+side*.644)],.038,8)
            for h in (.528,1.120,1.884,2.647):
                s.cyl('ochre' if h==1.120 else 'ink',(5.06,h,z+side*.644),
                      (5.06,h+.074,z+side*.644),.059,8)
            s.box('ink',(5.089,1.439,z+side*.414),(.153,1.364,.144),b=.019)
            s.box('ice',(4.997,1.46,z+side*.414),(.041,1.139,.059))
        s.box('teal',(5.092,1.625,z),(.161,1.627,.581),b=.039)
        s.box('ink',(4.997,1.644,z),(.093,1.16,.428),b=.017)
        for j in range(11):
            s.box('steel',(4.928,1.172+j*.096,z),(.098,.035,.361),(0,0,-20))
        s.box('hull',(5.007,2.338,z),(.114,.136,.51),b=.02)
        _badge(s,('HAB','LOCK','EVA')[i+1],4.946,2.342,z,.395,.107,'ink')
        s.box('ink',(4.602,.371,z),(1.058,.41,1.523),b=.038)
        s.box('grating',(4.607,.586,z),(1.081,.057,1.571))
        s.box('ink',(3.811,3.042,z),(1.54,.455,1.371),b=.063)
        s.box('steel',(3.852,2.816,z),(1.368,.166,1.262),b=.043)
        for j in range(4):
            s.box('lamp',(3.864,2.715,z+(j-1.5)*.285),(1.13,.047,.224),b=.018)
        s.box('ink',(2.854,2.345,z),(.383,.144,1.27),b=.018)
        s.box('warm' if i<0 else 'ice',(2.901,2.262,z),(.209,.034,1.172),b=.011)
        s.light((3.021,2.164,z),'#FFEACE' if i<0 else '#D6EDFF',1.7,2.2)
        s.light((4.008,2.51,z),'#EEF7FF',1.4,2.3)


def build(s):
    _shell(s)
    _rails(s)
    for sign in (-1,1):
        _threshold(s,sign)
        _gate(s,sign)
    _capsule(s)
    _console(s)


def _sample(keys,t):
    for (t0,v0),(t1,v1) in zip(keys,keys[1:]):
        if t0<=t<=t1:
            f = (t-t0)/(t1-t0)
            return v0+(v1-v0)*f*f*(3-2*f)
    raise ValueError('Time outside animation')


def self_test(contacts=False):
    """Check joint envelopes and interlock across entire monotone key intervals.

    Optional Embree test also intersects moving and stationary triangle edges in
    both directions at sampled poses. This checks this module in isolation.
    """
    import numpy as np
    from fabricate import Part,rot
    s = Part('freight')
    build(s)
    assert not s.solids and s.count() <= 40000
    nodes = {k.name.removeprefix('Lock '): k for k in s.kids}
    assert set(nodes)==set(CURVES)
    for name,g in nodes.items():
        a = g.anim
        assert a['mode']=='ease' and not g.kids
        assert a['keys'][0]==[0,0] and a['keys'][-1]==[DURATION,0]
        assert np.array_equal(a['keys'],CURVES[name][1])
        assert a['axis']==CURVES[name][0] and np.allclose(g.r,np.eye(3))

    def triangles(part):
        return np.concatenate([v[f] for sections in part.meshes.values()
                               for v,f,uv,n in sections]).astype('f')

    def pose(part,t,tri):
        a = part.anim
        value = _sample(a['keys'],t)
        if a['axis']=='rx':
            return tri@rot((value,0,0)).T+part.p
        return tri+part.p+np.eye(3)['xyz'.index(a['axis'])]*value

    def bounds(tri):
        assert np.isfinite(tri).all()
        assert np.all(tri.min((0,1))>=[2.47999,-.00001,21.23999]),tri.min((0,1))
        assert np.all(tri.max((0,1))<=[5.50001,3.36001,26.76001]),tri.max((0,1))

    static = triangles(s)
    bounds(static)
    verts = {name:triangles(g) for name,g in nodes.items()}
    for name,g in nodes.items():
        for t,_ in g.anim['keys']:
            bounds(pose(g,t,verts[name]))

    # Separate the narrow sill reticle from the trolley body, and check
    # the outer edges against the inner side guides and the raised door.
    p = pose(nodes['Sled'],0,verts['Sled']).reshape(-1,3)
    tray = p[p[:,0]>3]
    assert tray[:,0].min()>2.99 and tray[:,0].max()<4.113
    rail_gap = tray[:,1].min()-1.012
    assert -1e-6 <= rail_gap <= .001
    clear = []
    for gate in ('GateA','GateB'):
        q = nodes[gate]
        p = pose(q,0,verts[gate]).reshape(-1,3)
        blocking = p[(p[:,0] >= tray[:,0].min()) & (p[:,0] <= tray[:,0].max())]
        # Include full door polygons that span both edges of the tray.
        door = pose(q,0,verts[gate])
        crossing = (door[:,:,0].max(1)>=tray[:,0].min()) & (door[:,:,0].min(1)<=tray[:,0].max())
        open_gap = door[crossing,:,1].min()+LIFT-tray[:,1].max()
        assert open_gap>=.080 and len(blocking)>0
        clear.append(open_gap)

    # Zero-tangent Hermite is monotone over each interval, so extrema occur
    # at interval endpoints. Test the union of all channel breakpoints.
    cuts = sorted(set(t for g in s.kids for t,v in g.anim['keys']))
    extent = np.max(abs(tray[:,2]-CENTER))
    for start,end in zip(cuts,cuts[1:]):
        span = {k:sorted(_sample(g.anim['keys'],t) for t in (start,end))
                for k,g in nodes.items()}
        assert span['GateA'][1]<1e-6 or span['GateB'][1]<1e-6
        for gate,needle in (('GateA',0),('GateB',-166)):
            if span[gate][1]>1e-6:
                assert max(abs(x-needle) for x in span['Pressure'])<1e-6
            panel = pose(nodes[gate],0,verts[gate])
            if span['Sled'][1]+extent>=panel[:,:,2].min()-CENTER and \
               span['Sled'][0]-extent<=panel[:,:,2].max()-CENTER:
                assert span[gate][0]>=LIFT-1e-6
        s0,s1 = [_sample(nodes['Sled'].anim['keys'],t) for t in (start,end)]
        if abs(s1-s0)>1e-6:
            expected = 0 if s1>s0 else 180
            assert max(abs(x-expected) for x in span['Direction'])<1e-6

    n = 0
    if contacts:
        from embreex import rtcore_scene
        from embreex.mesh_construction import TriangleMesh

        def scene(tri):
            engine = rtcore_scene.EmbreeScene()
            mesh = TriangleMesh(engine,np.ascontiguousarray(tri,dtype='f'))
            return engine,mesh

        def test(engine,tri):
            p = np.ascontiguousarray(tri.reshape(-1,3),dtype='f')
            d = np.roll(tri,1,axis=1).reshape(-1,3)-p
            hits = engine.run(p,np.ascontiguousarray(d,dtype='f'),query='DISTANCE')
            assert np.all(hits>=.99999),p[hits<.99999][:5]

        fixed,static_mesh = scene(static)
        for name,g in nodes.items():
            # Each degree of freedom operates independently against the
            # fixed shell. Sweep uniformly in displacement, including ends.
            axis = g.anim['axis']
            low,high = np.min(g.anim['keys'],axis=0)[1],np.max(g.anim['keys'],axis=0)[1]
            for value in np.linspace(low,high,65):
                if axis=='rx':
                    geometry = verts[name]@rot((value,0,0)).T+g.p
                else:
                    geometry = verts[name]+g.p+np.eye(3)['xyz'.index(axis)]*value
                bounds(geometry)
                moving,mesh = scene(geometry)
                test(fixed,geometry)
                test(moving,static)
                n+=1
    return dict(triangles=s.count(),joints=len(nodes),seconds=DURATION,
                lights=len(s.lights),intervals=len(cuts)-1,
                moving_clearance_mm=round(float(1000*min(clear)),2),
                slide_gap_mm=round(float(1000*rail_gap),3),sampled_contact_poses=n)


if __name__=='__main__':
    import sys
    print(self_test('--contacts' in sys.argv))
