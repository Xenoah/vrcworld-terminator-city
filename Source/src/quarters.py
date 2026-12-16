"""HAB 03 — common room, galley, and twin nutrient-film propagation racks.

One unit is one metre. Static dressing is grouped for authoring only. Y is up.
The walking surface stays continuous, including both door thresholds.
"""
import math
import random

import numpy as np

DEEP = ('teal', '#28545b')
CLOTH = ('weave', '#477076')
LUMBAR = ('weave', '#597f80')
PILLOW = ('weave', '#d69b56')
RUG = ('weave', '#685650')
WALNUT = ('wood', '#965c3b')
LEATHER = ('hide', '#8f5135')
CREAM = ('weave', '#e5d4b3')
ROOTS = ('ink', '#493931')
FOLIAGE = [('leaf', c) for c in ['#72a43b', '#91ba43', '#356c31', '#447e38', '#779835']]


def build(s):
    _deck(s)
    _end(s.child('HabNorth', (0, 0, 11)), 'OBSERVATORY', '01')
    _end(s.child('HabSouth', (0, 0, 21), (0, 180, 0)), 'EVA DECK', '02')
    for side in (-1, 1):
        wall = s.child('HabWest' if side == -1 else 'HabEast',
                       (6 * side, 0, 16), (0, -90 * side, 0))
        _side(wall, side)
    _sofa(s.child('Library', (-5.79, 0, 16), (0, 90, 0)))
    _table(s.child('Bistro', (-3.87, 0, 16)))
    for i, direction in enumerate((-1, 1)):
        _chair(s.child('Chair%d' % i, (-3.11, 0, 16 + direction * 1.62),
                       (0, -149 if direction == 1 else -31, 0)))
    _galley(s.child('Galley', (-4, 0, 11.175)))
    _library(s.child('Shelf', (-4, 0, 20.825), (0, 180, 0)))
    rand = random.Random(1981)
    for i, z in enumerate((13.42, 18.58)):
        _cultivator(s.child('Nursery%d' % i, (5.83, 0, z), (0, -90, 0)), i, rand)
        _carriage(s, i, z)
    _bench(s.child('LabBench', (5.88, 0, 16), (0, -90, 0)), rand)
    _chart(s.child('MissionWall', (4, 0, 11.19)))
    _chart(s.child('SampleWall', (4, 0, 20.81), (0, 180, 0)), samples=True)
    # Moving nodes have world-aligned pivots. Static transforms are merged
    # during export. This scanner runs from right to left on the rear wall.
    g = s.child('HAB_GrowthHistory', (3.764, 1.81, 20.67))
    g.box('amber', (0, 0, 0), (.012, 1.224, .009))
    g.animate('x', [(0, 0), (7, -1.083), (12, 0)])


def _deck(s):
    # The central runner leads to both hatchways. Trims are flush in the deck.
    s.box('ink', (0, -.122, 16), (12.1, .20, 10))
    s.solid('Habitat deck', (0, -.11, 16), (12.1, .22, 10))
    for i in range(10):
        z = 11.5 + i
        for x in (-.78, .78):
            s.box('deck', (x, -.012, z), (1.554, .024, .994), b=.004)
        for sign in (-1, 1):
            s.box('steel', (sign * 1.633, -.01, z), (.14, .02, .997))
            s.box('amber' if i in (1, 4, 5, 8) else 'ochre',
                  (sign * 1.597, .001, z), (.019, .003, .82))
            for j in range(3):
                x = sign * (2.426 + j * 1.435)
                detailed = sign == 1 and j < 2 and i in (4, 5)
                s.box('wood' if sign == -1 else 'grey', (x, -.015 if detailed else -.012, z),
                      (1.429, .024, .994))
                if detailed:
                    tile = s.child('OrchardTile%d%d' % (i, j), (x, 0, z), (-90, 0, 0))
                    _laminate(tile, 'grey', 0, 0, 0, 1.429, .994, 14, 10)
            if i in (1, 8):
                # Painted double chevrons, laid flat.
                for k in (-1, 1):
                    s.box('frost', (sign * 1.22 + k * .064, .002, z), (.153, .003, .023),
                          (0, (-1 if i == 1 else 1) * k * 31, 0))
    # More shading samples at the feet of chairs and planters keep their
    # contact shadows attached to the floor under the low-angle sunshine.
    s.box(RUG, (-3.85, .001, 16), (3.76, .008, 4.41))
    fabric = s.child('Weave', (-3.85, .0074, 16), (-90, 0, 0))
    _laminate(fabric, RUG, 0, 0, 0, 3.76, 4.41, 40, 46)
    for sign in (-1, 1):
        s.box('ochre', (-3.85, .008, 16 + sign * 2.15), (3.65, .002, .014))
        s.box('ochre', (-3.85 + sign * 1.82, .008, 16), (.014, .002, 4.28))
    # Shallow roof beams leave 3.16 m even under the lighting channels.
    s.box('carbon', (0, 3.58, 16), (12.2, .14, 10))
    s.solid('Habitat ceiling', (0, 3.50, 16), (12.2, .28, 10))
    for i in range(6):
        z = 11.3 + 1.88 * i
        s.box('grey', (0, 3.362, z), (12, .31, .17), b=.033)
        s.box('hull', (0, 3.214, z), (11.3, .10, .245), b=.021)
        for sign in (-1, 1):
            s.box('hull', (sign * 5.41, 2.933, z), (1.21, .20, .245),
                  (0, 0, -sign * 39), b=.028)
            s.box('steel', (sign * 5.41, 2.85, z), (1.08, .045, .13),
                  (0, 0, -sign * 39))
        if i == 5:
            continue
        z += .94
        s.box('hull', (0, 3.418, z), (2.76, .20, 1.68), b=.025)
        s.box('grey', (0, 3.3, z), (1.27, .06, .61), b=.022)
        for j in range(13):
            s.box('ink', ((j - 6) * .087, 3.265, z), (.047, .015, .506))
        for sign in (-1, 1):
            s.box('hull', (sign * 3.994, 3.424, z), (3.955, .19, 1.68), b=.025)
            s.box('seal', (sign * 1.699, 3.361, z), (.526, .316, 1.68), b=.029)
            s.box('warm', (sign * 1.699, 3.209, z), (.401, .051, 1.562), b=.014)
            s.box('ink', (sign * 4.161, 3.318, z), (.23, .10, 1.661), b=.018)
            s.box('warm' if sign < 0 else 'lamp', (sign * 4.161, 3.267, z),
                  (.128, .018, 1.46))
        if i % 2 == 0:
            s.light((0, 2.84, z), '#ffebd5', 7.5, 5)
    s.light((-3.92, 2.8, 16), '#ffdcaa', 8, 5)
    s.light((3.60, 2.8, 16), '#f8feff', 7, 5)


