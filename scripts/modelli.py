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

# ------------------------------------------------------------------ strumenti da cruscotto: la lancetta la disegna l'HUD
def gauges():
    chrome=mat('chrome',(.80,.83,.90),1,.13);rim=mat('rim',(.05,.06,.085),.9,.28)
    face=mat('face',(.004,.007,.016),.4,.42);inner=mat('inner',(.010,.018,.038),.6,.30)
    ink=mat('ink',(.85,.90,.98),0,.5,(.80,.88,1),.75);soft=mat('soft',(.35,.45,.62),0,.5,(.35,.48,.70),.45)
    slot=mat('slot',(.001,.006,.009),.2,.10)
    zones=[mat(n,c,0,.4,c,1.5) for n,c in (('g',(.02,.85,.35)),('a',(1.0,.45,.01)),('r',(1.0,.03,.02)))]
    def angle(t):return math.radians(225-(t-20)/80*270)
    def turn(o,x=0,z=0,depth=0):o.location=(x,-depth,z);o.rotation_euler=(math.pi/2,0,0);return o
    def flat(points,m,depth,high=.01):
        o=poly('p',points,0,high,m,None,.002);return turn(o,depth=depth)
    def torus(radius,thick,m,depth):
        c=bpy.data.curves.new('t','CURVE');c.dimensions='3D';c.bevel_depth=thick;c.bevel_resolution=10
        sp=c.splines.new('POLY');sp.points.add(179)
        for i,p in enumerate(sp.points):
            a=i/180*math.tau;p.co=(math.cos(a)*radius,-depth,math.sin(a)*radius,1)
        sp.use_cyclic_u=True;c.materials.append(m);link(bpy.data.objects.new('t',c))
    turn(cyl(.97,.10,0,0,0,face,None,.01,128),depth=-.10)
    turn(cyl(.40,.02,0,0,0,inner,None,.008,96),depth=0)
    torus(.925,.068,chrome,.04);torus(.855,.016,rim,.02);torus(.992,.010,rim,-.02);torus(.405,.008,chrome,.022)
    for lo,hi,m in ((20,65,zones[0]),(65,80,zones[1]),(80,100,zones[2])):
        steps=[angle(lo+(hi-lo)*i/40) for i in range(41)]
        flat([(math.cos(a)*.825,math.sin(a)*.825) for a in steps]+[(math.cos(a)*.775,math.sin(a)*.775) for a in steps[::-1]],m,.004)
    for t in range(20,101,2):
        a=angle(t);big=t%20==0;mid=t%10==0
        inner_r,width=(.62,.013) if big else (.66,.008) if mid else (.70,.0045)
        d=(math.cos(a),math.sin(a));n=(-d[1]*width,d[0]*width)
        flat([(d[0]*inner_r+n[0],d[1]*inner_r+n[1]),(d[0]*.755+n[0],d[1]*.755+n[1]),(d[0]*.755-n[0],d[1]*.755-n[1]),(d[0]*inner_r-n[0],d[1]*inner_r-n[1])],ink if mid else soft,.008)
        if big:text(str(t),.135,(math.cos(a)*.49,-.04,math.sin(a)*.49),ink,None,(math.pi/2,0,0))
    turn(box(.66,.27,.02,0,0,0,chrome,None,.008,cut=.05),z=-.60,depth=.006)
    turn(box(.61,.22,.02,0,0,0,slot,None,.004,cut=.04),z=-.60,depth=.012)
    labels=[]
    for name in ('CPU','GPU'):
        text_objects=set(bpy.context.scene.collection.objects)
        text(name,.17,(0,-.05,.25),ink,None,(math.pi/2,0,0))
        labels.append([o for o in bpy.context.scene.collection.objects if o not in text_objects])
    for loc,color,power,size in (((-2.4,-2.6,3.0),(1,.96,.92),80,1.6),((3.0,-1.4,-.4),(.25,.65,1),70,1.4),((.4,-1.0,3.2),(1,1,1),30,2.6)):
        l=bpy.data.lights.new('a','AREA');l.energy=power;l.color=color;l.size=size
        o=link(bpy.data.objects.new('a',l));o.location=loc;o.rotation_euler=Vector(loc).to_track_quat('Z','Y').to_euler()
    cam=bpy.data.cameras.new('c');cam.type='ORTHO';cam.ortho_scale=2.02;o=link(bpy.data.objects.new('c',cam));bpy.context.scene.camera=o
    o.location=(0,-6,0);o.rotation_euler=(math.pi/2,0,0)
    def step(k):
        for i,parts in enumerate(labels):
            for part in parts:part.hide_render=i!=k
    return step,368,2

