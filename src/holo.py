"""Componenti 3D (processore, memoria, hard disk) animati dentro gli anelli dell'HUD.

I 48 fotogrammi di ciascuno sono resi con Blender (scripts/modelli.py) e conservati nel server grafico:
animarli costa solo una copia."""
import math,os,time,cairo
from system_monitor import model

FRAMES=48
FOLDER=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets','models')
FILES={'cpu':'cpu.png','ram':'ram.png','disk':'disco.png','earth':'terra.png','net':'rete.png','quadranti':'quadranti.png','meteo0':'meteo0.png','meteo1':'meteo1.png','meteo2':'meteo2.png','meteo3':'meteo3.png','meteo4':'meteo4.png','meteo5':'meteo5.png','meteo6':'meteo6.png','meteo7':'meteo7.png','meteo8':'meteo8.png','wifi':'wifi.png'}
if 'Phenom' in model and os.path.exists(os.path.join(FOLDER,'cpu-phenom-ii.png')):
    FILES['cpu']='cpu-phenom-ii.png'                       # il processore vero di questo computer
_strips={}
_motion={}

def area(cx,cy,r):
    return (cx-r-2,cy-r-2,2*r+4,2*r+4)

def strip(kind,target,pixels):
    """La striscia dei fotogrammi ridotta alla misura sullo schermo (con un buon filtro), una volta sola."""
    if kind not in _strips or _strips[kind][0]!=pixels:
        source=cairo.ImageSurface.create_from_png(os.path.join(FOLDER,FILES[kind]))
        size=source.get_height();count=source.get_width()//size
        small=cairo.ImageSurface(cairo.FORMAT_ARGB32,pixels*count,pixels)
        g=cairo.Context(small)
        for i in range(count):
            g.save();g.translate(i*pixels,0);g.rectangle(0,0,pixels,pixels);g.clip();g.scale(pixels/size,pixels/size)
            g.set_source_surface(source,-i*size,0);g.get_source().set_filter(cairo.FILTER_GOOD);g.paint();g.restore()
        kept=target.create_similar(cairo.CONTENT_COLOR_ALPHA,pixels*count,pixels)
        g=cairo.Context(kept);g.set_source_surface(small,0,0);g.paint()
        _strips[kind]=(pixels,kept,count)
    return _strips[kind][1:]

def blit(g,kind,cx,cy,r,turn,light):
    """Copia il fotogramma al punto turn (0…1) del giro, grande 2r."""
    pixels=max(8,round(2*r*g.get_matrix().xx))
    frames,count=strip(kind,g.get_target(),pixels)
    g.save();g.translate(cx-r,cy-r);g.scale(2*r/pixels,2*r/pixels)
    g.rectangle(0,0,pixels,pixels);g.clip()
    g.set_source_surface(frames,-(int(turn*count)%count)*pixels,0);g.paint_with_alpha(min(1,light));g.restore()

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
    if kind.startswith('meteo'):                           # in memoria solo il tempo di adesso
        for other in [k for k in _strips if k.startswith('meteo') and k!=kind]:del _strips[other]
    blit(g,kind,cx,cy,r,phase/FRAMES,light)