def _laminate(s, m, x, y, z, width, height, cols, rows):
    """Inset face grid. The room lighting is sampled at these vertices."""
    vertices, faces = [], []
    for j in range(rows + 1):
        for i in range(cols + 1):
            vertices.append((x + width * (i / cols - .5), y + height * (j / rows - .5), z))
            if i < cols and j < rows:
                a = len(vertices) - 1
                b = a + cols + 1
                faces.extend([(a, a + 1, b), (a + 1, b + 1, b)])
    s.mesh(m, vertices, faces)


def _end(s, destination, index):
    for sign in (-1, 1):
        x = 3.785 * sign
        s.box('hull', (x, 1.825, .083), (4.57, 3.65, .166))
        s.solid('Hatch flank %s' % sign, (x, 1.825, .105), (4.57, 3.65, .21))
        dividers = (1.683, 2.2, 3.533, 4.866, 5.89)
        for left, right in zip(dividers, dividers[1:]):
            _laminate(s, 'hull', sign * (left + right) / 2, 1.69, .169,
                      right - left - .014, 2.956, 5, 10)
        s.box('teal', (x, .276, .177), (4.548, .104, .016))
        s.box('seal', (x, .1, .177), (4.54, .20, .038))
        s.box('steel', (1.592 * sign, 1.35, .179), (.18, 2.7, .082), b=.014)
        s.box('ink', (1.606 * sign, 1.35, .219), (.069, 2.61, .04))
        s.box('ice', (1.606 * sign, 1.78, .242), (.024, 1.49, .01))
        for j in range(3):
            s.box('ochre', (1.606 * sign, .51 + .09 * j, .242), (.059, .052, .01))
        # Vertical recessed seams along the composite panels.
        for j in range(3):
            s.box('grey', ((2.2 + j * 1.333) * sign, 1.63, .167), (.014, 2.85, .01))
        s.box('ink', (sign * 2.014, 1.64, .191), (.337, .533, .03), b=.012)
        s.label('HAB', (sign * 2.014, 1.774, .21), .274, .091, m='frost')
        s.label('03', (sign * 2.014, 1.565, .21), .258, .182, m='ochre')
    s.box('hull', (0, 3.15, .083), (3, 1, .166))
    s.solid('Header', (0, 3.15, .105), (3, 1, .21))
    s.box('ink', (0, 2.886, .198), (3.366, .467, .093), b=.025)
    s.label(destination, (0, 2.887, .248), 2.28, .194, m='warm')
    s.label(index, (-1.424, 2.887, .248), .28, .194, m='amber')
    for k in (-1, 1):
        s.box('lamp', (1.422 + k * .047, 2.908, .249), (.139, .035, .009),
              (0, 0, -k * 42))
    s.box('lamp', (1.422, 2.865, .249), (.035, .169, .009))


def _side(s, side):
    s.solid('Cabin wall', (0, 1.825, -.042), (10, 3.65, .362))
    s.box('grey', (0, .479, -.12), (10, .958, .40))
    s.box('grey', (0, 3.188, -.12), (10, .924, .40))
    s.box('seal', (0, .104, .095), (10, .208, .071))
    s.box('wood', (0, .898, .13), (10, .115, .147), b=.019)
    s.box('warm', (0, .819, .126), (9.73, .019, .039))
    s.box('ink', (0, 3.118, .078), (10, .694, .113))
    for i in range(5):
        x = (i - 2) * 1.88
        _laminate(s, 'hull', x, 3.056, .139, 1.83, .548, 8, 3)
        s.box('ink', (x, 2.893, .155), (1.479, .051, .031))
        s.box('warm' if side < 0 else 'lamp', (x, 2.888, .172), (1.32, .018, .019))
        s.box('grey', (x, 3.083, .144), (.796, .099, .014))
        for j in range(12):
            s.box('ink', (x + (j - 5.5) * .061, 3.083, .154), (.028, .064, .008))
    for i in range(8):
        s.box('hull', ((i - 3.5) * 1.25, .518, .087), (1.223, .567, .064), b=.019)
    centers = (-2.764, 0, 2.764) if side == -1 else (0,)
    half = 1.24
    outer = centers[-1] + half
    for sign in (-1, 1):
        s.box('hull', (sign * (5 + outer) / 2, 1.842, -.12), (5 - outer, 1.768, .40))
        if side == -1:
            s.box('hull', (sign * 1.382, 1.842, -.12), (.284, 1.768, .40))
        else:
            for j in range(4):
                s.box('grey', (sign * (1.843 + j * .875), 1.844, .096),
                      (.848, 1.756, .052), b=.012)
    for center in centers:
        _porthole(s.child('Port%g' % center, (center, 1.842, 0)))