# ------------------------------------------------------------------ meteo animato: un giro di 24 fotogrammi per ogni tempo
def weather(kind):
    import bmesh
    sun=mat('sun',(1.0,.55,.04),.0,.45,(1.0,.50,.02),.85);moon=mat('moon',(.75,.80,.92),0,.55,(.55,.65,.95),.35)
    cloud=mat('cloud',(.82,.86,.94),0,.75,(.35,.42,.60),.10);dark=mat('dark',(.26,.30,.40),0,.75,(.12,.15,.25),.10)
    water=mat('water',(.08,.45,1.0),.0,.10,(.05,.35,1.0),.7);ice=mat('ice',(.92,.96,1),0,.25,(.7,.85,1),.6)
    bolt=mat('bolt',(1,.75,.02),0,.3,(1,.70,.02),2.2);mist=mat('mist',(.62,.68,.80),0,.6,(.45,.55,.75),.35)
    def ball(x,y,z,r,m):
        me=bpy.data.meshes.new('b');b=bmesh.new();bmesh.ops.create_uvsphere(b,u_segments=48,v_segments=24,radius=r);b.to_mesh(me);b.free()
        me.materials.append(m)
        for f in me.polygons:f.use_smooth=True
        o=link(bpy.data.objects.new('b',me));o.location=(x,y,z);return o
    def stroke(a,b,r,m):
        c=bpy.data.curves.new('s','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=6;c.use_fill_caps=True
        sp=c.splines.new('POLY');sp.points.add(1);sp.points[0].co=(*a,1);sp.points[1].co=(*b,1)
        c.materials.append(m);return link(bpy.data.objects.new('s',c))
    def flat(points,m,y,depth=.12):                        # sagoma piatta rivolta verso chi guarda
        c=bpy.data.curves.new('f','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=depth/2;c.bevel_depth=.025
        sp=c.splines.new('POLY');sp.points.add(len(points)-1);sp.use_cyclic_u=True
        for p,(x,z) in zip(sp.points,points):p.co=(x,z,0,1)
        c.materials.append(m);o=link(bpy.data.objects.new('f',c));o.location=(0,y,0);o.rotation_euler=(math.pi/2,0,0);return o
    def group(parts,x=0,z=0):                              # più pezzi che si muovono insieme
        root=link(bpy.data.objects.new('g',None));root.location=(x,0,z)
        for part in parts:part.parent=root
        return root
    def star(x,z,y,r):
        core=group([ball(0,0,0,r,sun)],x,z);core.location.y=y
        rays=[]
        for i in range(10):
            a=i*math.tau/10;d=(math.cos(a),math.sin(a))
            rays.append(stroke((d[0]*r*1.28,0,d[1]*r*1.28),(d[0]*r*1.75,0,d[1]*r*1.75),r*.11,sun))
        halo=group(rays,x,z);halo.location.y=y
        def turn(t):
            halo.rotation_euler=(0,t*math.tau/10,0)        # un raggio al giro: senza scatti
            pulse=1+.05*math.sin(t*math.tau);core.scale=(pulse,)*3
        return turn
    def crescent(x,z,y,r):
        a0,a1=math.radians(75),math.radians(315)
        outer=[(r*math.cos(a0+(a1-a0)*i/40),r*math.sin(a0+(a1-a0)*i/40)) for i in range(41)]
        p0,p1=Vector(outer[-1]),Vector(outer[0]);mid=Vector((-r*.10,r*.02))
        inner=[tuple((1-t)**2*p0+2*(1-t)*t*mid+t*t*p1) for t in (i/20 for i in range(1,20))]
        body=group([flat(outer+inner,moon,y,.16)],x,z)
        stars=[group([ball(0,0,0,.055,ice)],sx,sz) for sx,sz in ((.62,.52),(.80,-.10),(.34,.04))]
        def turn(t):
            body.rotation_euler=(0,.07*math.sin(t*math.tau),0)
            for i,st in enumerate(stars):st.scale=(.35+.65*(.5+.5*math.sin((t+i/3)*math.tau)),)*3
        return turn
    def puff(x,z,y,k,m,drift=.08,shift=0):
        root=group([ball(dx*k,dy*k+y,dz*k,r*k,m) for dx,dy,dz,r in
              ((-.55,0,-.05,.34),(-.18,-.05,.17,.46),(.30,0,.10,.40),(.62,.02,-.08,.30),(.02,-.10,-.10,.38),(-.30,.05,-.12,.34),(.36,-.04,-.13,.32))],x,z)
        def turn(t):
            root.location.x=x+drift*math.sin((t+shift)*math.tau)
            root.location.z=z+drift*.30*math.sin((t+shift)*math.tau*2)
        return turn
    def rain(columns,speed=3):
        drops=[]
        for i,x in enumerate(columns):
            for j in range(2):
                drops.append((group([stroke((0,0,0),(-.09,0,-.22),.040,water)],x,0),(i*.37+j*.5)%1))
        def turn(t):
            for root,phase in drops:
                p=(t*speed+phase)%1
                root.location=(root.location.x,.12,-.22-p*.62)
                root.scale=(min(1,.4+p*3),)*3 if p<.9 else (max(.01,(1-p)*10),)*3
        return turn
    def snow():
        flakes=[]
        for i,x in enumerate((-.55,-.20,.16,.52)):
            parts=[stroke((-.12*math.cos(a),0,-.12*math.sin(a)),(.12*math.cos(a),0,.12*math.sin(a)),.026,ice) for a in (0,math.pi/3,2*math.pi/3)]
            flakes.append((group(parts,x,0),x,(i*.29)%1))
        def turn(t):
            for root,x,phase in flakes:
                p=(t+phase)%1
                root.location=(x+.09*math.sin((t*2+phase)*math.tau),-.1,-.34-p*.62)
                root.rotation_euler=(0,(t+phase)*math.tau/3,0)
                root.scale=(min(1,.3+p*4),)*3 if p<.88 else (max(.01,(1-p)*8),)*3
        return turn
    def lightning():
        shape=flat([(.10,.02),(-.30,-.48),(-.04,-.46),(-.20,-.90),(.34,-.30),(.06,-.32),(.26,.02)],bolt,-.45)
        flash=bpy.data.lights.new('f','POINT');flash.color=(.75,.85,1);o=link(bpy.data.objects.new('f',flash));o.location=(.05,-.9,.1)
        def turn(t):
            on=int(t*24) in (3,4,7,15,16)
            shape.hide_render=not on;flash.energy=45 if on else 0
        return turn
    def mist_bars():
        bars=[(group([stroke((-w,-.1,0),(w,-.1,0),.085,mist)],d,z),d,i/3) for i,(w,d,z) in enumerate(((.66,-.05,-.12),(.52,.12,-.40),(.62,-.02,-.68)))]
        def turn(t):
            for root,d,phase in bars:root.location.x=d+.16*math.sin((t+phase)*math.tau)
        return turn
    moves=[
        lambda:[star(0,0,0,.52)],
        lambda:[crescent(-.08,0,0,.68)],
        lambda:[star(.34,.34,.45,.36),puff(-.10,-.22,0,.92,cloud,.12)],
        lambda:[crescent(.36,.34,.45,.48),puff(-.10,-.22,0,.92,cloud,.12)],
        lambda:[puff(.24,.24,.35,.76,dark,.14,.5),puff(-.06,-.10,0,1.0,cloud,.10)],
        lambda:[puff(0,.30,0,1.02,dark,.04),rain((-.46,-.12,.24,.58))],
        lambda:[puff(0,.32,0,1.02,dark,.04),rain((-.55,.52)),lightning()],
        lambda:[puff(0,.30,0,1.02,cloud,.05),snow()],
        lambda:[puff(0,.36,.2,.80,cloud,.10),mist_bars()]][kind]()
    for loc,color,power,size in (((-2.4,-2.6,3.0),(1,.96,.92),170,2.0),((3.0,-1.2,.6),(.45,.65,1),90,1.6),((.4,2.6,2.0),(.45,.65,1),90,2.4)):
        l=bpy.data.lights.new('a','AREA');l.energy=power;l.color=color;l.size=size
        o=link(bpy.data.objects.new('a',l));o.location=loc;o.rotation_euler=Vector(loc).to_track_quat('Z','Y').to_euler()
    cam=bpy.data.cameras.new('c');cam.type='ORTHO';cam.ortho_scale=2.15;o=link(bpy.data.objects.new('c',cam));bpy.context.scene.camera=o
    o.location=(0,-6,0);o.rotation_euler=(math.pi/2,0,0)
    def step(k):
        for move in moves:move(k/24)
    return step,200,24

ALL={**{f'meteo{i}':(lambda i=i:weather(i)) for i in range(9)},'quadranti':gauges,'wifi':wifi,'rete':net,'terra':earth,'cpu':cpu,'ram':ram,'disco':disk,'cpu-phenom-ii':phenom}
for name,build in ((n,ALL[n]) for n in (os.environ.get('SOLO') or ','.join(ALL)).split(',')):
    scene=reset();step,size,*count=build();count=count[0] if count else FRAMES
    scene.render.resolution_x=scene.render.resolution_y=size
    for k in ([0,18] if TEST and count>18 else range(count)):
        step(k)
        scene.render.filepath=os.path.join(OUT,f'{name}-{k:02d}.png')
        bpy.ops.render.render(write_still=True)
    print('fatto',name,scene.cycles.device,flush=True)
