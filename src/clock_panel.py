"""Orologio orbitale dell'HUD: la Terra che gira, satellite dei secondi e rotta del giorno."""
import math,random,time,datetime,cairo,gi
import holo
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango,PangoCairo
from orion_type import write
from calendar_manager import aggiorna

CX,CY,R=88,102,51
DIAL_AREA=(CX-R-7,CY-R-7,2*R+14,2*R+14)                    # l'unica parte animata tra un secondo e l'altro
BLUE=(135,197,255)                                         # il pianeta olografico
AQUA,LILAC,GOLD,ICE,SKY,WHITE=(100,236,255),(207,174,255),(255,215,132),(185,209,229),(135,198,255),(246,249,250)
_rnd=random.Random(2027)
STARS=[(_rnd.uniform(14,466),_rnd.uniform(14,160),_rnd.uniform(.5,1.3),_rnd.uniform(0,math.tau)) for _ in range(34)]

def rgba(g,rgb,a=1):
    g.set_source_rgba(rgb[0]/255,rgb[1]/255,rgb[2]/255,max(0,min(1,a)))

def mix(a,b,t):
    return tuple(a[i]+(b[i]-a[i])*t for i in range(3))

def dot(g,x,y,r,rgb,a=1):
    g.new_path();g.arc(x,y,r,0,math.tau);rgba(g,rgb,a);g.fill()

def glow(g,x,y,r,rgb,a):
    p=cairo.RadialGradient(x,y,0,x,y,r)
    v=[c/255 for c in rgb]
    p.add_color_stop_rgba(0,*v,a);p.add_color_stop_rgba(.45,*v,a*.35);p.add_color_stop_rgba(1,*v,0)
    g.set_source(p);g.new_path();g.arc(x,y,r,0,math.tau);g.fill()

def small(g,x,y,value,size,rgb,limit=300,align=0):
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('JetBrains Mono Bold' if size<=13 else 'Noto Sans Display Semi-Condensed Bold')
    desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc)
    layout.set_text(value,-1)
    layout.set_width(int(limit*Pango.SCALE));layout.set_ellipsize(Pango.EllipsizeMode.END)
    if align:x-=layout.get_pixel_size()[0]*align
    rgba(g,rgb);g.move_to(x,y);PangoCairo.show_layout(g,layout)

def neon(g,cx,y,value,height,spacing,tone,light):
    """Cifre con alone: due passate larghe e tenui, poi il tratto pieno con l'anima chiara."""
    for weight,a in ((5.4,.07),(3.6,.16)):
        write(g,cx,y,value,height,spacing,tone,weight,a*light)
    write(g,cx,y,value,height,spacing,tone,2.0,light)
    write(g,cx,y,value,height,spacing,WHITE,.7,.8*light)

def dial(g,t,now,light):
    seconds=t%60
    glow(g,CX,CY,R+6,(40,120,190),.20)
    dot(g,CX,CY,R-1,(3,10,26),.62)
    for i in range(60):                                    # ghiera dei secondi
        a=i*math.tau/60-math.pi/2
        lit=i<=int(seconds);long=i%5==0
        tone=mix(AQUA,LILAC,i/59)
        g.move_to(CX+math.cos(a)*(R-(7 if long else 4.5)),CY+math.sin(a)*(R-(7 if long else 4.5)))
        g.line_to(CX+math.cos(a)*R,CY+math.sin(a)*R)
        rgba(g,tone if lit else ICE,(1 if lit else .22)*light);g.set_line_width(2 if long else 1.4);g.stroke()
    g.set_dash([1.5,4]);g.new_path();g.arc(CX,CY,39,0,math.tau);rgba(g,SKY,.34*light);g.set_line_width(1);g.stroke();g.set_dash([])

_face={}

def surface(g,width,height,scale):
    """Superficie dello stesso tipo della finestra: resta nel server grafico, copiarla costa poco."""
    s=g.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(width*scale),math.ceil(height*scale))
    cr=cairo.Context(s);cr.scale(scale,scale)
    return s,cr