def _porthole(s):
    # Four concentric, chamfered pressure frames. The tapered reveal closes
    # the entire rectangular aperture, including the four diagonal corners.
    def profile(x, y, cut, z):
        return [(x - cut, y, z), (-x + cut, y, z), (-x, y - cut, z),
                (-x, -y + cut, z), (-x + cut, -y, z), (x - cut, -y, z),
                (x, -y + cut, z), (x, y - cut, z)]
    rings = [
        ('steel', profile(1.287, .921, .003, .086)),
        ('hull', profile(1.276, .905, .194, .105)),
        ('hull', profile(1.221, .849, .227, .172)),
        ('steel', profile(1.123, .753, .198, .166)),
        ('seal', profile(1.051, .682, .177, -.080)),
        ('grey', profile(1.018, .650, .175, -.118)),
        ('hull', profile(1.138, .765, .212, -.320)),
        ('grey', profile(1.224, .868, .195, -.345)),
        ('grey', profile(1.257, .893, .002, -.325)),
    ]
    for (m, outer), (_, inner) in zip(rings, rings[1:]):
        f = []
        for i in range(8):
            j = (i + 1) % 8
            f.extend([(i, j, j + 8), (i, j + 8, i + 8)])
        s.mesh(m, outer + inner, f)
    glass = rings[5][1]
    s.mesh('glass', glass, [(0, i, i + 1) for i in range(1, 7)])
    for x in (-1.167, 1.167):
        for y in (-.517, 0, .517):
            s.cyl('nickel', (x, y, .161), (x, y, .183), .027, 6)
    for y in (-.801, .801):
        for x in (-.82, -.395, .395, .82):
            s.cyl('nickel', (x, y, .163), (x, y, .183), .025, 6)
    s.box('ink', (0, -.8, .166), (.55, .078, .033))
    s.label('LAMINATE   9.4', (0, -.8, .185), .488, .045, m='frost')


def _cushion(s, name, material, p, size, rotation=None, back=False, power=.30, trim=None):
    """Rounded upholstery with smooth superelliptic normals and welt cords."""
    g = s.child(name, p, rotation)
    if back:
        g = g.child('Upright', (0, 0, 0), (90, 0, 0))
        size = (size[0], size[2], size[1])
    scale = np.asarray(size) * .5
    def signed(value, exponent):
        return np.sign(value) * np.abs(value) ** exponent
    slices, bands = 16, 8
    # Preserve identical cross-sections where the cushion meets its welt.
    angle = np.arange(slices) * (2 * math.pi / slices)
    around = np.column_stack([np.cos(angle), np.zeros(slices), np.sin(angle)])
    vertices, faces = [], []
    top, bottom = (bands - 1) * slices + 1, (bands - 1) * slices
    for j in range(1, bands):
        phi = (j / bands - .5) * math.pi
        vertices.extend(around * math.cos(phi) + [0, math.sin(phi), 0])
        for i in range(slices):
            a = (j - 1) * slices + i
            b = (j - 1) * slices + (i + 1) % slices
            if j == 1:
                faces.append((bottom, a, b))
            if j == bands - 1:
                faces.append((top, b, a))
            else:
                faces.extend([(a, a + slices, b), (b, a + slices, b + slices)])
    vertices.extend([(0, -1, 0), (0, 1, 0)])
    v = np.asarray(vertices)
    v[abs(v) < 1e-12] = 0
    n = signed(v, 2 - power) / scale
    n /= np.linalg.norm(n, axis=1)[:, None]
    g.mesh(material, signed(v, power) * scale, faces, normals=n)
    if trim:
        ring = signed(around, power) * scale
        g.pipe(trim, list(ring) + [ring[0]], .004, 5)


def _sofa(s):
    s.solid('Window divan', (0, .467, .452), (3.873, .934, .88))
    s.box('ink', (0, .172, .411), (3.63, .326, .688), b=.033)
    s.box('wood', (0, .287, .447), (3.86, .115, .878), b=.032)
    s.box('warm', (0, .224, .762), (3.47, .018, .021))
    for i in range(4):
        x = (i - 1.5) * .886
        _cushion(s, 'Base%d' % i, CLOTH, (x, .417, .498), (.879, .17, .765), trim=DEEP)
        _cushion(s, 'Lumbar%d' % i, LUMBAR, (x, .692, .166), (.878, .557, .219),
                 (-12, 0, 0), back=True)
        for j in (-1, 1):
            s.cyl(DEEP, (x + .169 * j, .738, .244), (x + .169 * j, .742, .273), .017, 8)
    for k in (-1, 1):
        s.box('wood', (k * 1.838, .496, .427), (.135, .442, .804), b=.032)
        s.box(CLOTH, (k * 1.838, .727, .421), (.149, .088, .774), b=.034)
        _cushion(s, 'Ochre%d' % k, PILLOW, (k * 1.431, .709, .469), (.479, .456, .204),
                 (-15, -15 * k, -7 * k), back=True, power=.583, trim=CREAM)
        _cushion(s, 'Cream%d' % k, CREAM, (k * 1.106, .613, .446), (.402, .251, .199),
                 (-16, -11 * k, -5 * k), back=True, power=.647, trim=PILLOW)


