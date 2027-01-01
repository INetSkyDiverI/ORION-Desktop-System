# Icone 3D del desktop NetSkyDiver (Blender 5).
# Uso: blender -b --factory-startup -P scripts/icone-3d.py -- CARTELLA_USCITA [nomi...]
# Poi: python3 scripts/icone-3d-foglio.py CARTELLA_USCITA assets/icons/desktop docs/screenshots/icone.jpg
import bpy, bmesh, math, os, sys
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
OUT, ONLY = args[0], args[1:]


def lin(c):
    return tuple(((v / 255) / 12.92 if v / 255 <= .04045 else (((v / 255) + .055) / 1.055) ** 2.4) for v in c) + (1,)


SKY = (52, 150, 255); AQUA = (30, 215, 245); AMB = (255, 170, 30); GRN = (35, 205, 110); RED = (235, 45, 65)
ORA = (255, 115, 20); VIO = (140, 90, 255); PINK = (255, 70, 160); WHITE = (238, 242, 246); DARK = (16, 22, 34)
STEEL = (190, 200, 212); GOLD = (255, 190, 70); TAN = (175, 115, 60); TEAL = (20, 175, 160); ICE = (170, 205, 235)

_mats = {}


def mat(color, kind='gloss'):
    key = (color, kind)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(f'{kind}{color}')
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = lin(color)
    b.inputs['Base Color'].default_value = c
    if kind == 'gloss':          # smalto lucido
        b.inputs['Roughness'].default_value = .22
        b.inputs['Coat Weight'].default_value = .6
        b.inputs['Coat Roughness'].default_value = .05
    elif kind == 'metal':
        b.inputs['Metallic'].default_value = 1
        b.inputs['Roughness'].default_value = .24
    elif kind == 'glass':
        b.inputs['Roughness'].default_value = .06
        b.inputs['Transmission Weight'].default_value = .82
        b.inputs['IOR'].default_value = 1.2
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = .12
    elif kind == 'glow':
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = 1.35
        b.inputs['Roughness'].default_value = .3
    elif kind == 'matte':
        b.inputs['Roughness'].default_value = .55
    _mats[key] = m
    return m


def link(o, m, bevel=0.0, seg=4):
    bpy.context.collection.objects.link(o)
    if m:
        o.data.materials.append(m)
    if hasattr(o.data, 'polygons'):
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(38))
    if bevel:
        md = o.modifiers.new('b', 'BEVEL')
        md.width = bevel
        md.segments = seg
        md.limit_method = 'ANGLE'
        md.harden_normals = True
    return o


def P(x, y, d=0.0):
    """coordinate 0..100 sul piano frontale; d>0 viene verso chi guarda"""
    return Vector(((x - 50) / 50, -d, (50 - y) / 50))


def slab(pts, m, d0=-.15, d1=.15, bevel=.05):
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new(P(x, y, d0)) for x, y in pts])
    r = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]:
        v.co.y = -d1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('s')
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new('s', me), m, bevel)


def rrect(x0, y0, x1, y1, r):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(9):
            a = math.radians(a0 + i * 11.25)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def box(x0, y0, x1, y1, m, d0=-.15, d1=.15, r=5, bevel=.04):
    return slab(rrect(x0, y0, x1, y1, r), m, d0, d1, bevel)


def circ(x, y, r, n=96):
    return [(x + r * math.cos(i * 2 * math.pi / n), y + r * math.sin(i * 2 * math.pi / n)) for i in range(n)]


def disc(x, y, r, m, d0=-.15, d1=.15, bevel=.04):
    return slab(circ(x, y, r), m, d0, d1, bevel)


def ball(x, y, r, m, d=0.0, squash=1.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=r / 50)
    me = bpy.data.meshes.new('o')
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new('o', me), m)
    o.location = P(x, y, d)
    o.scale.y = squash
    return o


