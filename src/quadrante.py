"""Strumento da cruscotto: quadrante 3D (quadranti.png) con lancetta e cifre, in coordinate del riquadro."""
import math
import cairo,gi
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango,PangoCairo
import holo

GREEN,AMBER,RED=(92,255,170),(255,184,70),(255,86,80)

def colour(temp):
    return GREEN if temp is None or temp<65 else AMBER if temp<80 else RED

def angle(temp):
    """Da 20° (in basso a sinistra) a 100° (in basso a destra): 270 gradi di corsa."""
    t=max(20,min(100,temp))
    return math.radians(225-(t-20)/80*270)

def centred(g,cx,y,value,size,rgb,limit):
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('JetBrains Mono Bold');desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc);layout.set_text(value,-1)
    layout.set_width(int(limit*Pango.SCALE));layout.set_ellipsize(Pango.EllipsizeMode.END)
    width,height=layout.get_pixel_size()
    g.set_source_rgb(*(v/255 for v in rgb));g.move_to(cx-width/2,y-height/2);PangoCairo.show_layout(g,layout)

def draw(g,cx,cy,r,index,temp,name,light):
    """index 0 = quadrante CPU, 1 = quadrante GPU."""
    holo.blit(g,'quadranti',cx,cy,r,(index+.5)/2,light)
    u=r/1.01
    rgb=[v/255 for v in colour(temp)]
    g.save()
    if temp is not None:
        a=angle(temp);dx,dy=math.cos(a),-math.sin(a)
        def point(radius,side):return cx+dx*radius*u-dy*side*u,cy+dy*radius*u+dx*side*u
        g.set_line_cap(cairo.LINE_CAP_ROUND)
        g.set_source_rgba(*rgb,.22);g.set_line_width(.11*u)        # alone della lancetta
        g.move_to(*point(.45,0));g.line_to(*point(.74,0));g.stroke()
        g.new_path()
        for p in (point(.42,.045),point(.79,.006),point(.79,-.006),point(.42,-.045)):g.line_to(*p)
        g.close_path();g.set_source_rgb(*rgb);g.fill()
    centred(g,cx,cy+.07*u,'--' if temp is None else f'{temp:.0f}°',.30*u,colour(temp),.78*u)
    centred(g,cx,cy+.60*u,name.upper(),.125*u,(150,200,232),.62*u)
    g.new_path();g.arc(cx,cy,.80*u,math.radians(196),math.radians(262))      # riflesso sul vetro
    g.set_source_rgba(1,1,1,.13);g.set_line_width(.09*u);g.set_line_cap(cairo.LINE_CAP_ROUND);g.stroke()
    g.restore()