def _chair(s):
    s.solid('Reading chair', (0, .464, -.031), (.84, .928, .836))
    for k in (-1, 1):
        s.pipe('steel', [(k * .35, .362, .288), (k * .343, .077, .342),
                         (k * .34, .036, .294), (k * .34, .036, -.307),
                         (k * .345, .075, -.346), (k * .345, .688, -.345)],
               .026, 8)
        s.pipe('steel', [(k * .367, .357, .216), (k * .367, .649, .216),
                         (k * .367, .67, -.338)], .016, 8)
        s.box('wood', (k * .367, .681, -.048), (.081, .054, .674), b=.021)
    s.box('wood', (0, .317, 0), (.772, .104, .712), b=.044)
    _cushion(s, 'Seat', LEATHER, (0, .425, .045), (.682, .152, .66), trim=PILLOW)
    _cushion(s, 'Back', LEATHER, (0, .713, -.291), (.673, .541, .177),
             (-11, 0, 0), back=True, trim=PILLOW)
    s.box('wood', (0, .677, -.393), (.802, .425, .054), (-11, 0, 0), b=.018)


def _mug(s, mat='frost'):
    s.cyl(mat, (0, 0, 0), (0, .10, 0), .039, 16, .048)
    s.ring(mat, (0, .102, 0), (0, 1, 0), .046, .0035, 16, 5)
    s.cyl(ROOTS, (0, .099, 0), (0, .101, 0), .043, 16)
    s.pipe(mat, [(.04, .083, 0), (.066, .083, 0), (.075, .073, 0),
                 (.074, .04, 0), (.065, .026, 0), (.039, .026, 0)], .0065)
    s.cyl('ochre', (0, .078, 0), (0, .088, 0), .0467, 16, .0475)


def _table(s):
    s.solid('Pedestal', (0, .30, 0), (1.11, .60, 1.11))
    s.cyl('steel', (0, .009, 0), (0, .053, 0), .343, 24, .301)
    s.cyl('ink', (0, .053, 0), (0, .548, 0), .133, 16, .113)
    s.cyl('ochre', (0, .401, 0), (0, .426, 0), .12, 16)
    s.cyl('steel', (0, .512, 0), (0, .562, 0), .605, 40, .636)
    s.cyl('wood', (0, .562, 0), (0, .598, 0), .638, 40, .627)
    for i, (x, z, yaw) in enumerate([(-.214, -.268, 30), (.162, .332, 181)]):
        s.cyl('ink', (x, .598, z), (x, .605, z), .089, 12)
        _mug(s.child('Coffee%d' % i, (x, .605, z), (0, yaw, 0)), ['teal', 'frost'][i])
    g = s.child('Atlas', (.153, .599, -.163), (0, 62, 0))
    g.box(DEEP, (0, .019, 0), (.243, .038, .303), b=.006)
    g.box('hull', (.009, .019, 0), (.232, .024, .301))
    g.label('LUNAR', (0, .039, -.093), .185, .039, (-90, 0, 0), 'frost')
    g.label('GEOLOGY', (0, .039, -.055), .185, .039, (-90, 0, 0), 'frost')
    g.cyl('ochre', (0, .037, .058), (0, .039, .058), .059, 24)
    g.cyl(DEEP, (-.016, .039, .052), (-.016, .040, .052), .054, 24)
    # Reading pad with column, byline, page number and orange bookmark.
    g = s.child('Journal', (-.265, .598, .152), (0, -88, 0))
    g.box('ink', (0, .011, 0), (.311, .022, .21), b=.009)
    g.box(CREAM, (0, .023, 0), (.292, .006, .198))
    g.label('FIELD NOTES', (-.067, .027, -.075), .124, .014, (-90, 0, 0))
    for i in range(11):
        g.box('grey', (-.069, .027, -.049 + .011 * i), (.098 + (i % 3) * .006, .001, .002))
    g.box('ink', (.068, .027, .008), (.098, .001, .133))
    g.box('ochre', (.075, .028, .077), (.01, .002, .092))


def _base(s, width, top, depth, count=4, color='hull'):
    s.box('ink', (0, top / 2, depth * .425), (width - .106, top, depth * .85), b=.018)
    for i in range(count):
        x = (i - (count - 1) / 2) * (width - .056) / count
        w = (width - .056) / count - .013
        s.box(color, (x, top / 2 + .031, depth * .867), (w, top - .18, depth * .137), b=.019)
        s.box('ink', (x, top - .154, depth * .94), (.235, .047, .011))
        s.box('steel', (x, top - .14, depth * .95), (.181, .018, .038), b=.005)
    s.box('wood', (0, top - .033, depth / 2), (width, .066, depth), b=.024)
    s.box('warm', (0, .111, depth * .858), (width - .177, .014, .026))


