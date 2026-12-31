"""Orologio orbitale dell'HUD: globo olografico, satellite dei secondi e rotta del giorno."""
import math,random,time,datetime,cairo,gi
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

# continenti in breve: contorni (longitudine, latitudine) trasformati in punti luminosi
LANDS=[[(float(a),float(b)) for a,b in (q.split(',') for q in p.split())] for p in (
 '-168,66 -156,71 -125,70 -95,69 -82,73 -62,60 -55,52 -67,45 -76,35 -81,25 -90,29 -97,26 -97,17 -83,9 -105,20 -115,30 -124,40 -130,55 -150,60 -165,55',
 '-78,9 -60,11 -50,0 -35,-6 -39,-15 -48,-26 -58,-36 -65,-43 -69,-53 -75,-48 -71,-33 -71,-18 -81,-5',
 '-55,60 -42,60 -20,70 -18,80 -35,83 -60,81 -70,77',
 '-17,15 -16,28 -6,36 10,37 20,31 32,31 35,27 43,12 51,11 40,-4 40,-15 33,-28 20,-35 12,-18 9,4 -8,4',
 '-10,36 -9,44 -2,48 -5,50 -5,58 6,59 5,62 15,69 28,71 45,68 70,73 105,77 140,73 180,68 180,65 162,60 156,51 142,54 135,43 126,35 122,30 108,21 106,9 99,8 98,16 90,22 80,8 73,20 66,25 57,25 52,30 48,30 57,19 45,13 35,28 36,36 27,37 23,40 18,40 14,45 8,44 0,40',
 '113,-22 122,-17 131,-12 137,-12 142,-11 146,-19 153,-27 150,-37 140,-38 131,-31 115,-34',
 '130,32 141,36 142,45 140,42 132,35', '-6,50 2,52 -2,58 -6,57', '95,5 106,-6 119,-9 118,5 105,2', '130,-1 150,-6 147,-10 134,-3',
 '44,-12 50,-15 46,-25')]

def on_land(lon,lat):
    inside=False
    for poly in LANDS:
        for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1]):
            if (y1>lat)!=(y2>lat) and lon<x1+(x2-x1)*(lat-y1)/(y2-y1):inside=not inside
    return inside

POINTS=[]                                                  # (sin, cos) della latitudine e longitudine in radianti
for lat in range(-56,81,6):
    step=6/max(.25,math.cos(math.radians(lat)))
    for i in range(int(360/step)):
        lon=-180+i*step
        if on_land(lon,lat):POINTS.append((math.sin(math.radians(lat)),math.cos(math.radians(lat)),math.radians(lon)))

TILT=math.radians(20)

def project(sl,cl,lon,r):
    x,y,z=cl*math.sin(lon),sl,cl*math.cos(lon)
    y,z=y*math.cos(TILT)-z*math.sin(TILT),y*math.sin(TILT)+z*math.cos(TILT)
    return CX+x*r,CY-y*r,z

def hologram(g,t,light):
    """Globo olografico che gira: un giro ogni 18 secondi."""
    r=29
    spin=t*math.tau/18
    flicker=.92+.08*math.sin(t*13)*math.sin(t*3.1)
    a=light*flicker
    glow(g,CX,CY,r+9,(130,200,255),.55*a)
    p=cairo.RadialGradient(CX-r*.35,CY-r*.4,1,CX,CY,r)    # oceano azzurro chiaro
    for stop,c,o in ((0,(190,230,255),.80),(.55,(80,165,245),.62),(1,(45,115,215),.55)):
        p.add_color_stop_rgba(stop,*(v/255 for v in c),o*a)
    g.new_path();g.arc(CX,CY,r,0,math.tau);g.set_source(p);g.fill()
    curves=[[project(math.sin(q),math.cos(q),spin+k*math.pi/6+half,r) for q in (-math.pi/2+i*math.pi/12 for i in range(13))]
            for k in range(6) for half in (0,math.pi)]     # meridiani
    for deg in (-45,0,45):                                 # paralleli
        sl,cl=math.sin(math.radians(deg)),math.cos(math.radians(deg))
        curves.append([project(sl,cl,i*math.tau/24,r) for i in range(25)])
    g.set_line_width(.6)
    for front,alpha in ((False,.16),(True,.50)):           # due soli tratti: molto più leggero
        g.new_path()
        for curve in curves:
            for (x0,y0,_),(x1,y1,z) in zip(curve,curve[1:]):
                if (z>0)==front:g.move_to(x0,y0);g.line_to(x1,y1)
        rgba(g,BLUE,alpha*a);g.stroke()
    levels=[[],[],[],[],[]]                                # punti raggruppati per luminosità
    for sl,cl,lon in POINTS:                               # terre emerse: davanti accese, dietro trasparenti
        x,y,z=project(sl,cl,lon+spin,r)
        levels[1+min(3,int(z*4)) if z>0 else 0].append((x,y,z))
    for n,points in enumerate(levels):
        z=max(0,(n-.5)/4)
        size=.75+.55*z
        for x,y,_ in points:g.rectangle(x-size/2,y-size/2,size,size)
        rgba(g,mix((205,235,255),WHITE,z),(.65+.35*z if n else .22)*a);g.fill()
    g.new_path();g.arc(CX,CY,r+.5,0,math.tau);rgba(g,BLUE,.55*a);g.set_line_width(.8);g.stroke()
    g.save();g.new_path();g.arc(CX,CY,r+1,0,math.tau);g.clip()    # righe di scansione da ologramma
    y=CY-r
    while y<CY+r:
        g.rectangle(CX-r-1,y+(t*5)%3,2*r+2,.8);y+=3
    rgba(g,(6,30,62),.14);g.fill()
    band=CY-r+((t*.32)%1)*2*r
    p=cairo.LinearGradient(0,band-5,0,band+5)
    p.add_color_stop_rgba(0,.72,.88,1,0);p.add_color_stop_rgba(.5,.72,.88,1,.30*a);p.add_color_stop_rgba(1,.72,.88,1,0)
    g.set_source(p);g.rectangle(CX-r-1,band-5,2*r+2,10);g.fill()
    g.restore()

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

FRAMES=90                                                  # un giro in 18 secondi, 5 fotogrammi al secondo
_frames={}
_face={}

def surface(g,width,height,scale):
    """Superficie dello stesso tipo della finestra: resta nel server grafico, copiarla costa poco."""
    s=g.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(width*scale),math.ceil(height*scale))
    cr=cairo.Context(s);cr.scale(scale,scale)
    return s,cr

def stamp(g,s,x,y,scale):
    g.save();g.translate(x,y);g.scale(1/scale,1/scale);g.set_source_surface(s,0,0);g.paint();g.restore()

def globe(g,t,light,scale):
    """Il fotogramma del globo per questo istante, calcolato solo la prima volta."""
    index=int(t/18*FRAMES)%FRAMES
    key=(round(scale,3),round(light,2))
    if _frames.get('key')!=key:_frames.clear();_frames['key']=key
    half=29+10
    if index not in _frames:
        s,cr=surface(g,2*half,2*half,scale)
        cr.translate(half-CX,half-CY)
        hologram(cr,index*18/FRAMES,light)
        _frames[index]=s
    stamp(g,_frames[index],CX-half,CY-half,scale)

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
        _face.update(key=key,surface=s)
    g.save();g.identity_matrix();g.set_source_surface(_face['surface'],0,0);g.paint();g.restore()
    globe(g,t,light,scale)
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
