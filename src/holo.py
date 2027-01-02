"""Componenti 3D (processore, memoria, hard disk) animati dentro gli anelli dell'HUD.

I 48 fotogrammi di ciascuno sono resi con Blender (scripts/modelli.py) e conservati nel server grafico:
animarli costa solo una copia."""
import math,os,time,cairo
from system_monitor import model
from orion_type import logo_paths

FRAMES=48
FOLDER=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets','models')
FILES={'cpu':'cpu.png','ram':'ram.png','disk':'disco.png','earth':'terra.png','net':'rete.png','quadranti':'quadranti.png','usb-penna':'usb-penna.png','usb-disco':'usb-disco.png','usb-vuoto':'usb-vuoto.png','wifi':'wifi.png'}
if 'Phenom' in model and os.path.exists(os.path.join(FOLDER,'cpu-phenom-ii.png')):
    FILES['cpu']='cpu-phenom-ii.png'                       # il processore vero di questo computer
_strips={}
_motion={}

def area(cx,cy,r):
    return (cx-r-2,cy-r-2,2*r+4,2*r+4)

def strip(kind,target,pixels):
    """La striscia dei fotogrammi ridotta alla misura sullo schermo (con un buon filtro), una volta sola."""
    # una voce per misura: lo stesso modello (la Terra) serve all'orologio e alla scheda, in due grandezze
    if (kind,pixels) not in _strips:
        for old in [k for k in _strips if k[0]==kind][:-1]:del _strips[old]      # al massimo due misure per modello
        source=cairo.ImageSurface.create_from_png(os.path.join(FOLDER,FILES[kind]))
        size=source.get_height();count=source.get_width()//size
        small=cairo.ImageSurface(cairo.FORMAT_ARGB32,pixels*count,pixels)
        g=cairo.Context(small)
        for i in range(count):
            g.save();g.translate(i*pixels,0);g.rectangle(0,0,pixels,pixels);g.clip();g.scale(pixels/size,pixels/size)
            g.set_source_surface(source,-i*size,0);g.get_source().set_filter(cairo.FILTER_GOOD);g.paint();g.restore()
        kept=target.create_similar(cairo.CONTENT_COLOR_ALPHA,pixels*count,pixels)
        g=cairo.Context(kept);g.set_source_surface(small,0,0);g.paint()
        _strips[kind,pixels]=(kept,count)
    return _strips[kind,pixels]

def blit(g,kind,cx,cy,r,turn,light):
    """Copia il fotogramma al punto turn (0…1) del giro, grande 2r."""
    pixels=max(8,round(2*r*g.get_matrix().xx))
    frames,count=strip(kind,g.get_target(),pixels)
    g.save();g.translate(cx-r,cy-r);g.scale(2*r/pixels,2*r/pixels)
    g.rectangle(0,0,pixels,pixels);g.clip()
    g.set_source_surface(frames,-(int(turn*count)%count)*pixels,0);g.paint_with_alpha(min(1,light));g.restore()

LOGO_AREA=(8,50,240,76)                                     # marchio nel riquadro Desktop System
LOGO_ORBIT=7.0                                             # secondi per un giro del satellite
LOGO_SCAN=4.0                                              # secondi tra una scansione e l'altra
_logo={}

def letters(g):
    """I contorni del marchio, nelle coordinate del riquadro."""
    g.save();g.translate(24,62);g.transform(cairo.Matrix(1.055,0,-.12,1.42,0,0))
    g.new_path()
    for ch in 'NetSkyDiver':
        width,contours=logo_paths[ch]
        for contour in contours.split(';'):
            g.new_sub_path()
            for point in contour.split():g.line_to(*map(float,point.split(',')))
            g.close_path()
        g.translate(width+4.4,0)
    g.restore()

def hologram(target,scale):
    """Lettere luminose, disegnate una volta: alone, corpo trasparente a righe e filo chiaro."""
    x,y,w,h=LOGO_AREA
    surface=target.create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(w*scale),math.ceil(h*scale))
    g=cairo.Context(surface);g.scale(scale,scale);g.translate(-x,-y)
    g.set_fill_rule(cairo.FILL_RULE_EVEN_ODD);g.set_line_join(cairo.LINE_JOIN_ROUND)
    for width,alpha in ((9,.05),(5.5,.09),(3,.18)):
        letters(g);g.set_source_rgba(.25,.80,1,alpha);g.set_line_width(width);g.stroke()
    body=cairo.LinearGradient(0,62,0,106)
    body.add_color_stop_rgba(0,.80,.98,1,.95);body.add_color_stop_rgba(.55,.30,.80,1,.62);body.add_color_stop_rgba(1,.16,.52,.95,.80)
    letters(g);g.set_source(body);g.fill()
    g.save();letters(g);g.clip()
    for line in range(62,108,3):g.rectangle(16,line,226,1)
    g.set_source_rgba(0,.08,.18,.30);g.fill();g.restore()
    letters(g);g.set_source_rgba(.86,.99,1,.95);g.set_line_width(.9);g.stroke()
    return surface

def orbit(angle):
    """Punto dell'orbita inclinata attorno al nome; il secondo valore è >0 quando passa davanti."""
    tilt=math.radians(-6)
    u,v=110*math.cos(angle),25*math.sin(angle)
    return (129+u*math.cos(tilt)-v*math.sin(tilt),86+u*math.sin(tilt)+v*math.cos(tilt)),math.sin(angle)