def _galley(s):
    s.solid('Coffee station', (0, 1.31, .409), (3.24, 2.62, .825))
    _base(s, 3.22, .92, .82, 5, DEEP)
    s.box('grey', (0, 1.447, .043), (3.21, 1.114, .079))
    for j in range(23):
        s.box(WALNUT, ((j - 11) * .137, 1.435, .093), (.12, 1.042, .04), b=.007)
    s.box('ink', (0, 2.281, .219), (3.21, .656, .431), b=.027)
    s.box('warm', (0, 1.945, .318), (2.966, .031, .125))
    for i in range(4):
        x = (i - 1.5) * .794
        s.box('hull', (x, 2.28, .441), (.782, .609, .066), b=.018)
        s.box('steel', (x, 2.051, .471), (.248, .027, .044), b=.008)
        s.label(('TEA', 'WATER', 'MEALS', 'FILTERS')[i], (x, 2.283, .477), .49, .063)
    # Espresso dispenser with warming plate, two nozzles and service indicator.
    s.box('steel', (-.97, 1.277, .298), (.878, .709, .361), b=.052)
    s.box('ink', (-.97, 1.489, .498), (.904, .343, .387), b=.044)
    s.box('steel', (-.97, .964, .558), (.839, .089, .351), b=.023)
    for i in range(11):
        s.box('ink', (-.97 + (i - 5) * .069, 1.009, .601), (.026, .006, .20))
    for i, x in enumerate((-1.137, -.803)):
        s.cyl('nickel', (x, 1.269, .58), (x, 1.339, .58), .05, 12, .069)
        s.cyl('steel', (x, 1.545, .669), (x, 1.545, .713), .048)
        s.cyl('aqua', (x, 1.545, .714), (x, 1.545, .719), .024)
        _mug(s.child('Cup%d' % i, (x, 1.013, .576)))
    s.label('NIGHT SHIFT', (-.97, 1.421, .695), .533, .061, m='warm')
    # Galley sink and mixer.
    s.box('nickel', (.823, .923, .483), (.924, .027, .538), b=.011)
    s.box('seal', (.823, .937, .483), (.851, .004, .462))
    s.box('steel', (.823, .94, .483), (.788, .003, .417))
    s.cyl('ink', (.713, .942, .426), (.713, .945, .426), .052)
    s.pipe('nickel', [(.823, .891, .157), (.823, 1.26, .157), (.823, 1.32, .222),
                      (.823, 1.32, .366), (.823, 1.272, .414)], .026, 12)
    for sign in (-1, 1):
        x = .823 + sign * .19
        s.cyl('steel', (x, .919, .16), (x, .979, .16), .047)
        s.cyl('red' if sign < 0 else 'teal', (x, .979, .16), (x, .983, .16), .034)
    for i, x in enumerate((-.315, -.123, .069)):
        s.cyl(('hull', 'teal', 'ochre')[i], (x, .92, .351), (x, 1.177 - i * .039, .351), .082)
        s.cyl('steel', (x, 1.177 - i * .039, .351), (x, 1.21 - i * .039, .351), .086)
    s.light((0, 1.803, .77), '#ffcb91', 1.62, 2.8)


def _library(s):
    s.solid('Archive', (0, 1.298, .301), (3.18, 2.597, .611))
    _base(s, 3.18, .726, .61, 4, WALNUT)
    s.box('ink', (0, 1.642, .055), (3.17, 1.853, .103))
    for sign in (-1, 1):
        for pos in (.433, 1.543):
            s.box('wood', (sign * pos, 1.649, .244), (.081, 1.854, .482), b=.018)
    for i in range(4):
        y = 1.174 + i * .455
        s.box('wood', (0, y, .249), (3.168, .064, .48), b=.017)
        s.box('warm', (0, y - .033, .393), (2.956, .014, .056))
    rng = random.Random(634)
    for j in range(4):
        y = .726 if not j else 1.206 + (j - 1) * .455
        for side in (-1, 1):
            x = .496
            for i in range(rng.randint(7, 12)):
                h = rng.uniform(.203, .342)
                w = rng.uniform(.044, .091)
                d = rng.uniform(.236, .31)
                m = rng.choice(['hull', 'teal', 'ink', 'ochre', 'red', 'grey', WALNUT])
                xx = side * (x + w / 2)
                s.box(m, (xx, y + h / 2, .129 + d / 2), (w, h, d))
                s.box('hull', (xx, y + h * .789, .131 + d), (.742 * w, .015, .006))
                if i % 2:
                    s.label('%02d' % (17 * j + i), (xx, y + .059, .137 + d),
                            .73 * w, .024, m='frost')
                x += w + .005
    # A small brass armillary in the library's open niche.
    s.cyl('wood', (0, 2.116, .309), (0, 2.151, .309), .134, 20, .116)
    s.cyl('nickel', (0, 2.151, .309), (0, 2.273, .309), .017)
    s.ring('ochre', (0, 2.30, .309), (0, 0, 1), .158, .007, 28, 5)
    s.ring('nickel', (0, 2.30, .309), (-.32, .919, .31), .153, .004, 28, 5)
    s.ring('ochre', (0, 2.30, .309), (.93, .40, .21), .148, .006, 28, 5)
    s.ball('teal', (0, 2.30, .309), (.144, .144, .144))
    s.ball('hull', (-.142, 2.252, .29), (.036, .036, .036))
    s.cyl('nickel', (-.051, 2.151, .309), (.051, 2.449, .309), .005, 6)
    s.box('hull', (0, 1.38, .25), (.621, .347, .266), b=.049)
    s.box('steel', (0, 1.849, .213), (.679, .369, .205), b=.035)
    s.box('ink', (0, 1.848, .318), (.606, .279, .023), b=.007)
    s.label('LUNAR LIBRARY', (0, 1.911, .332), .523, .062, m='warm')
    s.label('LOAN  14 DAYS', (0, 1.807, .332), .441, .046, m='frost')
    s.box('seal', (0, 1.417, .387), (.414, .024, .026))
    s.label('RETURN', (0, 1.314, .389), .307, .047)
    for x in (-.203, .203):
        s.box(DEEP, (x, .882, .263), (.321, .31, .287), b=.018)
        s.box('steel', (x, .899, .426), (.115, .047, .046), b=.014)
    s.light((0, 1.909, .82), '#ffce96', 1.59, 2.75)


