"""Rende i pianeti che ruotano (64 fotogrammi ciascuno) per la scheda astronomica dell'HUD.

blender -b --factory-startup -P pianeti.py -- <cartella mappe> <cartella uscita>
Mappe 2k di https://www.solarsystemscope.com/textures/ (CC BY 4.0): sun, mercury, venus_atmosphere, mars,
jupiter, saturn, uranus, neptune (.jpg) e saturn_ring.png. La Terra usa terra.png di modelli.py."""
import bpy,bmesh,math,os,sys
from mathutils import Vector
MAPS,OUT=sys.argv[sys.argv.index('--')+1:][:2]
FRAMES,SIZE=64,192
# nome: (mappa, inclinazione dell'asse in gradi, inclinazione di vista)
BODIES={'sole':('sun',7.25,8),'mercurio':('mercury',.03,8),'venere':('venus_atmosphere',177.4,8),'marte':('mars',25.2,10),
        'giove':('jupiter',3.1,6),'saturno':('saturn',26.7,20),'urano':('uranus',97.8,12),'nettuno':('neptune',28.3,12)}
def material(path,sun=False,alpha=False):
    m=bpy.data.materials.new('m');m.use_nodes=True;t=m.node_tree;n=t.nodes;n.clear()
    out=n.new('ShaderNodeOutputMaterial');i=n.new('ShaderNodeTexImage');i.image=bpy.data.images.load(path);i.extension='EXTEND' if alpha else 'REPEAT'
    if sun:
        e=n.new('ShaderNodeEmission');t.links.new(i.outputs['Color'],e.inputs['Color']);e.inputs['Strength'].default_value=1.15
        t.links.new(e.outputs[0],out.inputs[0])
    else:
        p=n.new('ShaderNodeBsdfPrincipled');t.links.new(i.outputs['Color'],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.8
        if alpha:
            t.links.new(i.outputs['Alpha'],p.inputs['Alpha'])
            t.links.new(i.outputs['Color'],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.22
        t.links.new(p.outputs[0],out.inputs[0])
    return m
def empty(parent=None):
    o=bpy.data.objects.new('e',None);bpy.context.collection.objects.link(o);o.parent=parent;return o
def ring(parent,inner,outer,mat):
    bm=bmesh.new();uv=bm.loops.layers.uv.new();n=180
    for i in range(n):
        a,b=i*math.tau/n,(i+1)*math.tau/n
        quad=[(inner,a,0),(outer,a,1),(outer,b,1),(inner,b,0)]
        f=bm.faces.new([bm.verts.new((r*math.cos(t),r*math.sin(t),0)) for r,t,_ in quad])
        for loop,(_,_,u) in zip(f.loops,quad):loop[uv].uv=(u,.5)
    me=bpy.data.meshes.new('ring');bm.to_mesh(me);bm.free();me.materials.append(mat)
    o=bpy.data.objects.new('ring',me);bpy.context.collection.objects.link(o);o.parent=parent
for name,(texture,tilt,view) in BODIES.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False
    s.render.film_transparent=True;s.view_settings.view_transform='Standard'
    s.render.resolution_x=s.render.resolution_y=SIZE
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True
    bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.10,.18,.34,1);bg.inputs['Strength'].default_value=.6
    outer=empty();outer.rotation_euler=(math.radians(view),0,0)               # il polo nord verso chi guarda
    axis=empty(outer);axis.rotation_euler=(0,math.radians(-tilt),0)           # inclinazione vera dell'asse
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=1.0)
    globe=bpy.context.object;globe.parent=axis;bpy.ops.object.shade_smooth()
    globe.data.materials.append(material(os.path.join(MAPS,texture+'.jpg'),name=='sole'))
    if name=='giove':globe.scale=(1,1,.935)
    if name=='saturno':
        globe.scale=(1,1,.90);ring(axis,1.24,2.27,material(os.path.join(MAPS,'saturn_ring.png'),alpha=True))
    light=bpy.data.lights.new('sun','SUN');light.energy=4.0;light.color=(1,.97,.93)
    o=bpy.data.objects.new('sun',light);s.collection.objects.link(o);o.rotation_euler=Vector((-.62,-.72,.36)).to_track_quat('Z','Y').to_euler()
    cam=bpy.data.cameras.new('c');cam.type='ORTHO';cam.ortho_scale=4.62 if name=='saturno' else 2.08
    c=bpy.data.objects.new('c',cam);s.collection.objects.link(c);s.camera=c;c.location=(0,-10,0);c.rotation_euler=(math.pi/2,0,0)
    for k in range(FRAMES):
        globe.rotation_euler=(0,0,k/FRAMES*math.tau)                          # da ovest a est attorno al suo polo
        s.render.filepath=os.path.join(OUT,f'{name}-{k:02d}.png');bpy.ops.render.render(write_still=True)
    print('fatto',name,flush=True)