def satellite(g,head,front,light):
    """La metà dell'orbita davanti (front) o dietro al nome: anello, scia e satellite."""
    g.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(22,0,-1):                               # scia
        a=head-k*.065
        (x0,y0),depth=orbit(a)
        if (depth>0)!=front:continue
        fade=1-k/23
        g.move_to(x0,y0);g.line_to(*orbit(a+.065)[0])
        g.set_source_rgba(.55,.95,1,fade*(.95 if front else .45)*light);g.set_line_width(.6+2.2*fade);g.stroke()
    (x,y),depth=orbit(head)
    if (depth>0)!=front:return
    size=2.9+1.1*depth
    glow=cairo.RadialGradient(x,y,0,x,y,size*3.4)
    glow.add_color_stop_rgba(0,.75,.97,1,.75*light);glow.add_color_stop_rgba(1,.25,.75,1,0)
    g.new_path();g.arc(x,y,size*3.4,0,math.tau);g.set_source(glow);g.fill()
    g.new_path();g.arc(x,y,size,0,math.tau);g.set_source_rgba(.94,1,1,(1 if front else .6)*light);g.fill()

def ring_layer(target,scale,front):
    """Mezzo anello dell'orbita, fermo."""
    x,y,w,h=LOGO_AREA
    surface=target.create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(w*scale),math.ceil(h*scale))
    g=cairo.Context(surface);g.scale(scale,scale);g.translate(-x,-y);g.set_line_width(.8)
    for k in range(72):
        a=k*math.tau/72
        (x0,y0),depth=orbit(a)
        if (depth>0)==front:g.move_to(x0,y0);g.line_to(*orbit(a+math.tau/72)[0])
    g.set_source_rgba(.45,.80,1,.34 if front else .17);g.stroke()
    return surface

def layer(g,name,x,y,scale,light):
    g.save();g.translate(x,y);g.scale(1/scale,1/scale);g.set_source_surface(_logo[name],0,0);g.paint_with_alpha(light);g.restore()

def logo(g,light,now=None):
    """Il marchio olografico: satellite in orbita e linea di scansione, come radar e orologio."""
    now=time.time() if now is None else now
    light=min(1,light)
    x,y,w,h=LOGO_AREA
    scale=g.get_matrix().xx
    if _logo.get('scale')!=scale:
        _logo.update(scale=scale,letters=hologram(g.get_target(),scale),back=ring_layer(g.get_target(),scale,False),front=ring_layer(g.get_target(),scale,True))
    head=now/LOGO_ORBIT*math.tau%math.tau
    g.save();g.rectangle(x,y,w,h);g.clip()
    layer(g,'back',x,y,scale,light)
    satellite(g,head,False,light)
    layer(g,'letters',x,y,scale,light)
    pass_=now%LOGO_SCAN/LOGO_SCAN*2                        # metà ciclo scorre, metà riposa
    if pass_<1:
        at=56+pass_*56
        beam=cairo.LinearGradient(0,at-7,0,at+2)
        beam.add_color_stop_rgba(0,.6,1,1,0);beam.add_color_stop_rgba(.8,.75,1,1,.75*light);beam.add_color_stop_rgba(1,1,1,1,0)
        g.save();g.set_fill_rule(cairo.FILL_RULE_EVEN_ODD);letters(g);g.clip()
        g.rectangle(16,at-7,226,9);g.set_source(beam);g.fill();g.restore()
        if 62<at<106:
            g.move_to(20,at);g.line_to(238,at);g.set_source_rgba(.55,.95,1,.20*light);g.set_line_width(.7);g.stroke()
    layer(g,'front',x,y,scale,light)
    satellite(g,head,True,light)
    g.restore()

# giorni di rotazione veri: sullo schermo sono compressi (radice), così l'ordine resta e anche Venere si muove
SPIN={'Sole':25.4,'Mercurio':58.6,'Venere':243,'Terra':1,'Marte':1.03,'Giove':.41,'Saturno':.44,'Urano':.72,'Nettuno':.67}
PLANET_RADIUS=60                                           # zona da ridisegnare attorno al centro

def planet_frame(name,now=None):
    """Il fotogramma del momento: si ridisegna solo quando cambia."""
    period=12*SPIN[name]**.3
    return int((time.time() if now is None else now)%period/period*(72 if name=='Terra' else 64))

def planet(g,name,cx,cy,light,now=None):
    """Il pianeta che ruota sul suo asse inclinato; False se per questo corpo non c'è il modello."""
    if name not in SPIN:return False
    kind='earth' if name=='Terra' else 'planet-'+name
    if kind!='earth':
        FILES[kind]=f'pianeta-{name.lower()}.png'
        if not os.path.exists(os.path.join(FOLDER,FILES[kind])):return False
    for other in [k for k in _strips if k[0].startswith('planet-') and k[0]!=kind]:del _strips[other]   # uno solo in memoria
    period=12*SPIN[name]**.3
    blit(g,kind,cx,cy,58 if name=='Saturno' else 49,(time.time() if now is None else now)%period/period,light)
    return True

def halo(g,cx,cy,r,tone,light):
    """Alone del colore del riquadro: va disegnato nel fondo, non a ogni fotogramma."""
    glow=cairo.RadialGradient(cx,cy,0,cx,cy,r)
    v=[c/255 for c in tone]
    glow.add_color_stop_rgba(0,*v,.30*light);glow.add_color_stop_rgba(.65,*v,.14*light);glow.add_color_stop_rgba(1,*v,0)
    g.new_path();g.arc(cx,cy,r,0,math.tau);g.set_source(glow);g.fill()

def draw(g,kind,cx,cy,r,light,speed):
    """Il fotogramma di questo istante; speed in fotogrammi al secondo."""
    now=time.time()
    last,phase=_motion.get(kind,(now,0.0))
    phase=(phase+min(.5,max(0,now-last))*speed)%FRAMES
    _motion[kind]=(now,phase)
    blit(g,kind,cx,cy,r,phase/FRAMES,light)