def _leaf(s, m, p, yaw, span, rise, curl, width, seed, n=5):
    """A creased leaf with an arched, curved midrib and asymmetric margins."""
    u, v = math.cos(yaw), math.sin(yaw)
    x, y, z = p
    points, faces = [], []
    for i in range(n + 1):
        q = i / n
        d = span * (q ** 1.34)
        h = rise * q + curl * math.sin(math.pi * q)
        half = width * (.063 + .94 * math.sin(math.pi * q ** 1.28) ** .64)
        skew = width * math.sin(seed + q * 4) * .25
        for j in (-1, 0, 1):
            a = j * half + skew
            dx = d + j * width * .14 * q
            lip = (abs(j) * .32 + j * math.sin(q * 8 + seed) * .24) * half
            points.append((x + dx * u - a * v, y + h + lip, z + dx * v + a * u))
        if i < n:
            l = i * 3
            faces.extend([(l, l + 1, l + 3), (l + 1, l + 4, l + 3),
                          (l + 1, l + 2, l + 4), (l + 2, l + 5, l + 4)])
    s.mesh(m, points, faces + [tuple(reversed(f)) for f in faces])


def _greens(s, p, scale, rand, chard):
    x, y, z = p
    s.cyl('seal', (x, y - .029, z), (x, y + .009, z), .081, 8, .084)
    s.cyl(ROOTS, (x, y + .008, z), (x, y + .012, z), .068, 8)
    phase = rand.random() * math.pi
    for i in range(10):
        mat = FOLIAGE[(i + chard) % len(FOLIAGE)]
        if chard and i % 5 == 3:
            mat = ('leaf', '#9f3736')
        r = scale * rand.uniform(.166, .201)
        length = 1 if chard else 1.21
        _leaf(s, mat, (x, y + .011, z), phase + i * 2.39996,
              r * (1 - i * .088) * length, r * (.51 + i * .109) / length,
              r * rand.uniform(.29, .696), r * (.478 - i * .02), i)


def _cultivator(s, idx, rand):
    s.solid('Culture rack %d' % idx, (0, 1.3625, .565), (2.168, 2.725, 1.141))
    _base(s, 2.161, .466, .946, 4, 'hull')
    s.box(DEEP, (0, 1.498, .029), (2.093, 2.275, .095))
    _laminate(s, 'grey', 0, 1.495, .083, 2.01, 2.024, 9, 9)
    for k in (-1, 1):
        x = k * 1.023
        for d in (.136, .86):
            s.box('steel', (x, 1.55, d), (.094, 2.182, .092), b=.014)
            s.box('hull', (x, 1.55, d + .051), (.062, 2.182, .021))
        for j in range(3):
            y = .543 + .663 * j
            s.box('grey', (x, y, .496), (.081, .138, .773), b=.021)
        for j in range(2):
            s.pipe(['nickel', 'ochre'][j], [(x, .179, .34 + j * .14),
                   (x, 2.298, .34 + j * .14), (x * .889, 2.412, .34 + j * .14),
                   (x * .889, 2.516, .34 + j * .14)], .028, 8)
    for i in range(3):
        y = .486 + .663 * i
        s.box('ink', (0, y, .534), (2.144, .081, .87), b=.021)
        s.box('hull', (0, y + .062, .515), (1.94, .089, .743), b=.028)
        s.box('ochre', (0, y + .051, .889), (1.839, .019, .009))
        s.box('grey', (0, y + .551, .529), (1.921, .067, .614), b=.018)
        for k in (-1, 1):
            z = .52 + k * .167
            s.box('warm' if k == -1 else 'lamp', (0, y + .514, z), (1.83, .029, .131))
            for j in range(5):
                x = (j - 2) * .368 + k * .034
                _greens(s, (x, y + .106, z), rand.uniform(.802, 1.141), rand,
                        (idx + i) % 2 == 1)
        s.box('ink', (-.655, y + .066, .902), (.515, .086, .023))
        s.label('R%d  %s' % (i + 1, ['COS', 'CHARD'][(idx + i) % 2]),
                (-.655, y + .066, .916), .479, .056, m='frost')
        s.box('aqua', (.856, y + .066, .903), (.069, .026, .016))
        s.light((0, y + .46, .751), '#fffad8', 2.48, 2.18)
    s.box('hull', (0, 2.558, .477), (2.168, .253, .971), b=.038)
    s.box(DEEP, (0, 2.562, .964), (2.019, .179, .02))
    s.label('PROPAGATION   0%d' % (idx + 1), (-.197, 2.56, .978), 1.435, .119, m='warm')
    s.label('EC 1.6', (.78, 2.56, .978), .309, .097, m='aqua')
    # Inspection head rides a guide over the plants. All travel remains inside
    # the collision envelope. Each unit pauses at the end of the row.
    for y, depth, radius in [(2.38, 1.022, .027), (.501, 1.057, .019)]:
        s.cyl('nickel', (-1.002, y, depth), (1.002, y, depth), radius)
        for side in (-1, 1):
            s.box('steel', (side * 1.018, y, .977), (.081, .119, .247), b=.014)
            s.cyl('nickel', (side * 1.018, y, 1.095), (side * 1.018, y, 1.113), .022, 6)


