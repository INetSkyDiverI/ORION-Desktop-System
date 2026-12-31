"""Rende i fotogrammi di CPU, RAM e hard disk per l'HUD (Blender 4.2 o successivo, senza finestra).

blender -b --factory-startup -P modelli.py -- <cartella> [prova]
SOLO=nome sceglie i modelli; per la Terra MAPPE=<cartella con terra.jpg, mappa equirettangolare>
(https://visibleearth.nasa.gov, "Blue Marble").
"""
import bpy,bmesh,math,sys,os,random
from mathutils import Vector
OUT=sys.argv[sys.argv.index('--')+1];TEST='prova' in sys.argv
FRAMES=48

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=True
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX','CUDA','HIP','ONEAPI'):
        try:
            prefs.compute_device_type=kind;prefs.get_devices()
            if any(d.type==kind for d in prefs.devices):
                for d in prefs.devices:d.use=True
                s.cycles.device='GPU';break
        except TypeError:pass
    s.render.film_transparent=True
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True
    bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.10,.16,.26,1);bg.inputs['Strength'].default_value=1.0
    return s

def mat(name,color,metal=0,rough=.4,emit=None,power=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if emit:p.inputs['Emission Color'].default_value=(*emit,1);p.inputs['Emission Strength'].default_value=power
    return m

def link(o,parent=None):
    bpy.context.collection.objects.link(o)
    if parent:o.parent=parent
    return o

def poly(name,points,z,h,material,parent=None,bevel=.012,at=(0,0,0)):
    """Prisma: contorno sul piano XY, da z a z+h, con gli spigoli smussati."""
    bm=bmesh.new()
    vs=[bm.verts.new((x,y,z)) for x,y in points]
    f=bm.faces.new(vs)
    r=bmesh.ops.extrude_face_region(bm,geom=[f])
    bmesh.ops.translate(bm,vec=(0,0,h),verts=[v for v in r['geom'] if isinstance(v,bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(material)
    o=link(bpy.data.objects.new(name,me),parent);o.location=at
    if bevel:
        mod=o.modifiers.new('b','BEVEL');mod.width=bevel;mod.segments=2;mod.limit_method='ANGLE'
    return o

def rect(w,h,cx=0,cy=0,cut=0):
    a,b=w/2,h/2
    if not cut:return [(cx-a,cy-b),(cx+a,cy-b),(cx+a,cy+b),(cx-a,cy+b)]
    return [(cx-a+cut,cy-b),(cx+a-cut,cy-b),(cx+a,cy-b+cut),(cx+a,cy+b-cut),(cx+a-cut,cy+b),(cx-a+cut,cy+b),(cx-a,cy+b-cut),(cx-a,cy-b+cut)]

def circle(r,cx=0,cy=0,n=96):
    return [(cx+r*math.cos(i*math.tau/n),cy+r*math.sin(i*math.tau/n)) for i in range(n)]

def box(w,d,h,x,y,z,material,parent=None,bevel=.008,cut=0):
    return poly('b',rect(w,d,x,y,cut),z,h,material,parent,bevel)

def cyl(r,h,x,y,z,material,parent=None,bevel=.006,n=64):
    return poly('c',circle(r,x,y,n),z,h,material,parent,bevel)

def text(value,size,loc,material,parent,rot=(0,0,0)):
    c=bpy.data.curves.new('t','FONT');c.body=value;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.002
    c.materials.append(material)
    o=link(bpy.data.objects.new('t',c),parent);o.location=loc;o.rotation_euler=rot
    return o

def lights(accent):
    for loc,color,power,size in (((-2.6,-2.2,3.4),(1,.96,.92),150,2.0),((3.0,-.6,1.8),accent,120,1.6),
                                 ((.4,3.0,2.2),(.45,.65,1),140,2.4),((0,-.5,4.0),(1,1,1),45,3.5)):
        l=bpy.data.lights.new('a','AREA');l.energy=power;l.color=color;l.size=size
        o=link(bpy.data.objects.new('a',l));o.location=loc
        o.rotation_euler=Vector(loc).to_track_quat('Z','Y').to_euler()

def camera(elevation,width,target=(0,0,0)):
    c=bpy.data.cameras.new('c');c.lens=85
    o=link(bpy.data.objects.new('c',c));bpy.context.scene.camera=o
    dist=width*85/36
    e=math.radians(elevation)
    o.location=Vector(target)+Vector((0,-math.cos(e),math.sin(e)))*dist
    o.rotation_euler=(Vector(o.location)-Vector(target)).to_track_quat('Z','Y').to_euler()

def pivot():
    return link(bpy.data.objects.new('p',None))

# ------------------------------------------------------------------ processore
def cpu():
    p=pivot();rnd=random.Random(7)
    board=mat('pcb',(.012,.13,.075),.15,.34);gold=mat('gold',(1.0,.66,.22),1,.24)
    steel=mat('ihs',(.62,.64,.68),1,.30);dark=mat('dark',(.015,.016,.02),.3,.45)
    cap=mat('cap',(.36,.23,.11),.2,.38);ink=mat('ink',(.035,.04,.05),.6,.5)
    box(2.0,2.0,.11,0,0,-.11,board,p,.015,cut=.07)
    for i in range(22):                                    # contatti dorati lungo il bordo e sotto
        t=-.84+i*.08
        for s in (-1,1):
            box(.038,.095,.008,t,s*.93,0,gold,p,.002)
            box(.095,.038,.008,s*.93,t,0,gold,p,.002)
    for i in range(14):
        for j in range(14):
            if 4<i<9 and 4<j<9:continue
            cyl(.03,.035,-.78+i*.12,-.78+j*.12,-.145,gold,p,0,12)
    box(1.46,1.46,.055,0,0,0,steel,p,.02,cut=.16)          # dissipatore a due gradini
    box(1.20,1.20,.115,0,0,.055,steel,p,.045,cut=.13)
    for x,y in [(-.80,v) for v in (-.45,-.3,-.15,.15,.3,.45)]+[(.80,v) for v in (-.4,-.2,.2,.4)]+[(v,-.81) for v in (-.35,-.15,.15,.35)]:
        side=abs(x)>.79
        box(.055 if side else .10,.10 if side else .055,.038,x,y,0,cap,p)
        for s in (-1,1):box(.055 if side else .022,.022 if side else .055,.042,x+(0 if side else s*.055),y+(s*.055 if side else 0),0,steel,p,.002)
    poly('tri',[(-.95,-.95),(-.80,-.95),(-.95,-.80)],.001,.006,gold,p,0)
    z=.173
    text('NetSkyDiver',.17,(0,.20,z),ink,p)
    text('ORION  CPU',.11,(0,-.04,z),ink,p)
    text('6 CORE  •  2027',.085,(0,-.24,z),ink,p)
    lights((.25,.85,1));camera(47,3.05,(0,0,-.02))
    def step(k):p.rotation_euler=(0,0,k/FRAMES*math.tau)
    return step,232

# ------------------------------------------------------------------ banco di memoria
def ram():
    p=pivot();p2=pivot();p2.parent=p;p2.rotation_euler=(math.pi/2,0,0)   # si modella steso, poi si alza
    board=mat('pcb',(.008,.055,.032),.2,.35);gold=mat('gold',(1.0,.66,.22),1,.22)
    shell=mat('shell',(.045,.05,.062),.95,.32);brush=mat('brush',(.30,.33,.38),1,.26)
    ink=mat('ink',(.75,.82,.9),.3,.4,(.6,.75,1),.25)
    notch=[(-1.5,-.40),(.04,-.40),(.04,-.31),(.14,-.31),(.14,-.40),(1.5,-.40),(1.5,.34),(-1.5,.34)]
    poly('pcb',notch,-.035,.07,board,p2,.008)
    for i in range(58):
        x=-1.45+i*.05
        if .0<x<.17:continue
        for z in (.036,-.042):box(.033,.115,.006,x,-.335,z,gold,p2,.001)
    top=[(-1.52,-.24),(1.52,-.24),(1.52,.36),(1.30,.36),(1.20,.46),(.55,.46),(.45,.36),(-.45,.36),(-.55,.46),(-1.20,.46),(-1.30,.36),(-1.52,.36)]
    for z in (.036,-.106):poly('plate',top,z,.07,shell,p2,.022)
    for z,face in ((.106,1),(-.118,-1)):
        for x in (-1.05,1.05):
            for k in range(3):poly('slot',[(x-.28+k*.20,-.16),(x-.18+k*.20,-.16),(x-.04+k*.20,.26),(x-.14+k*.20,.26)],z,.012,brush,p2,.004)
        poly('band',rect(1.0,.30,0,.05,.07),z,.012,brush,p2,.004)
    text('NetSkyDiver',.155,(0,.09,.121),ink,p2);text('DDR  •  16 GB',.095,(0,-.06,.121),ink,p2)
    glows=[]
    for i in range(24):                                    # barra luminosa a segmenti
        m=mat(f'led{i}',(.02,.02,.02),0,.3,(0,1,1),1.5);glows.append(m)
        box(.112,.19,.085,-1.38+i*.12,.45,-.043,m,p2,.02)
    lights((.3,1,.75));camera(19,3.45,(0,0,.02))
    import colorsys
    def step(k):
        t=k/FRAMES
        p.rotation_euler=(0,0,math.radians(38)*math.sin(t*math.tau))
        for i,m in enumerate(glows):
            n=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            r,g,b=colorsys.hsv_to_rgb((i/24*.55+t)%1,1,1)
            n.inputs['Emission Color'].default_value=(r,g,b,1)
    return step,168

# ------------------------------------------------------------------ hard disk aperto
def disk():
    case=mat('case',(.20,.21,.24),1,.45);lip=mat('lip',(.42,.44,.48),1,.34)
    mirror=mat('mirror',(.34,.40,.52),1,.13);hub=mat('hub',(.55,.57,.60),1,.28)
    black=mat('black',(.012,.013,.016),.4,.4);gold=mat('gold',(1.0,.66,.22),1,.3)
    copper=mat('copper',(.95,.42,.18),1,.32);alu=mat('alu',(.70,.72,.76),1,.22)
    label=mat('label',(.02,.02,.025),.2,.35);ink=mat('ink',(1,.55,.25),0,.4,(1,.5,.2),1.4)
    box(2.3,2.9,.14,0,0,-.25,case,None,.05,cut=.18)        # corpo
    for x,y,w,d in ((-1.09,0,.12,2.55),(1.09,0,.12,2.55),(0,1.39,1.95,.12),(0,-1.39,1.95,.12)):
        box(w,d,.20,x,y,-.11,lip,None,.03)
    for x,y in ((-.98,1.27),(.98,1.27),(-.98,-1.27),(.98,-1.27),(-1.07,0),(1.07,.1)):
        cyl(.085,.03,x,y,.09,hub);cyl(.035,.006,x,y,.12,black,None,0,6)
    cx,cy=-.02,.37
    cyl(1.0,.035,cx,cy,-.085,mirror);cyl(.995,.012,cx,cy,-.11,black)
    groove=mat('groove',(.60,.68,.82),1,.20)
    for r in (.45,.56,.68,.80,.91):                        # piste concentriche
        poly('ring',circle(r,cx,cy)+[(cx+r,cy)]+circle(r-.007,cx,cy)[::-1]+[(cx+r-.007,cy)],-.0498,.0006,groove,None,0)
    spin=pivot();spin.location=(cx,cy,0)
    cyl(.34,.055,0,0,-.05,hub,spin,.015);cyl(.11,.04,0,0,.005,alu,spin,.012)
    for i in range(6):
        a=i*math.tau/6
        cyl(.035,.022,.23*math.cos(a),.23*math.sin(a),.005,black,spin,.004,6)
    for i in range(3):                                     # riflessi che mostrano la rotazione
        a=i*math.tau/3
        poly('mark',[((r)*math.cos(a+d),(r)*math.sin(a+d)) for r,d in ((.42,0),(.94,-.05),(.94,.05),(.42,.03))],-.0495,.0008,
             mat(f'm{i}',(.55,.75,1),1,.16),spin,0)
    px,py=.66,-.92
    arm=pivot();arm.location=(px,py,0)
    poly('arm',[(-.17,-.12),(.17,-.12),(.10,.45),(.035,1.22),(-.035,1.22),(-.10,.45)],.015,.04,alu,arm,.012)
    poly('hole',[(-.04,.22),(.04,.22),(.015,.75),(-.015,.75)],.056,.004,black,arm,0)
    box(.09,.13,.045,0,1.25,-.01,black,arm);box(.05,.05,.012,0,1.31,.035,gold,arm,.002)
    poly('coil',[(-.30,-.55),(.30,-.55),(.17,-.12),(-.17,-.12)],.0,.05,copper,arm,.018)
    poly('coil2',[(-.17,-.48),(.17,-.48),(.09,-.22),(-.09,-.22)],.051,.006,black,arm,0)
    cyl(.17,.09,px,py,-.02,hub);cyl(.075,.035,px,py,.07,gold)
    poly('magnet',[(.30,-1.36),(.98,-1.36),(.98,-.95),(.72,-.86)],-.11,.17,hub,None,.03)
    box(.62,.40,.02,-.55,-1.05,-.11,label,None,.01)
    text('NetSkyDiver',.105,(-.55,-.98,-.085),ink,None);text('500 GB',.09,(-.55,-1.13,-.085),ink,None)
    box(.42,.09,.03,-.45,-1.33,-.11,gold,None,.004)
    lights((1,.55,.28));camera(52,3.45,(0,-.02,-.05))
    def step(k):
        t=k/FRAMES
        spin.rotation_euler=(0,0,-t*math.tau)              # un giro per ciclo
        arm.rotation_euler=(0,0,math.radians(27+11*math.sin(t*math.tau)+3*math.sin(t*3*math.tau)))
    return step,168

# ------------------------------------------------------------------ AMD Phenom II X6 1090T (socket AM3)
def phenom():
    p=pivot()
    board=mat('pcb',(.030,.125,.050),.15,.36);gold=mat('gold',(1.0,.66,.22),1,.24)
    steel=mat('ihs',(.60,.61,.63),1,.34);ink=mat('ink',(.028,.030,.036),.5,.55);cap=mat('cap',(.34,.22,.11),.2,.4)
    box(2.0,2.0,.075,0,0,-.075,board,p,.008)               # substrato 40 x 40 mm
    # 938 piedini: griglia 31 x 31 senza il centro e l'angolo di riferimento
    pin=cyl(.0145,.085,0,0,-.160,gold,p,0,8);pin.hide_render=True
    for i in range(31):
        for j in range(31):
            if (12<=i<=18 and 12<=j<=18) or (i<2 and j<2) or ((i,j) in ((0,30),(30,0),(30,30))):continue
            o=link(bpy.data.objects.new('pin',pin.data),p);o.location=(-.915+i*.061,-.915+j*.061,0)
    for x in (-.12,0,.12):                                 # condensatori al centro, sotto
        for y in (-.10,.10):box(.075,.13,.03,x,y,-.105,cap,p,.004)
    # coperchio metallico: cornice bassa con gli angoli rientranti e piano rialzato
    def notched(a,c):
        return [(-a+c,-a),(a-c,-a),(a-c,-a+c),(a,-a+c),(a,a-c),(a-c,a-c),(a-c,a),(-a+c,a),(-a+c,a-c),(-a,a-c),(-a,-a+c),(-a+c,-a+c)]
    poly('flange',notched(.89,.15),0,.045,steel,p,.014)
    poly('top',rect(1.56,1.56,0,0,.10),.045,.105,steel,p,.032)
    poly('tri',[(-.97,-.97),(-.83,-.97),(-.97,-.83)],.001,.004,gold,p,0)
    z=.1525
    text('AMD',.30,(0,.43,z),ink,p)
    text('Phenom II X6',.215,(0,.14,z),ink,p)
    text('HDT90ZFBK6DGR',.125,(0,-.12,z),ink,p)
    text('1090T  BLACK EDITION',.095,(0,-.32,z),ink,p)
    text('\u00a9 2009 AMD',.085,(0,-.52,z),ink,p)
    lights((.3,.8,1));camera(47,3.05,(0,0,-.02))
    def smooth(a,b,t):
        u=min(1,max(0,(t-a)/(b-a)));return u*u*(3-2*u)
    def step(k):
        t=k/FRAMES
        flip=math.pi*(smooth(.50,.66,t)+smooth(.84,1.0,t))  # si capovolge e mostra i piedini
        p.rotation_euler=(flip,0,t*math.tau)
    return step,232

# ------------------------------------------------------------------ Terra (immagini NASA Visible Earth, pubblico dominio)
def earth():
    maps=os.environ['MAPPE'];count=72
    def texture(name,build):
        m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;n=t.nodes;n.clear()
        out=n.new('ShaderNodeOutputMaterial');build(t,n,out);return m
    def image(n,name):
        node=n.new('ShaderNodeTexImage');node.image=bpy.data.images.load(os.path.join(maps,name));return node
    def ground(t,n,out):
        p=n.new('ShaderNodeBsdfPrincipled');i=image(n,'terra.jpg')
        t.links.new(i.outputs['Color'],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.55
        t.links.new(p.outputs['BSDF'],out.inputs['Surface'])
    def clouds(t,n,out):                                   # nuvole generate: vortici di rumore
        co=n.new('ShaderNodeTexCoord');noise=n.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=2.6;noise.inputs['Detail'].default_value=9
        noise.inputs['Roughness'].default_value=.66;noise.inputs['Distortion'].default_value=1.1
        t.links.new(co.outputs['Object'],noise.inputs['Vector'])
        ramp=n.new('ShaderNodeMapRange');ramp.inputs['From Min'].default_value=.53;ramp.inputs['From Max'].default_value=.75
        ramp.inputs['To Max'].default_value=.72
        t.links.new(noise.outputs['Fac'],ramp.inputs['Value'])
        white=n.new('ShaderNodeBsdfDiffuse');white.inputs['Color'].default_value=(.92,.94,.97,1)
        clear=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
        t.links.new(ramp.outputs['Result'],mix.inputs['Fac'])
        t.links.new(clear.outputs[0],mix.inputs[1]);t.links.new(white.outputs[0],mix.inputs[2])
        t.links.new(mix.outputs[0],out.inputs['Surface'])
    def air(t,n,out):                                       # atmosfera: azzurro che cresce verso il bordo
        w=n.new('ShaderNodeLayerWeight');w.inputs['Blend'].default_value=.22
        power=n.new('ShaderNodeMath');power.operation='POWER';power.inputs[1].default_value=2.2
        e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(.12,.45,1,1);e.inputs['Strength'].default_value=1.3
        clear=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
        t.links.new(w.outputs['Facing'],power.inputs[0]);t.links.new(power.outputs[0],mix.inputs['Fac'])
        t.links.new(clear.outputs[0],mix.inputs[1]);t.links.new(e.outputs[0],mix.inputs[2])
        t.links.new(mix.outputs[0],out.inputs['Surface'])
    axis=pivot();axis.rotation_euler=(math.radians(8),math.radians(-23.4),0)     # asse inclinato
    spheres=[]
    for name,radius,build in (('ground',1.0,ground),('clouds',1.012,clouds),('air',1.035,air)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=radius)
        o=bpy.context.object;o.parent=axis;o.data.materials.append(texture(name,build));bpy.ops.object.shade_smooth();spheres.append(o)
    sun=bpy.data.lights.new('sun','SUN');sun.energy=4.2;sun.color=(1,.97,.93);sun.angle=.02
    o=link(bpy.data.objects.new('sun',sun));o.rotation_euler=Vector((-.62,-.72,.42)).to_track_quat('Z','Y').to_euler()
    bg=next(n for n in bpy.context.scene.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs['Color'].default_value=(.10,.18,.34,1);bg.inputs['Strength'].default_value=.75
    bpy.context.scene.view_settings.view_transform='Standard'
    camera(0,2.16)
    def step(k):
        a=k/count*math.tau
        spheres[0].rotation_euler=(0,0,a);spheres[1].rotation_euler=(0,0,a+.35)
    return step,144,count

# ------------------------------------------------------------------ porta di rete con il cavo
def net():
    steel=mat('steel',(.62,.64,.68),1,.28);dark=mat('dark',(.010,.011,.014),.3,.5)
    board=mat('pcb',(.012,.11,.06),.15,.38);gold=mat('gold',(1.0,.66,.22),1,.25)
    jacket=mat('jacket',(.012,.14,.62),.1,.36);boot=mat('boot',(.008,.07,.33),.1,.45)
    clear=mat('clear',(.75,.85,.95),.1,.12)
    p=next(n for n in clear.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Transmission Weight'].default_value=.82
    box(1.9,.12,1.35,0,.90,-.72,board,None,.01)
    for x,z in ((-.82,.50),(.82,.50),(-.82,-.60),(.82,-.60)):box(.09,.05,.09,x,.82,z,gold,None,.01)
    # connettore metallico, aperto davanti
    for w,h,x,z in ((1.16,.14,0,.33),(1.16,.14,0,-.50),(.19,.72,-.485,-.36),(.19,.72,.485,-.36)):
        box(w,.84,h,x,.42,z,steel,None,.025)
    box(.80,.05,.70,0,.62,-.36,dark,None,0)
    def glow(name,color):
        return mat(name,(.02,.02,.02),0,.3,color,0)
    link_led=glow('link',(.1,1,.25));act_led=glow('act',(1,.55,.05))
    for x,m in ((-.36,link_led),(.36,act_led)):box(.22,.04,.085,x,-.012,.36,m,None,.012)
    # spina trasparente con i contatti dorati e la gomma
    box(.74,.80,.46,0,.05,-.27,clear,None,.035)
    for i in range(8):box(.036,.40,.14,-.245+i*.07,.17,.035,gold,None,.003)
    box(.30,.34,.06,0,-.16,.19,clear,None,.01)             # linguetta di blocco
    box(.70,.34,.50,0,-.50,-.29,boot,None,.09)
    box(.52,.20,.40,0,-.76,-.24,boot,None,.09)
    path=[Vector(v) for v in ((0,-.82,-.04),(0,-1.75,-.04),(-.30,-1.95,-.66),(-1.75,-1.45,-.70))]
    def at(t):
        u=1-t
        return path[0]*u**3+path[1]*3*u*u*t+path[2]*3*u*t*t+path[3]*t**3
    c=bpy.data.curves.new('cavo','CURVE');c.dimensions='3D';c.bevel_depth=.115;c.bevel_resolution=5
    sp=c.splines.new('POLY');sp.points.add(59)
    for i,pt in enumerate(sp.points):pt.co=(*at(i/59),1)
    c.materials.append(jacket);link(bpy.data.objects.new('cavo',c))
    def pulses(color,count):
        m=mat('p',(.02,.02,.02),0,.3,color,3.2);rings=[]
        for k in range(count):
            r=bpy.data.curves.new('r','CURVE');r.dimensions='3D';r.bevel_depth=.127;r.bevel_resolution=4;r.use_fill_caps=True
            s_=r.splines.new('POLY');s_.points.add(3);r.materials.append(m)
            link(bpy.data.objects.new('r',r));rings.append(s_)
        return rings
    incoming=pulses((.1,1,.35),3);outgoing=pulses((1,.30,.05),2)
    lights((.3,.7,1))
    target=Vector((-.28,-.42,-.16));direction=Vector((-.80,-.80,.52)).normalized()
    cam=bpy.data.cameras.new('c');cam.lens=85;o=link(bpy.data.objects.new('c',cam));bpy.context.scene.camera=o
    o.location=target+direction*(2.75*85/36);o.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    def power(m,value):next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=value
    def step(k):
        t=k/FRAMES
        power(link_led,3.0)
        power(act_led,3.6 if (k*7919)%11<6 else .05)       # lampeggio irregolare, come quello vero
        for rings,sign,offset in ((incoming,-1,0),(outgoing,1,.17)):
            for i,spline in enumerate(rings):
                pos=(offset+i/len(rings)+sign*t)%1
                for j,pt in enumerate(spline.points):
                    pt.co=(*at(min(1,pos*.93+j*.018)),1)
    return step,288

# ------------------------------------------------------------------ adattatore Wi-Fi con due antenne
def wifi():
    shell=mat('shell',(.030,.034,.044),.7,.30);metal=mat('metal',(.62,.64,.68),1,.28)
    rubber=mat('rubber',(.012,.013,.016),.1,.55);gold=mat('gold',(1.0,.66,.22),1,.25)
    box(1.55,.80,.34,0,0,-.80,shell,None,.07,cut=.10)      # corpo
    box(1.25,.50,.035,0,0,-.46,metal,None,.012,cut=.06)
    text('NetSkyDiver  Wi-Fi',.12,(0,-.02,-.42),mat('ink',(.02,.03,.05),.5,.5),None)
    def led(name,color,x):
        m=mat(name,(.02,.02,.02),0,.3,color,0);box(.13,.03,.07,x,-.405,-.66,m,None,.01);return m
    leds=[led('a',(.1,1,.3),-.34),led('b',(.1,.65,1),0),led('c',(1,.55,.05),.34)]
    tips=[]
    for side in (-1,1):                                    # antenne orientate a V
        base=Vector((side*.62,.22,-.52));tip=base+Vector((side*.30,0,1.02))
        cyl(.085,.12,base.x,base.y,-.56,gold,None,.01,20)
        axis=(tip-base).normalized()
        for a,b,radius,m in ((0.04,.22,.050,metal),(.20,1.0,.078,rubber)):
            c=bpy.data.curves.new('ant','CURVE');c.dimensions='3D';c.bevel_depth=radius;c.bevel_resolution=5;c.use_fill_caps=True
            sp=c.splines.new('POLY');sp.points.add(1)
            sp.points[0].co=(*(base+(tip-base)*a),1);sp.points[1].co=(*(base+(tip-base)*b),1)
            c.materials.append(m);link(bpy.data.objects.new('ant',c))
        tips.append(tip)
    def wave_material(i):                                  # onda radio: luce che svanisce allargandosi
        m=bpy.data.materials.new(f'w{i}');m.use_nodes=True;t=m.node_tree;n=t.nodes;n.clear()
        out=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(.08,.72,1,1);e.inputs['Strength'].default_value=2.2
        clear=n.new('ShaderNodeBsdfTransparent');mix=n.new('ShaderNodeMixShader')
        t.links.new(clear.outputs[0],mix.inputs[1]);t.links.new(e.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],out.inputs['Surface'])
        return m,mix
    waves=[]
    for j,tip in enumerate(tips):
        for i in range(3):
            m,mix=wave_material(j*3+i)
            c=bpy.data.curves.new('wave','CURVE');c.dimensions='3D';c.bevel_depth=.022;c.bevel_resolution=3
            sp=c.splines.new('POLY');sp.points.add(48)
            for k,pt in enumerate(sp.points):
                a=k/48*math.tau;pt.co=(math.cos(a),math.sin(a),0,1)
            c.materials.append(m);o=link(bpy.data.objects.new('wave',c));waves.append((o,c,mix,tip,i,j))
    lights((.3,.7,1))
    target=Vector((0,0,-.10));direction=Vector((-.22,-1,.46)).normalized()
    cam=bpy.data.cameras.new('c');cam.lens=85;o=link(bpy.data.objects.new('c',cam));bpy.context.scene.camera=o
    o.location=target+direction*(2.75*85/36);o.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    def power(m,value):next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=value
    def step(k):
        t=k/FRAMES
        power(leds[0],3.0);power(leds[1],3.0 if (k//6)%2==0 else .8);power(leds[2],3.6 if (k*7919)%11<6 else .05)
        for o,c,mix,tip,i,j in waves:
            grow=(t*2+i/3+j*.16)%1
            radius=.10+.52*grow
            o.location=(tip.x,tip.y,tip.z-.04);o.scale=(radius,radius,radius)
            c.bevel_depth=.022/radius                      # spessore costante mentre si allarga
            mix.inputs['Fac'].default_value=(1-grow)**1.3
    return step,288

# ------------------------------------------------------------------ il computer, aperto: un modello per stato
def computer(color):
    case=mat('case',(.028,.031,.040),.8,.34);edge=mat('edge',(.45,.47,.52),1,.28)
    board=mat('pcb',(.010,.075,.055),.2,.40);steel=mat('steel',(.66,.68,.72),1,.26)
    black=mat('black',(.012,.012,.015),.4,.38);gold=mat('gold',(1.0,.66,.22),1,.25)
    shroud=mat('shroud',(.05,.055,.07),.85,.30);light=mat('light',(.02,.02,.02),0,.3,color,2.6)
    soft=mat('soft',(.02,.02,.02),0,.3,color,1.2)
    def slab(w,h,d,x,y,z,m,parent=None,bevel=.015):        # larghezza x, profondità d su y, altezza z
        return box(w,d,h,x,y,z-h/2,m,parent,bevel)
    slab(1.90,2.20,.06,0,.42,0,case)                       # fondo del case
    for x,z,w,h in ((-.95,0,.08,2.20),(.95,0,.08,2.20),(0,1.10,1.98,.08),(0,-1.10,1.98,.08)):
        slab(w,h,.66,x,.12,z,case,None,.025)
        slab(max(.03,w-.05) if w<h else w,h if w<h else .03,.02,x,-.22,z,edge,None,.006)
    for x in (-.70,.70):slab(.30,.07,.55,x,.12,-1.17,black)
    slab(1.45,1.45,.03,-.17,.36,.28,board)                 # scheda madre
    for i in range(5):slab(.09,.09,.09,-.78+i*.11,.30,.93,black)
    for i in range(7):slab(.055,.11,.06,-.83,.31,.55-i*.09,gold,None,.006)
    for i in range(4):                                     # banchi di memoria con la luce
        x=.12+i*.085
        slab(.045,.72,.17,x,.26,.45,shroud);slab(.047,.66,.03,x,.165,.45,light,None,.006)
    fans=[]
    def fan(x,y,z,r,blades=7):
        rot=link(bpy.data.objects.new('rot',None));rot.location=(x,y,z);rot.rotation_euler=(math.pi/2,0,0)
        spin=link(bpy.data.objects.new('spin',None),rot)
        for i in range(blades):
            a=i*math.tau/blades
            pts=[(r*f*math.cos(a+d),r*f*math.sin(a+d)) for f,d in ((.22,0),(.94,-.10),(.94,.42),(.22,.55))]
            poly('blade',pts,0,.022,steel,spin,.005)
        cyl(r*.24,.05,0,0,-.005,black,spin,.01);cyl(r*.10,.012,0,0,.046,soft,spin,.003)
        ring=poly('ring',circle(r*1.10)+[(r*1.10,0)]+circle(r*1.0)[::-1]+[(r*1.0,0)],-.01,.05,light,rot,0)
        fans.append(spin)
    for i in range(14):slab(.62,.018,.30,-.33,.19,.20+i*.042,steel,None,.003)     # alette del dissipatore
    slab(.66,.05,.32,-.33,.19,.82,black)
    fan(-.33,.005,.48,.29)
    slab(1.42,.32,.34,-.19,.19,-.32,shroud,None,.05)       # scheda video
    slab(1.30,.03,.02,-.19,.015,-.19,light,None,.004)
    for x in (-.55,.02):fan(x,.005,-.34,.135,9)
    slab(.10,.40,.02,-.92,.02,-.32,edge)
    text('GEFORCE',.075,(.47,-.005,-.33),mat('ink',(.7,.75,.8),.3,.4,(.6,.7,.8),.5),None,(math.pi/2,0,0))
    slab(1.80,.46,.55,0,.12,-.80,black,None,.04)           # alimentatore
    text('NetSkyDiver',.17,(-.35,-.165,-.80),mat('logo',(.9,.92,.95),.4,.3,(.8,.85,.9),.7),None,(math.pi/2,0,0))
    for i,z in enumerate((.72,.56,.40)):slab(.05,.05,.04,.84,-.225,z,light,None,.008)
    fan(.66,.33,.72,.17);fan(.66,.33,.28,.17)
    lights((.35,.7,1))
    target=Vector((0,0,0));direction=Vector((-.50,-1,.26)).normalized()
    cam=bpy.data.cameras.new('c');cam.lens=85;o=link(bpy.data.objects.new('c',cam));bpy.context.scene.camera=o
    o.location=target+direction*(2.85*85/36);o.rotation_euler=direction.to_track_quat('Z','Y').to_euler()
    def step(k):
        for i,spin in enumerate(fans):spin.rotation_euler=(0,0,-k/FRAMES*math.tau*2)
        glow=next(n for n in light.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        glow.inputs['Emission Strength'].default_value=2.4+.9*math.sin(k/FRAMES*math.tau)   # luce che respira
    return step,264

def pc0():return computer((.08,1.0,.45))
def pc1():return computer((1.0,.55,.04))
def pc2():return computer((1.0,.05,.06))

ALL={'pc0':pc0,'pc1':pc1,'pc2':pc2,'wifi':wifi,'rete':net,'terra':earth,'cpu':cpu,'ram':ram,'disco':disk,'cpu-phenom-ii':phenom}
for name,build in ((n,ALL[n]) for n in (os.environ.get('SOLO') or ','.join(ALL)).split(',')):
    scene=reset();step,size,*count=build();count=count[0] if count else FRAMES
    scene.render.resolution_x=scene.render.resolution_y=size
    for k in ([0,18] if TEST else range(count)):
        step(k)
        scene.render.filepath=os.path.join(OUT,f'{name}-{k:02d}.png')
        bpy.ops.render.render(write_still=True)
    print('fatto',name,scene.cycles.device,flush=True)