def tube(pts, w, m, d=0.0, closed=False):
    """cordone tondo lungo una linea; pts = (x,y) o (x,y,d)"""
    cu = bpy.data.curves.new('t', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = w / 100
    cu.bevel_resolution = 6
    cu.use_fill_caps = True
    s = cu.splines.new('POLY')
    s.points.add(len(pts) - 1)
    co = [P(p[0], p[1], p[2] if len(p) > 2 else d) for p in pts]
    for i, c in enumerate(co):
        s.points[i].co = (*c, 1)
    s.use_cyclic_u = closed
    o = link(bpy.data.objects.new('t', cu), m)
    if not closed:
        for p in (pts[0], pts[-1]):
            ball(p[0], p[1], w / 2, m, p[2] if len(p) > 2 else d)
    return o


def ring(x, y, r, w, m, d=0.0, a0=0, a1=360):
    closed = a1 - a0 >= 360
    n = 120 if closed else max(8, int((a1 - a0) / 3))
    pts = [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
           for i in range(n if closed else n + 1)]
    return tube(pts, w, m, d, closed)


def star(n, cx, cy, R, r, rot=-90):
    return [(cx + (R if i % 2 == 0 else r) * math.cos(math.radians(rot + i * 180 / n)),
             cy + (R if i % 2 == 0 else r) * math.sin(math.radians(rot + i * 180 / n))) for i in range(2 * n)]


def text(s, x, y, size, m, d=.2):
    cu = bpy.data.curves.new('x', 'FONT')
    cu.body = s
    cu.size = size / 50
    cu.align_x = cu.align_y = 'CENTER'
    cu.extrude = .09
    cu.bevel_depth = .018
    for font in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf'):
        if os.path.exists(font):
            cu.font = bpy.data.fonts.load(font)
            break
    o = link(bpy.data.objects.new('x', cu), m)
    o.location = P(x, y, d)
    o.rotation_euler.x = math.radians(90)
    return o


# ------------------------------------------------------------------ oggetti
def can(full):
    def build():
        def lathe(profile, m, n=48, rib=0.0):
            bm = bmesh.new()
            rings = []
            for r, z in profile:
                rings.append([bm.verts.new(((r + (rib if i % 4 == 0 else 0)) * math.cos(i * 2 * math.pi / n),
                                            (r + (rib if i % 4 == 0 else 0)) * math.sin(i * 2 * math.pi / n), z)) for i in range(n)])
            for a, b in zip(rings, rings[1:]):
                for i in range(n):
                    bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
            me = bpy.data.meshes.new('l')
            bm.to_mesh(me)
            bm.free()
            return link(bpy.data.objects.new('l', me), m, .01)
        body = mat(STEEL, 'metal')
        lathe([(.01, -.95), (.48, -.95), (.52, -.88), (.68, .42), (.72, .46), (.72, .55), (.64, .55), (.6, .42)], body, rib=.025)
        if full:
            for x, y, r, c in ((36, 24, 13, WHITE), (56, 17, 15, AMB), (66, 28, 11, SKY), (46, 30, 12, GRN)):
                o = ball(x, y, r, mat(c, 'matte'))
                for v in o.data.vertices:
                    v.co *= 1 + .18 * math.sin(v.co.x * 41) * math.sin(v.co.y * 37 + v.co.z * 53)
                for p in o.data.polygons:
                    p.use_smooth = False
        else:
            lathe([(.76, .6), (.78, .66), (.6, .76), (.2, .8), (.01, .8)], body)
            tube([(40, 10), (40, 3), (60, 3), (60, 10)], 6, mat(AQUA, 'gloss'))
        lathe([(.735, .47), (.75, .5), (.735, .53)], mat(AQUA, 'glow'))
    return build


def home():
    box(20, 44, 80, 92, mat(WHITE), -.45, .45, r=2)
    slab([(20, 46), (50, 19), (80, 46)], mat(WHITE), -.45, .45, .02)
    slab([(6, 47), (50, 7), (94, 47), (88, 54), (50, 20), (12, 54)], mat(SKY), -.55, .55, .035)
    box(68, 14, 79, 34, mat(SKY), -.35, -.1, r=1.5)
    box(41, 62, 59, 92, mat(DARK), .4, .48, r=3)
    ball(55, 78, 1.8, mat(GOLD, 'metal'), .5)
    for x in (24, 63):
        box(x, 56, x + 13, 70, mat(AMB, 'glow'), .4, .47, r=1.5)
        tube([(x + 6.5, 56), (x + 6.5, 70)], 1.5, mat(WHITE), .49)
        tube([(x, 63), (x + 13, 63)], 1.5, mat(WHITE), .49)


def disk():
    box(14, 4, 86, 96, mat((70, 80, 96), 'metal'), -.22, .05, r=8)
    disc(50, 38, 31, mat(STEEL, 'metal'), .05, .11, .012)
    for r in (27, 21, 15):
        ring(50, 38, r, .5, mat((120, 135, 155), 'metal'), .112)
    disc(50, 38, 8, mat((225, 230, 236), 'metal'), .11, .2, .02)
    disc(74, 76, 8, mat(GOLD, 'metal'), .05, .24)
    slab([(70, 73), (78, 79), (49, 54), (51, 51)], mat((215, 220, 228), 'metal'), .17, .23, .012)
    box(45, 49, 53, 56, mat(DARK), .13, .22, r=1.5)
    ball(25, 85, 4, mat(GRN, 'glow'), .07)
    for i in range(6):
        box(36 + i * 4.5, 84, 38.6 + i * 4.5, 92, mat(GOLD, 'metal'), .03, .09, r=.6, bevel=.006)
    for x, y in ((19, 10), (81, 10), (19, 90), (81, 90)):
        disc(x, y, 2.6, mat(STEEL, 'metal'), .04, .1, .012)


def capodanno():
    for cx, cy, R, c in ((27, 27, 25, AMB), (74, 22, 21, PINK), (57, 45, 14, AQUA)):
        ball(cx, cy, 3.5, mat(c, 'glow'))
        for i in range(12):
            a = math.radians(i * 30)
            q = math.sin(i * 7) * .25
            tube([(cx + R * .34 * math.cos(a), cy + R * .34 * math.sin(a), 0),
                  (cx + R * .82 * math.cos(a), cy + R * .82 * math.sin(a), q)], 2.6, mat(c, 'glow'))
            ball(cx + R * 1.08 * math.cos(a), cy + R * 1.08 * math.sin(a), 2.6, mat(c, 'glow'), q)
    text('2027', 50, 79, 44, mat(GOLD, 'metal'))


def gauge():
    disc(50, 50, 48, mat(STEEL, 'metal'), -.25, .05, .07)
    ring(50, 50, 44, 7, mat((215, 222, 232), 'metal'), .08)
    disc(50, 50, 40, mat(DARK), .02, .09, .01)
    ring(50, 50, 33, 4.5, mat(AQUA, 'glow'), .11, 135, 300)
    ring(50, 50, 33, 4.5, mat(AMB, 'glow'), .11, 300, 355)
    ring(50, 50, 33, 4.5, mat(RED, 'glow'), .11, 355, 405)
    for i in range(9):
        a = math.radians(135 + i * 33.75)
        tube([(50 + 22 * math.cos(a), 50 + 22 * math.sin(a)), (50 + 27 * math.cos(a), 50 + 27 * math.sin(a))], 2, mat(WHITE), .11)
    slab([(46, 47), (72, 27), (54, 55)], mat(ORA), .14, .2, .012)
    disc(50, 51, 8, mat(STEEL, 'metal'), .09, .27, .04)
    text('HUD', 50, 74, 15, mat(WHITE), .12)


def orion():
    o = ball(50, 50, 31, mat(SKY))
    m = o.data.materials[0].copy()
    o.data.materials[0] = m
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (.6, .6, 4.5)
    no = nt.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = 1.6
    no.inputs['Detail'].default_value = 5
    cr = nt.nodes.new('ShaderNodeValToRGB').color_ramp
    cr.elements[0].position, cr.elements[0].color = .38, lin((30, 70, 190))
    cr.elements[1].position, cr.elements[1].color = .68, lin((150, 225, 255))
    e = cr.elements.new(.52)
    e.color = lin((45, 150, 240))
    ramp = next(n for n in nt.nodes if n.type == 'VALTORGB')
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], no.inputs['Vector'])
    nt.links.new(no.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    for R, w, c, k in ((47, 5, GOLD, 'metal'), (41, 2, WHITE, 'metal'), (36.5, 1.2, AQUA, 'glow')):
        pts = []
        for i in range(160):
            t = i * 2 * math.pi / 160
            x, z, y = R * math.cos(t), R * math.sin(t) * .34, R * math.sin(t) * .94
            a = math.radians(-22)
            pts.append((50 + x * math.cos(a) - z * math.sin(a), 50 + x * math.sin(a) + z * math.cos(a), y / 50))
        tube(pts, w, mat(c, k), closed=True)
    slab(star(4, 86, 12, 13, 3), mat(AMB, 'glow'), -.03, .03, .008)
    slab(star(4, 12, 84, 9, 2), mat(WHITE, 'glow'), -.03, .03, .006)


def globe():
    ball(47, 55, 37, mat((40, 140, 245), 'gloss'))
    for s in (1, .62, .2):
        tube([(47 + 38 * s * math.cos(t), 55 + 38 * math.sin(t), 38 * math.sqrt(1 - s * s) * math.cos(t) / 50)
              for t in [i * 2 * math.pi / 100 for i in range(100)]], 1.5, mat(ICE, 'metal'), closed=True)
    for dy in (-21, 0, 21):
        r = math.sqrt(38 ** 2 - dy ** 2)
        tube([(47 + r * math.cos(t), 55 + dy, r * math.sin(t) / 50) for t in [i * 2 * math.pi / 100 for i in range(100)]],
             1.5, mat(ICE, 'metal'), closed=True)
    tube([(28, 40, .64), (40, 12, .9), (66, 4, .7), (86, 14, .35)], 3, mat(AMB, 'glow'))
    ball(28, 40, 6.5, mat(GRN, 'glow'), .66)
    ball(86, 14, 8.5, mat(RED, 'glow'), .35)


def shield():
    s = [(50, 3), (70, 12), (91, 16), (89, 48), (80, 72), (50, 97), (20, 72), (11, 48), (9, 16), (30, 12)]
    slab(s, mat(STEEL, 'metal'), -.2, .08, .06)
    slab([(50 + (x - 50) * .83, 49 + (y - 49) * .83) for x, y in s], mat((14, 120, 72)), .05, .16, .04)
    disc(50, 45, 27, mat((6, 30, 24)), .14, .19, .008)
    for r in (27, 18, 9):
        ring(50, 45, r, 1.6, mat(GRN, 'glow'), .2)
    slab([(50, 45)] + [(50 + 26 * math.cos(math.radians(a)), 45 + 26 * math.sin(math.radians(a))) for a in range(-75, -15, 6)],
         mat((90, 255, 160), 'glow'), .185, .2, 0)
    tube([(50, 45), (50 + 26 * math.cos(math.radians(-16)), 45 + 26 * math.sin(math.radians(-16)))], 2.4, mat(WHITE, 'glow'), .22)
    ball(38, 55, 4.5, mat(RED, 'glow'), .22)


def neve():
    for x, y, r in ((30, 36, 20), (53, 24, 27), (76, 38, 19), (50, 40, 22), (17, 43, 12), (87, 45, 11)):
        ball(x, y, r, mat((215, 232, 250), 'matte'), squash=.7)
    for x, y, r, d in ((24, 77, 14, .1), (53, 85, 15, .35), (80, 73, 13, 0)):
        for i in range(6):
            a = math.radians(i * 60 + 30)
            ex, ey = x + r * math.cos(a), y + r * math.sin(a)
            tube([(x, y), (ex, ey)], 2.8, mat((90, 200, 255)), d)
            for side in (-1, 1):
                bx, by = x + r * .58 * math.cos(a), y + r * .58 * math.sin(a)
                tube([(bx, by), (bx + r * .36 * math.cos(a + side * .8), by + r * .36 * math.sin(a + side * .8))], 2, mat((90, 200, 255)), d)
        ball(x, y, 3.4, mat(WHITE), d)


def playlist():
    box(3, 16, 97, 84, mat(RED), -.22, .18, r=20, bevel=.09)
    slab([(37, 31), (72, 50), (37, 69)], mat(WHITE), .16, .36, .045)
    tube([(14, 95), (88, 95)], 4, mat(STEEL, 'metal'))
    tube([(14, 95), (56, 95)], 4.6, mat(RED, 'glow'), .01)
    ball(58, 95, 5.5, mat(WHITE), .03)


def skull():
    bone = mat((228, 222, 205), 'gloss')
    for a, b in (((12, 60), (88, 92)), ((88, 60), (12, 92))):
        tube([a, b], 9, bone, -.25)
        for (x, y), (ox, oy) in ((a, b), (b, a)):
            ang = math.atan2(y - oy, x - ox)
            for s in (-1, 1):
                ball(x + 4.4 * math.cos(ang + s * 1.5), y + 4.4 * math.sin(ang + s * 1.5), 6, bone, -.25)
    ball(50, 35, 33, bone, squash=.85)
    box(31, 45, 69, 73, bone, -.22, .38, r=11, bevel=.08)
    dark = mat((6, 8, 12), 'matte')
    for x in (37, 63):
        ball(x, 42, 11, dark, .42, .55)
        ball(x, 42, 3.8, mat(GRN, 'glow'), .6)
    slab([(50, 50), (44, 62), (56, 62)], dark, .3, .585, .015)
    for x in (41, 47, 53, 59):
        tube([(x, 64), (x, 72)], 1.6, dark, .39)


def terminali():
    box(4, 10, 96, 78, mat(STEEL, 'metal'), -.2, .08, r=7, bevel=.05)
    box(9, 15, 91, 73, mat((8, 14, 22)), .06, .1, r=3, bevel=.008)
    for x, c in ((16, RED), (25, AMB), (34, GRN)):
        ball(x, 22, 3.2, mat(c, 'glow'), .11)
    tube([(18, 35), (33, 46), (18, 57)], 5.5, mat(GRN, 'glow'), .15)
    tube([(41, 60), (62, 60)], 5.5, mat(WHITE, 'glow'), .15)
    slab([(42, 77), (58, 77), (63, 90), (37, 90)], mat((120, 132, 150), 'metal'), -.2, 0, .02)
    box(25, 88, 75, 95, mat(STEEL, 'metal'), -.4, .3, r=3)


def winamp():
    slab([(60, 2), (17, 57), (43, 57), (30, 98), (84, 38), (57, 38), (77, 2)], mat(ORA, 'metal'), -.18, .2, .07)
    tube([(60, 2), (17, 57), (43, 57), (30, 98), (84, 38), (57, 38), (77, 2)], 2.2, mat((255, 225, 150), 'glow'), .21, True)


def suno():
    for i, h in enumerate((24, 46, 70, 94, 58, 80, 42, 20)):
        t = i / 7
        c = tuple(int(a + (b - a) * t) for a, b in zip((255, 40, 150), (255, 175, 30)))
        x = 6 + i * 12.6
        box(x - 5, 50 - h / 2, x + 5, 50 + h / 2, mat(c), -.12, .12, r=4.9, bevel=.07)


def gamepad():
    body = [(22, 24), (36, 22), (42, 29), (58, 29), (64, 22), (78, 24), (90, 34), (96, 54), (99, 74), (93, 85), (83, 84),
            (68, 66), (32, 66), (17, 84), (7, 85), (1, 74), (4, 54), (10, 34)]
    slab(body, mat(VIO), -.2, .16, .13)
    dark = mat(DARK)
    box(18, 40, 40, 48, dark, .14, .26, r=2)
    box(25, 33, 33, 55, dark, .14, .26, r=2)
    for x, y, c in ((73, 34, AMB), (64, 43, SKY), (82, 43, RED), (73, 52, GRN)):
        disc(x, y, 5.3, mat(c), .14, .27, .035)
    for x in (43, 57):
        disc(x, 55, 7.5, dark, .14, .2, .02)
        ball(x, 55, 5.5, mat((60, 70, 95), 'matte'), .22, .7)
    box(46, 36, 54, 40, mat(AQUA, 'glow'), .14, .19, r=1.8)


# ---------------------------------------------------------------- cartelle
def folder(color, emblem=None):
    def build():
        back = tuple(int(v * .62) for v in color)
        slab([(3, 18), (7, 12), (36, 12), (45, 22), (94, 22), (97, 26), (97, 88), (3, 88)], mat(back), -.22, -.06, .035)
        box(9, 27, 91, 80, mat(WHITE, 'matte'), -.06, -.02, r=2, bevel=.008)
        box(2, 33, 98, 92, mat(color), 0, .16, r=6, bevel=.05)
        tube([(8, 38), (92, 38)], 1.2, mat(tuple(min(255, int(v * .5 + 140)) for v in color)), .17)
        if emblem:
            emblem()
    return build


W = WHITE
F, B_ = .15, .27   # fondo e fronte degli stemmi


def e_lock():
    ring(50, 55, 11, 5.5, mat(STEEL, 'metal'), .22, 180, 360)
    for x in (39, 61):
        tube([(x, 55), (x, 63)], 5.5, mat(STEEL, 'metal'), .22)
    box(32, 60, 68, 85, mat(GOLD, 'metal'), F, B_, r=5)
    disc(50, 70, 4.5, mat(DARK), B_ - .02, B_ + .012, .004)
    box(48, 71, 52, 80, mat(DARK), B_ - .02, B_ + .012, r=1, bevel=.004)


def e_code():
    for pts in ([(33, 49), (17, 64), (33, 79)], [(67, 49), (83, 64), (67, 79)], [(57, 46), (43, 82)]):
        tube(pts, 7, mat(W), .23)


def e_doc():
    slab([(32, 43), (58, 43), (70, 55), (70, 86), (32, 86)], mat(W), F, .23, .018)
    slab([(58, 43), (70, 55), (58, 55)], mat(ICE), .2, .26, .006)
    for y in (63, 71, 79):
        tube([(39, y), (63, y)], 3.2, mat((40, 90, 170)), .245)


def e_pad():
    box(22, 50, 78, 80, mat(W), F, .26, r=14)
    d = mat(DARK)
    tube([(31, 65), (43, 65)], 5, d, .27)
    tube([(37, 59), (37, 71)], 5, d, .27)
    for x, y, c in ((62, 69, RED), (70, 60, GRN)):
        ball(x, y, 4.3, mat(c), .27)


def e_image():
    box(23, 44, 77, 86, mat(W), F, .23, r=4)
    box(27, 48, 73, 82, mat((60, 160, 235)), .2, .25, r=2, bevel=.006)
    disc(62, 57, 5.5, mat(AMB, 'glow'), .22, .27, .008)
    slab([(29, 81), (44, 60), (55, 74), (62, 67), (71, 81)], mat((30, 150, 90)), .22, .28, .012)


def e_note():
    m = mat(W)
    for x, y in ((35, 79), (65, 73)):
        disc(x, y, 9, m, F, .27, .05)
    tube([(42, 78), (42, 49), (72, 43), (72, 72)], 5.5, m, .22)
    tube([(42, 57), (72, 51)], 5.5, m, .22)


def e_gear():
    pts = []
    for i in range(48):
        r = 25 if i % 6 in (1, 2, 3) else 18
        a = math.radians(i * 7.5)
        pts.append((50 + r * math.cos(a), 64 + r * math.sin(a)))
    slab(pts, mat(W, 'metal'), F, .27, .025)
    disc(50, 64, 8, mat(DARK), .24, .285, .01)


def e_delta():
    slab([(50, 41), (70, 85), (50, 72), (30, 85)], mat(W, 'metal'), F, .29, .04)
    for x, y, r in ((24, 52, 7), (79, 62, 8), (74, 45, 5)):
        slab(star(4, x, y, r, 2), mat(W, 'glow'), .17, .22, .004)


def e_play():
    disc(50, 64, 23, mat(W), F, .23, .03)
    slab([(43, 52), (65, 64), (43, 76)], mat((215, 70, 10)), .2, .3, .025)


def e_brief():
    tube([(40, 55), (40, 46), (60, 46), (60, 55)], 5.5, mat((70, 45, 25)), .21)
    box(24, 53, 76, 85, mat((110, 68, 35)), F, .27, r=6)
    tube([(26, 66), (74, 66)], 2.4, mat((60, 38, 20)), .275)
    box(44, 61, 56, 72, mat(GOLD, 'metal'), .26, .31, r=2, bevel=.012)


def e_net():
    for x, y in ((25, 51), (76, 48), (31, 82), (73, 81)):
        tube([(50, 65), (x, y)], 3.4, mat(W), .21)
        ball(x, y, 7.5, mat(W), .23)
    ball(50, 65, 11, mat(AMB, 'glow'), .23)


ICONS = {
    'cestino': can(False), 'cestino-pieno': can(True), 'home': home, 'disco': disk, 'capodanno': capodanno, 'hud': gauge,
    'orion': orion, 'netskymonitor': globe, 'netradar': shield, 'neve': neve, 'playlist': playlist, 'terminale-led': skull,
    'terminali': terminali, 'winamp': winamp, 'suno': suno, 'vendetta': gamepad, 'cartella': folder(SKY), 'cartella-cybersecurity': folder(RED, e_lock), 'cartella-dev': folder((25, 165, 95), e_code),
    'cartella-documenti': folder(SKY, e_doc), 'cartella-giochi': folder(VIO, e_pad), 'cartella-grafica': folder(PINK, e_image),
    'cartella-musica': folder((10, 170, 210), e_note), 'cartella-sistema': folder((105, 130, 165), e_gear),
    'cartella-spazio': folder((235, 150, 15), e_delta), 'cartella-video': folder(ORA, e_play),
    'cartella-lavoro': folder(TAN, e_brief), 'cartella-nmap': folder(TEAL, e_net),
}

# ---------------------------------------------------------------- menu e dock
def m_mail():
    box(6, 22, 94, 80, mat(WHITE), -.12, .12, r=7, bevel=.06)
    tube([(11, 28), (50, 56), (89, 28)], 5, mat(SKY), .15)
    for a, b in (((11, 74), (38, 49)), ((89, 74), (62, 49))):
        tube([a, b], 2.5, mat(ICE), .14)
    ball(86, 24, 11, mat(RED), .2)


def m_search():
    tube([(60, 60), (88, 88)], 13, mat(ORA), 0)
    ring(42, 42, 29, 10, mat(STEEL, 'metal'), .04)
    disc(42, 42, 27, mat((60, 180, 255), 'gloss'), -.06, .04, .02)
    tube([(28, 36), (34, 28), (44, 25)], 4, mat(WHITE, 'glow'), .1)


def m_desktop():
    box(4, 10, 96, 76, mat(STEEL, 'metal'), -.2, .08, r=8, bevel=.05)
    box(10, 16, 90, 70, mat((30, 120, 235)), .06, .1, r=3, bevel=.008)
    for x, y, c in ((22, 28, AMB), (22, 44, GRN), (22, 60, RED)):
        box(x - 5, y - 5, x + 5, y + 5, mat(c), .1, .17, r=2, bevel=.015)
    tube([(50, 78), (50, 90)], 9, mat(STEEL, 'metal'), -.08)
    box(27, 88, 73, 95, mat(STEEL, 'metal'), -.4, .3, r=3)


def m_info():
    disc(50, 50, 46, mat(SKY), -.15, .15, .09)
    ball(50, 27, 8, mat(WHITE), .22)
    box(43, 41, 57, 78, mat(WHITE), .14, .28, r=6, bevel=.05)


def m_tools():
    tube([(24, 82), (62, 44)], 13, mat(STEEL, 'metal'), 0)
    ring(70, 34, 18, 11, mat(STEEL, 'metal'), 0, -5, 275)
    tube([(20, 20), (50, 50)], 5, mat((220, 225, 232), 'metal'), .2)
    tube([(54, 54), (82, 82)], 14, mat(RED), .2)


def m_chip():
    for i in range(5):
        p = 26 + i * 12
        for a, b in (((p, 8), (p, 24)), ((p, 76), (p, 92)), ((8, p), (24, p)), ((76, p), (92, p))):
            tube([a, b], 4.5, mat(GOLD, 'metal'), 0)
    box(20, 20, 80, 80, mat((30, 38, 52)), -.14, .14, r=5)
    box(33, 33, 67, 67, mat(AQUA, 'glow'), .12, .17, r=3)
    disc(28, 28, 3, mat(WHITE), .12, .18, .01)


def m_science():
    slab([(38, 12), (62, 12), (60, 38), (88, 84), (82, 93), (18, 93), (12, 84), (40, 38)], mat((200, 225, 245), 'glass'), -.14, .14, .06)
    slab([(29, 60), (71, 60), (85, 83), (80, 89), (20, 89), (15, 83)], mat(GRN, 'glow'), .14, .17, .01)
    tube([(34, 11), (66, 11)], 7, mat(STEEL, 'metal'), 0)
    for x, y, r in ((44, 49, 4), (55, 37, 3), (50, 27, 2.5)):
        ball(x, y, r, mat(GRN, 'glow'), .22)


def m_other():
    for x, c in ((17, SKY), (50, VIO), (83, PINK)):
        ball(x, 50, 14, mat(c))


def m_logout():
    box(12, 6, 62, 94, mat(TAN), -.18, .06, r=4)
    ball(50, 52, 4.5, mat(GOLD, 'metal'), .14)
    tube([(44, 50), (86, 50)], 12, mat(RED), .25)
    slab([(76, 31), (97, 50), (76, 69)], mat(RED), .16, .34, .035)


MENU = {'m-mail': m_mail, 'm-cerca': m_search, 'm-scrivania': m_desktop, 'm-info': m_info, 'm-accessori': m_tools,
        'm-chip': m_chip, 'm-scienza': m_science, 'm-altro': m_other, 'm-esci': m_logout, 'm-sviluppo': e_code,
        'm-grafica': e_image, 'm-musica': e_note, 'm-sistema': e_gear, 'm-ufficio': e_brief}
ICONS.update(MENU)


FRONTALI = {'capodanno', 'suno', 'neve'}


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 96
    sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'OPTIX'
        pr.get_devices()
        for dev in pr.devices:
            dev.use = True
        sc.cycles.device = 'GPU'
    except Exception as exc:
        print('uso la CPU', exc)
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (.22, .27, .36, 1)
    bg.inputs['Strength'].default_value = .9
    for loc, e, size, col in (((-2.6, -3, 2.8), 130, 1.6, (1, .97, .93)), ((3.2, -2, .4), 45, 2.5, (.75, .86, 1)),
                              ((1.4, 1.6, 2.2), 140, 1.0, (.55, .8, 1)), ((0, -3.5, .2), 18, 4, (1, 1, 1))):
        li = bpy.data.lights.new('l', 'AREA')
        li.energy, li.size, li.color = e, size, col
        o = bpy.data.objects.new('l', li)
        o.location = loc
        o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)
    return sc


def frame(sc, az, el):
    cam = bpy.data.cameras.new('c')
    cam.type = 'ORTHO'
    o = bpy.data.objects.new('c', cam)
    sc.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el)
    direction = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    o.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    o.location = direction * 8
    sc.camera = o
    bpy.context.view_layer.update()
    rot = o.rotation_euler.to_matrix().inverted()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in sc.collection.all_objects:
        if ob.type in {'MESH', 'CURVE', 'FONT'}:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            pts += [rot @ (ev.matrix_world @ v.co) for v in me.vertices]
            ev.to_mesh_clear()
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    cam.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.07
    o.location += o.rotation_euler.to_matrix() @ Vector(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0))


for name, build in ICONS.items():
    if ONLY and name not in ONLY:
        continue
    sc = scene()
    build()
    az, el = (-8, 10) if name in FRONTALI else (-22, 17)
    frame(sc, az, el)
    sc.render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True)
    print('FATTO', name, flush=True)