def _carriage(s, idx, z):
    direction = 1 if idx == 0 else -1
    drive = s.child('HAB_SpectralCarriage%d' % idx, (4.766, 1.443, z - direction * .847))
    drive.animate('z', [(0, 0), (1.6 + idx, 0), (10 + idx, direction * 1.694),
                        (13.5 + idx, direction * 1.694), (22 + idx, 0), (23 + idx, 0)])
    g = drive.child('Sensor', (0, 0, 0), (0, -90, 0))
    g.box('steel', (0, 0, .012), (.04, 1.80, .036), b=.008)
    g.box('orange', (0, .929, -.031), (.207, .099, .12), b=.019)
    g.box('hull', (0, -.936, -.004), (.119, .082, .091), b=.016)
    for j in (-1, 0, 1):
        g.box('ink', (0, .663 * j, .003), (.135, .113, .092), b=.014)
        g.box('ice', (0, .663 * j + .009, .052), (.076, .023, .009))


def _bench(s, rand):
    s.solid('Nutrient controls', (0, .651, .367), (2.512, 1.302, .738))
    _base(s, 2.512, .942, .735, 4, 'grey')
    s.box('ink', (.595, .952, .373), (1.02, .024, .526))
    for i in range(7):
        x = .191 + .132 * i
        h = rand.uniform(1.113, 1.246)
        s.cyl('hull', (x, .964, .299), (x, h, .299), .047)
        s.cyl('grey', (x, h, .299), (x, h + .042, .299), .047, 10, .031)
        s.cyl(['ochre', 'red', 'teal'][i % 3], (x, h + .042, .299),
              (x, h + .064, .299), .033, 10)
        s.cyl(DEEP, (x, 1.034, .299), (x, 1.062, .299), .048, 10)
    s.box('carbon', (-.568, 1.043, .357), (.968, .214, .591), b=.024)
    s.box('steel', (-.568, 1.154, .374), (.854, .027, .457), b=.01)
    s.label('02.4 G', (-.387, 1.044, .656), .391, .082, m='aqua')
    for i in range(3):
        s.cyl('ochre', (-.946 + .119 * i, 1.043, .636), (-.946 + .119 * i, 1.043, .672), .04)
    for i, x in enumerate((-.77, -.421)):
        s.cyl('frost', (x, 1.169, .374), (x, 1.187, .374), .144, 16)
        s.cyl('frost', (x, 1.187, .374), (x, 1.22, .374), .144, 16, .151, cap=False)
        _greens(s, (x, 1.186, .374), .579, rand, i)
    _orchard(s.child('Kumquat', (0, 0, 2.622)), rand)


def _orchard(s, rand):
    s.solid('Dwarf citrus', (0, 1.121, 0), (1.15, 2.24, 1.15))
    for m, low, high, a, b in [('steel', 0, .056, .452, .42),
                               ('ink', .056, .602, .347, .397),
                               ('ochre', .405, .427, .387, .391),
                               ('hull', .541, .867, .396, .572),
                               ('steel', .867, .9, .572, .572),
                               ('wood', .9, .946, .584, .568),
                               ('ink', .946, .957, .484, .484),
                               (ROOTS, .957, .959, .445, .445)]:
        s.cyl(m, (0, low, 0), (0, high, 0), a, 28, b)
    s.ring('warm', (0, .585, 0), (0, 1, 0), .413, .014, 32, 5)
    for i in range(34):
        a = rand.uniform(0, 6.28)
        d = rand.uniform(.16, .396)
        s.ball('stone' if i % 3 else 'dust', (math.cos(a) * d, .966, math.sin(a) * d),
               (.079, .044, .066), 6, 3)
    s.pipe(WALNUT, [(0, .937, 0), (-.053, 1.161, .039),
                   (.042, 1.374, .018), (.028, 1.563, -.036), (-.04, 1.942, -.012)], .042)
    for i in range(14):
        a = i * 2.39996
        d = .335 - max(0, i - 7) * .031
        h = 1.483 + .047 * i
        x, z = math.cos(a) * d, math.sin(a) * d
        s.pipe(WALNUT, [(0, h - .253, 0), (x * .714, h - .176, z * .714), (x, h, z)],
               .018, 6)
        for j in range(11):
            scale = rand.uniform(.632, 1.181)
            _leaf(s, FOLIAGE[(i + j) % 5], (x, h, z), j * 2.39 + a, .187 * scale,
                  .089 * math.sin(j) + .061, .047, .058 * scale, j, 4)
        if i % 3 != 1:
            s.cyl('leaf', (x, h, z), (x, h - .034, z), .005, 5)
            s.ball('ochre' if i % 2 else ('orange', '#fc9627'), (x, h - .049, z),
                   (.089, .096, .089), 10, 5)
    for k in (-1, 1):
        s.cyl('steel', (.454 * k, 2.416, 0), (.454 * k, 3.372, 0), .012)
    s.ring('steel', (0, 2.442, 0), (0, 1, 0), .449, .039, 32, 6)
    s.ring('warm', (0, 2.408, 0), (0, 1, 0), .449, .023, 32, 6)
    s.light((0, 2.34, 0), '#fff5cf', 1.82, 2.77)


