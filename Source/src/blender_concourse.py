"""Native Blender authoring for two Metropolitan Lunar Survey directories.

Coordinates within the face are in metres, right/up/out from an observer
facing south. Each part is individually editable. Lettering uses Blender's
built-in Bfont and all case bevels remain live on their source meshes.
"""
from math import cos, sin, pi
import bmesh
import bpy
from mathutils import Matrix


# In the south-facing concourse view, screen right is west (world -X).
FACE = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0),
               (0, 1, 0, 0), (0, 0, 0, 1)))


def _cut(w, h, c):
    x, y = w * .5, h * .5
    if not c:
        return [(-x, -y), (x, -y), (x, y), (-x, y)]
    return [(-x+c, -y), (x-c, -y), (x, -y+c), (x, y-c),
            (x-c, y), (-x+c, y), (-x, y-c), (-x, -y+c)]


def _circle(n, radius, angle=0):
    return [(radius*cos(angle+i*2*pi/n), radius*sin(angle+i*2*pi/n))
            for i in range(n)]


class _Directory:
    def __init__(self, ctx, east):
        self.ctx = ctx
        self.east = east
        self.serial = 'E' if east else 'W'
        self.prefix = 'Directory ' + self.serial + ' | '
        self.origin = Matrix.Translation((9. if east else -9., -4.2, 1.05)) @ FACE

    def _place(self, name, data, x, y, d):
        obj = bpy.data.objects.new(self.prefix + name, data)
        self.ctx.collection.objects.link(obj)
        obj.parent = self.ctx.root
        obj.matrix_basis = self.origin @ Matrix.Translation((x, y, d))
        return obj

    def loft(self, name, x, y, d, sections, base, cap=None, bevel=0):
        """Closed BMesh solid through parallel bevel, boss or gasket profiles."""
        mesh = bpy.data.meshes.new(self.prefix + name)
        mesh.materials.append(self.ctx.mat(base))
        if cap:
            mesh.materials.append(self.ctx.mat(cap))
        bm = bmesh.new()
        previous = None
        for depth, ring in sections:
            vertices = [bm.verts.new((u, v, depth)) for u, v in ring]
            if previous is None:
                bm.faces.new(vertices[::-1])
            else:
                assert len(previous) == len(vertices)
                for i in range(len(vertices)):
                    bm.faces.new((previous[i-1], previous[i], vertices[i], vertices[i-1]))
            previous = vertices
        bm.faces.new(previous).material_index = int(bool(cap))
        bm.normal_update()
        # Project in metres for the shared brushed-metal and porcelain maps.
        uv = bm.loops.layers.uv.new('UVMap')
        for face in bm.faces:
            axis = max(range(3), key=lambda j: abs(face.normal[j]))
            for loop in face.loops:
                a, b, c = loop.vert.co
                u, v = ((c+d, b+y), (a+x, c+d), (a+x, b+y))[axis]
                loop[uv].uv = (u/1.4, v/1.4)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = self._place(name, mesh, x, y, d)
        if bevel:
            edge = obj.modifiers.new('Machined edge', 'BEVEL')
            edge.width = bevel
            edge.segments = 2
            edge.limit_method = 'ANGLE'
            edge.angle_limit = 1.25
        return obj

    def plate(self, name, x, y, d, w, h, thickness, mat, cut=0, bevel=0, cap=None):
        perimeter = _cut(w, h, cut)
        return self.loft(name, x, y, d,
                         [(0, perimeter), (thickness, perimeter)], mat, cap, bevel)

    def button(self, name, x, y, d, levels, mat, cap=None, n=16, angle=0):
        return self.loft(name, x, y, d,
                         [(dz, _circle(n, r, angle)) for dz, r in levels], mat, cap)

    def label(self, text, x, y, d, height, mat, spacing=1.):
        data = bpy.data.curves.new(self.prefix + text, 'FONT')
        data.body = text
        data.align_x = 'CENTER'
        data.align_y = 'CENTER'
        data.size = height / .701
        data.space_character = spacing
        data.resolution_u = 5
        data.fill_mode = 'FRONT'
        data.materials.append(self.ctx.mat(mat))
        return self._place('Type ' + text, data, x, y, d)

    def trace(self, name, points, d, radius, mat, closed=False):
        data = bpy.data.curves.new(self.prefix + name, 'CURVE')
        data.dimensions = '3D'
        data.resolution_u = 1
        data.bevel_depth = radius
        data.bevel_resolution = 0
        data.use_fill_caps = True
        data.materials.append(self.ctx.mat(mat))
        line = data.splines.new('POLY')
        line.points.add(len(points)-1)
        for handle, (u, v) in zip(line.points, points):
            handle.co = (u, v, 0., 1.)
        line.use_cyclic_u = closed
        return self._place(name, data, 0, 0, d)

    def mark(self, name, x, y, d, points, mat, angle=0):
        # A stamped graphic is raised 2 mm from its backplate.
        ring = [(u*cos(angle)-v*sin(angle), u*sin(angle)+v*cos(angle))
                for u, v in points]
        return self.loft(name, x, y, d, [(0, ring), (.002, ring)], mat)

    def complete(self):
        self.chassis()
        self.legend()
        self.schematic()
        self.index(1, 'HABITAT', '03', 'warm', 1 if self.east else -1)
        self.index(-1, 'OVERLOOK', '07', 'ice', -1)

    def chassis(self):
        # Service cover, floating optics tray, pressure gasket and cast frame.
        self.plate('Rear gasket', 0, 0, -.166, 4.51, .82, .048, 'seal', .047)
        self.plate('Housing', 0, 0, -.132, 4.81, .98, .109, 'steel', .092, .015)
        self.plate('Porcelain rim', 0, 0, -.047, 4.878, 1.029, .063, 'hull', .098, .012)
        self.plate('Elastomer lip', 0, 0, .015, 4.64, .899, .022, 'seal', .059)
        self.plate('Instrument tray', 0, 0, .034, 4.557, .846, .014, 'carbon', .044)
        for side in (-1, 1):
            suffix = 'L' if side < 0 else 'R'
            x = side*2.377
            self.plate('Rub strip '+suffix, x, 0, .015, .056, .435, .021, 'steel', .009)
            for j in range(5):
                self.plate('Flute '+suffix+str(j), x, (j-2)*.072, .035, .034, .036, .005, 'seal')
            for j, y in enumerate((-.338, .338)):
                tag = suffix+str(j+1)
                self.button('Washer '+tag, x, y, .014, [(0, .034), (.013, .031)], 'grey', n=10)
                self.button('Fastener '+tag, x, y, .025, [(0, .0245), (.016, .023), (.021, .019)],
                            'nickel', n=6, angle=pi/6)
                self.button('Socket '+tag, x, y, .046, [(0, .009), (.002, .009)], 'ink', n=6)
            for j in range(2):
                tx = side*(1.208+j*.661)
                self.plate('Latch '+suffix+str(j), tx, -.479, .009, .194, .043, .028, 'steel', .009)
                self.plate('Tongue '+suffix+str(j), tx, -.481, .036, .112, .013, .007, 'ink')
        self.plate('Header seal', 0, .478, .015, 1.23, .036, .009, 'teal', .013)
        self.plate('Header guide', 0, .478, .024, .91, .011, .004, 'aqua')
        for side in (-1, 1):
            self.plate('Upper clamp '+str(side), side*1.671, .472, .013,
                       .713, .055, .025, 'grey', .019, .005)
            self.plate('Upper grip '+str(side), side*1.671, .471, .038,
                       .539, .022, .007, 'seal', .008)
            for j in (-1, 1):
                self.button('Cam '+str(side)+' '+str(j), side*1.671+j*.314, .474, .036,
                            [(0, .016), (.008, .016), (.013, .012)], 'nickel', n=8)

    def legend(self):
        x = -1.947
        self.plate('Wing surround', x, 0, .045, .597, .781, .021, 'grey', .027, .006)
        self.plate('Wing enamel', x, 0, .065, .551, .736, .009, 'teal', .018)
        self.plate('Wing inlay', x, -.277, .073, .538, .143, .012, 'ochre', .011)
        self.label('GALLERY', x, .274, .077, .060, 'lamp', 1.12)
        initial = self.label(self.serial, x, .01, .077, .317, 'warm')
        if not self.east:
            initial.scale.x = .778
        self.label('EAST' if self.east else 'WEST', x, -.274, .086, .074, 'ink', 1.18)
        for side in (-1, 1):
            self.plate('Wing rule '+str(side), x+.219*side, .016, .075,
                       .008, .322, .007, 'aqua')

    def schematic(self):
        # South is up and east is left for an observer facing this wall.
        self.plate('Diagram lens', -.438, 0, .047, 2.325, .776, .015, 'ink', .028)
        self.plate('Diagram margin', -.438, .001, .062, 2.281, .737, .006, 'carbon', .023)
        self.trace('EVA loop', [(-1.298, -.272), (-1.298, .129), (-1.247, .18),
                                (.371, .18), (.406, .215), (.406, .298)],
                   .074, .012, 'ice')
        self.trace('Outer spur', [(-1.298, -.107), (-.884, -.107)], .074, .012, 'ice')
        self.trace('Gallery', [(-.884, -.107), (.141, -.107)], .074, .014, 'warm')
        self.trace('Pressure tube', [(-.389, -.107), (-.389, .18)], .074, .014, 'warm')
        # Contact nodes are different sizes for entrances and through stations.
        for i, (x, y) in enumerate(((-1.298, -.272), (-1.298, -.107), (-.884, -.107),
                                     (-.389, -.107), (-.389, .033), (-.389, .18),
                                     (.406, .298))):
            self.button('Stop '+str(i), x, y, .071, [(0, .048), (.019, .044)],
                        'steel', 'frost', n=12)
            self.button('Node '+str(i), x, y, .09, [(0, .027), (.007, .026)],
                        'seal', 'teal' if i not in (3, 4) else 'ochre', n=12)
        # Keep the callout below the line and exactly under the wing you are in.
        x0 = -.651 if self.east else -.128
        self.button('Location surround', x0, -.107, .075, [(0, .092), (.02, .09)], 'ink', n=4)
        self.button('Location diamond', x0, -.107, .092, [(0, .077), (.012, .072)],
                    'orange', 'amber', n=4)
        self.button('Location centre', x0, -.107, .104, [(0, .032), (.007, .032)], 'ink', n=4)
        self.plate('Flag stem', x0, -.196, .067, .013, .061, .012, 'ochre')
        self.plate('Location flag', x0, -.265, .068, .319, .107, .009, 'ochre', .014)
        self.label('HERE', x0, -.264, .079, .064, 'ink', 1.12)
        self.label('07', -1.449, -.268, .072, .079, 'ice')
        self.label('EVA 02', -1.088, -.018, .072, .061, 'ice')
        self.label('HAB 03', -.145, .037, .072, .071, 'warm')
        self.label('EVA DECK', -.758, .273, .072, .078, 'ice')
        self.label('CRATER', .132, .292, .072, .067, 'ice')
        self.label('N', .534, -.022, .073, .071, 'frost')
        self.mark('Compass', .534, -.197, .072,
                  [(-.064, .088), (0, -.094), (.064, .088), (0, .036)], 'frost')

    def index(self, row, destination, code, color, facing):
        y = .202*row
        self.plate('Recess '+code, 1.494, y, .046, 1.465, .378, .018, 'steel', .023)
        self.plate('Nameplate '+code, 1.497, y, .062, 1.417, .343, .014, 'ink', .014)
        self.plate('Route inlay '+code, .916, y, .075, .198, .265, .014, 'teal', .018)
        self.plate('Route light '+code, .916, y-.099, .089, .114, .013, .004, color)
        self.label(code, .916, y+.015, .091, .087, color)
        self.label(destination, 1.441, y+.004, .08, .096, 'lamp')
        # Rubber bellows, stainless collar and separate recessed arrow cap.
        self.button('Key ring '+code, 2.031, y, .073,
                    [(0, .159), (.019, .16), (.032, .148)], 'nickel', 'seal', 20)
        self.button('Key lip '+code, 2.031, y, .102,
                    [(0, .13), (.024, .123), (.032, .117)], 'grey', color, 20)
        self.button('Key cap '+code, 2.031, y, .131,
                    [(0, .105), (.013, .1)], 'steel', 'teal', 20)
        for j in range(8):
            azimuth = (j+.5)*pi/4
            self.mark('Detent '+code+' '+str(j), 2.031+.141*cos(azimuth),
                      y+.141*sin(azimuth), .105, _cut(.012, .009, 0), 'nickel', azimuth)
        self.mark('Direction '+code, 2.031, y, .145,
                  [(-.074, -.019), (.007, -.019), (-.019, -.049), (.011, -.067),
                   (.081, 0), (.011, .067), (-.019, .049), (.007, .019), (-.074, .019)],
                  color, 0 if facing == 1 else pi)


def model(ctx):
    """Create editable west and east instruments under the supplied root."""
    for east in (False, True):
        _Directory(ctx, east).complete()