def globe(g,t,light):
    """La Terra, un giro ogni 18 secondi, con un filo di luce d'atmosfera."""
    holo.blit(g,'earth',CX,CY,36,t/18%1,light)

def satellite(g,t,light):
    s=t%60/60*math.tau-math.pi/2                           # satellite dei secondi con la scia
    for i in range(8):
        g.new_path();g.arc(CX,CY,39,s-(i+1)*.17,s-i*.17)
        rgba(g,AQUA,.75*(1-i/8)**1.7*light);g.set_line_width(3.2*(1-i/10));g.stroke()
    sx,sy=CX+math.cos(s)*39,CY+math.sin(s)*39
    glow(g,sx,sy,11,AQUA,.9*light);dot(g,sx,sy,2.6,WHITE,light)

def draw(g,c,t=None):
    t=time.time() if t is None else t
    light=min(1,c['Luce']/100+.1)
    scale=g.get_matrix().xx
    key=(int(t),scale,light)
    if _face.get('key')!=key:
        s,cr=surface(g,480,174,scale)
        face(cr,float(int(t)),light)
        glow(cr,CX,CY,45,(70,150,255),.34*light)
        _face.update(key=key,surface=s)
    g.save();g.identity_matrix();g.set_source_surface(_face['surface'],0,0);g.paint();g.restore()
    globe(g,t,light)
    satellite(g,t,light)

def face(g,t,light):
    """Stelle, ghiera, cifre, rotta del giorno e data: cambiano una volta al secondo."""
    now=datetime.datetime.fromtimestamp(t)
    for x,y,r,phase in STARS:                              # cielo stellato che pulsa piano
        a=.16+.34*(.5+.5*math.sin(t*.9+phase))
        dot(g,x,y,r,WHITE,a)
        if r>1.2:
            g.move_to(x-3.5,y);g.line_to(x+3.5,y);g.move_to(x,y-3.5);g.line_to(x,y+3.5)
            rgba(g,WHITE,a*.5);g.set_line_width(.6);g.stroke()
    dial(g,t,now,light)
    neon(g,271,50,now.strftime('%H:%M') if now.second%2==0 else now.strftime('%H %M'),50,6,AQUA,light)
    neon(g,421,70,now.strftime('%S'),28,6,LILAC,light)
    passed=(now.hour*3600+now.minute*60+now.second)/86400
    small(g,446,23,f'GIORNO {int(passed*100)}%',13,SKY,140,align=1)
    # rotta del giorno: una cometa da mezzanotte a mezzanotte
    x0,x1,y=160,445,117
    x=x0+(x1-x0)*passed
    g.move_to(x0,y);g.line_to(x1,y);rgba(g,ICE,.22);g.set_line_width(2);g.stroke()
    for i in range(25):
        a=x0+(x1-x0)*i/24
        g.move_to(a,y-(4 if i%6==0 else 2));g.line_to(a,y+(4 if i%6==0 else 2))
        rgba(g,ICE,.55 if i%6==0 else .28);g.set_line_width(1);g.stroke()
    p=cairo.LinearGradient(x0,0,max(x,x0+1),0)
    p.add_color_stop_rgba(0,LILAC[0]/255,LILAC[1]/255,LILAC[2]/255,.05)
    p.add_color_stop_rgba(1,AQUA[0]/255,AQUA[1]/255,AQUA[2]/255,light)
    g.move_to(x0,y);g.line_to(x,y);g.set_source(p);g.set_line_width(3);g.set_line_cap(cairo.LINE_CAP_ROUND);g.stroke()
    glow(g,x,y,10,AQUA,.9*light);dot(g,x,y,2.6,WHITE,light)
    small(g,160,129,f'{aggiorna.DAYS[now.weekday()]} {now.day} {aggiorna.MONTHS[now.month-1]} {now.year}',20,GOLD,290)