def _chart(s, samples=False):
    s.solid('Growth chart' if samples else 'Habitat display', (0, 1.79, .062), (3.1, 1.75, .166))
    s.box('wood', (0, 1.79, .029), (3.099, 1.747, .073), b=.023)
    s.box('ink', (0, 1.79, .07), (3.012, 1.678, .039), b=.011)
    for k in (-1, 1):
        s.box('steel', (k * 1.388, .805, .031), (.129, .411, .069), b=.016)
        s.box('ochre', (k * 1.388, .668, .076), (.086, .051, .022))
    s.box('lamp', (0, .912, .059), (2.694, .014, .044))
    s.light((0, .857, .245), '#dcf8ff', .75, 1.43)
    s.label('HABITAT    03', (-.672, 2.382, .096), 1.274, .104, m='aqua')
    s.label('LIFE SCIENCES' if samples else 'TERMINATOR CITY',
            (-.672, 2.143, .096), 1.273, .19, m='warm')
    s.box('ochre', (-.686, 1.984, .099), (1.258, .012, .012))
    for i, (key, value) in enumerate(zip(
            ['EC', 'PH', 'FLOW', 'LUX'] if samples else ['TEMP', 'O2', 'RH', 'CO2'],
            ['1.6 MS/CM', '6.2', '2.8 L/MIN', '19 800'] if samples else ['21.5 C', '20.9 %', '48 %', '610 PPM'])):
        y = 1.839 - .18 * i
        s.label(key, (-1.139, y, .098), .319, .105, m='frost', align='left')
        s.label(value, (-.457, y, .098), .793, .105, m='ice', align='right')
    if not samples:
        s.cyl(DEEP, (.762, 1.79, .089), (.762, 1.79, .104), .477, 48)
        s.cyl('ink', (.659, 1.87, .104), (.659, 1.87, .111), .443, 48)
        s.ring('ochre', (.762, 1.79, .11), (0, 0, 1), .556, .005, 48, 4)
        s.cyl('warm', (1.154, 2.182, .11), (1.154, 2.182, .124), .048, 16)
        s.box('hull', (.779, 1.79, .114), (1.183, .009, .008), (0, 0, 27))
        s.label('LUNA', (.737, 1.883, .13), .356, .097, m='frost')
    else:
        for j in range(4):
            y = 1.287 + j * .292
            s.box(DEEP, (.789, y, .101), (1.214, .019, .012))
            s.pipe('aqua', [(.201 + k * .052, y + .128 + .055 * math.sin(k * .721 + j * 5) +
                            .024 * math.sin(k * 1.746), .128) for k in range(23)], .006, 5)


def _self_test():
    """Run with python src/quarters.py. Separate from Unity or VRChat testing."""
    from scipy.spatial.transform import Rotation
    from fabricate import Part
    from surfaces import mat

    s = Part('quarters')
    build(s)
    root = s.collect()
    solids = root['solids']
    all_nodes = [root] + root['kids']
    assert len(root['kids']) == 3
    assert s.count() <= 90000
    print('HAB 03:', s.count(), 'triangles,', len(solids), 'colliders,',
          len(root['lights']), 'light sources')
    for node in all_nodes:
        for material, submeshes in node['geometry'].items():
            mat(material)
            for vertices, indices, uv, normals in submeshes:
                assert np.isfinite(vertices).all()
                assert uv is None or np.isfinite(uv).all()
                assert normals is None or np.isfinite(normals).all()
                assert indices.min() >= 0 and indices.max() < len(vertices)
                a, b, c = vertices[indices].transpose(1, 0, 2)
                assert np.linalg.norm(np.cross(b - a, c - a), axis=1).min() > 1e-10

    def box_bounds(c):
        r = Rotation.from_quat(c['q']).as_matrix()
        extent = abs(r) @ np.asarray(c['size']) / 2
        return c['p'] - extent, c['p'] + extent

    for c in solids:
        lo, hi = box_bounds(c)
        if c['name'] == 'Habitat deck':
            assert abs(hi[1]) < 1e-6 and lo[2] <= 11 and hi[2] >= 21
        if hi[1] <= .001 or lo[1] >= 2.65 - 1e-6:
            continue
        clear = 1.5 if c['name'].startswith('Hatch flank') else 1.6
        assert lo[0] >= clear - 1e-6 or hi[0] <= -clear + 1e-6, c['name']
    print('Clear passage 3.2 m, doors 3.0 x 2.65 m')

    # Each motion uses a single axis with zero-tangent ease, so its swept
    # bounding box is enclosed by the extrema of its key positions.
    stationary = [(m, v.min(0), v.max(0)) for m, meshes in root['geometry'].items()
                  for v, _, _, _ in meshes]
    for node in root['kids']:
        anim = node['anim']
        assert anim['mode'] == 'ease' and node['q'] == [0., 0., 0., 1.]
        assert anim['keys'][0][1] == anim['keys'][-1][1] == 0
        dir_axis = np.eye(3)['xyz'.index(anim['axis'])]
        displacements = np.asarray([d for _, d in anim['keys']])[:, None] * dir_axis
        offsets = np.array(node['p']) + displacements
        chart = node['name'] == 'HAB_GrowthHistory'
        shell = 'Growth chart' if chart else 'Culture rack ' + node['name'][-1]
        low, high = box_bounds(next(c for c in solids if c['name'] == shell))
        rails = 0
        for m, meshes in node['geometry'].items():
            for v, _, _, _ in meshes:
                a, b = v.min(0) + offsets.min(0), v.max(0) + offsets.max(0)
                assert (a > low).all() and (b < high).all()
                for surface, lo, hi in stationary:
                    if (lo < b).all() and (hi > a).all():
                        assert surface == 'nickel' and m in ('orange', 'hull'), (surface, m)
                        rails += 1
        assert rails == (0 if chart else 2)
        print(node['name'], 'period', anim['keys'][-1][0], 's, stroke',
              float(np.ptp(displacements, axis=0).max()), 'm, rail contacts', rails)


if __name__ == '__main__':
    _self_test()
