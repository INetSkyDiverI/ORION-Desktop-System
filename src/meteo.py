"""Meteo nel riquadro Desktop System: dati di Open-Meteo, riletti ogni 15 minuti.

La località si sceglie in ~/.config/orion-meteo.json, per esempio {"nome":"Roma","lat":41.89,"lon":12.48}."""
import json,math,os,threading,time,urllib.parse,urllib.request
import cairo,gi
gi.require_version('Gdk','3.0')
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Gdk,GdkPixbuf,Pango,PangoCairo

URL='https://api.open-meteo.com/v1/forecast'
PLACE={'nome':'Roma','lat':41.89,'lon':12.48}
CONFIG=os.path.expanduser('~/.config/orion-meteo.json')
EVERY=900
SUN,MOON,FAIR_DAY,FAIR_NIGHT,CLOUD,RAIN,STORM,SNOW,FOG=range(9)      # tipi di tempo

def place(path=CONFIG):
    try:
        with open(path,encoding='utf-8') as f:d=json.load(f)
        lat,lon=float(d['lat']),float(d['lon'])
        if abs(lat)<=90 and abs(lon)<=180:return {'nome':str(d['nome'])[:18],'lat':lat,'lon':lon}
    except (OSError,ValueError,KeyError,TypeError):pass
    return dict(PLACE)

def describe(code,day):
    """(tipo, descrizione) dal codice del tempo WMO."""
    if code in (0,1):return (SUN if day else MOON),('Sereno' if code==0 else 'Quasi sereno')
    if code==2:return (FAIR_DAY if day else FAIR_NIGHT),'Poco nuvoloso'
    if code==3:return CLOUD,'Coperto'
    if code in (45,48):return FOG,'Nebbia'
    if code in (51,53,55,56,57):return RAIN,'Pioviggine'
    if code in (61,63,65,66,67):return RAIN,{61:'Pioggia leggera',63:'Pioggia',65:'Pioggia forte'}.get(code,'Pioggia gelata')
    if code in (71,73,75,77,85,86):return SNOW,'Neve'
    if code in (80,81,82):return RAIN,'Rovesci'
    if code in (95,96,99):return STORM,'Temporale'
    return CLOUD,'Variabile'

def parse(data):
    if len(data)>100_000:raise ValueError('risposta troppo grande')
    d=json.loads(data);now=d['current'];day=d['daily']
    icon,words=describe(int(now['weather_code']),bool(now['is_day']))
    return {'temp':round(float(now['temperature_2m'])),'icon':icon,'words':words,'day':bool(now['is_day']),
            'min':round(float(day['temperature_2m_min'][0])),'max':round(float(day['temperature_2m_max'][0]))}

class Feed:
    def __init__(self):
        self.where=place();self.data=None;self.failed=False;self.version=0

    def start(self):
        threading.Thread(target=self.run,daemon=True).start()
        return self

    def run(self):
        while True:
            self.read()
            time.sleep(120 if self.failed else EVERY)

    def read(self):
        query=urllib.parse.urlencode({'latitude':self.where['lat'],'longitude':self.where['lon'],
            'current':'temperature_2m,weather_code,is_day','daily':'temperature_2m_max,temperature_2m_min',
            'timezone':'auto','forecast_days':1})
        try:
            request=urllib.request.Request(URL+'?'+query,headers={'User-Agent':'NetSkyDiver-ORION'})
            with urllib.request.urlopen(request,timeout=20) as answer:
                self.data,self.failed=parse(answer.read(100_001)),False
        except Exception as error:
            print('meteo:',error,flush=True)
            self.failed=True
        self.version+=1

feed=None

def start():
    global feed
    feed=Feed().start()
    return feed

SKIES=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets','models')
NAMES={SUN:'sereno',MOON:'sereno',FAIR_DAY:'variabile',FAIR_NIGHT:'variabile',CLOUD:'coperto',RAIN:'pioggia',STORM:'temporale',SNOW:'neve',FOG:'nebbia'}
FRAMES,STEP=72,.15                                         # 72 fotogrammi, uno ogni 150 millisecondi
BOX=(602,20,194,116)                                       # la finestra sul cielo, nel riquadro 820×154
AREA=(601,19,196,118)                                      # la zona da ridisegnare
_sky=[None,None]                                           # (nome, grandezza), striscia: in memoria solo il cielo di adesso
_over=[None,None]

def scene(d):return NAMES[d['icon']]+('' if d['day'] else '-n')

def strip(g,name,width,height):
    key=(name,width,height)
    if _sky[0]!=key:
        pixbuf=GdkPixbuf.Pixbuf.new_from_file(os.path.join(SKIES,f'cielo-{name}.jpg'))
        pixbuf=pixbuf.scale_simple(width*FRAMES,height,GdkPixbuf.InterpType.BILINEAR)
        surface=g.get_target().create_similar(cairo.CONTENT_COLOR,width*FRAMES,height)
        c=cairo.Context(surface);Gdk.cairo_set_source_pixbuf(c,pixbuf,0,0);c.paint()
        _sky[0],_sky[1]=key,surface
    return _sky[1]

def octagon(g,x,y,w,h,inset=0):
    """La sagoma dei riquadri dell'HUD: angoli tagliati, di più in alto a sinistra e in basso a destra."""
    points=((0,18),(18,0),(w-12,0),(w,12),(w,h-18),(w-18,h),(12,h),(0,h-12))
    k=.414
    move=((1,k),(k,1),(-k,1),(-1,k),(-1,-k),(-k,-1),(k,-1),(1,-k))
    g.new_path()
    for (px,py),(mx,my) in zip(points,move):g.line_to(x+px+mx*inset,y+py+my*inset)
    g.close_path()
    return points

def frame_lines(c,w,h):
    """Alone, doppia linea e punti sugli spigoli, come le cornici degli altri riquadri."""
    for width,rgba in ((5,(.55,.80,1,.16)),(1.5,(.90,.96,1,.95))):
        octagon(c,0,0,w,h,1.2);c.set_line_width(width);c.set_source_rgba(*rgba);c.stroke()
    octagon(c,0,0,w,h,5);c.set_line_width(.8);c.set_source_rgba(.80,.91,1,.42);c.stroke()
    for px,py in ((w*.34,1.2),(w-1.2,h*.56),(w*.62,h-1.2),(1.2,h*.40)):
        c.new_path();c.arc(px,py,1.9,0,math.tau);c.set_source_rgb(.95,.98,1);c.fill()

def every():
    """Ogni quanti battiti cambia il cielo: pioggia e neve a ogni battito, i cieli calmi la metà."""
    return 1 if feed is not None and feed.data and feed.data['icon'] in (RAIN,STORM,SNOW) else 2

def text(g,x,y,value,size,rgb=(255,255,255),limit=170,right=False):
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('Noto Sans Display Semi-Condensed Bold');desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc);layout.set_text(value,-1)
    layout.set_width(int(limit*Pango.SCALE));layout.set_ellipsize(Pango.EllipsizeMode.END)
    if right:x-=layout.get_pixel_size()[0]
    for dx,dy,colour,alpha in ((1,1.4,(0,6,18),.75),(0,0,rgb,1)):      # ombra: si legge su ogni cielo
        g.set_source_rgba(*(v/255 for v in colour),alpha);g.move_to(x+dx,y+dy);PangoCairo.show_layout(g,layout)

def writing(g):
    """Scritte, ombra in basso, bordo e riflesso: si rifanno solo quando cambiano i dati."""
    scale=g.get_matrix().xx
    x,y,w,h=BOX;d=feed.data
    key=(feed.version,scale)
    if _over[0]!=key:
        surface=g.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(w*scale),math.ceil(h*scale))
        c=cairo.Context(surface);c.scale(scale,scale)
        octagon(c,0,0,w,h);c.clip()
        shade=cairo.LinearGradient(0,h*.45,0,h)
        shade.add_color_stop_rgba(0,0,.02,.07,0);shade.add_color_stop_rgba(1,0,.02,.07,.62)
        c.set_source(shade);c.paint()
        text(c,15,8,feed.where['nome'].upper(),13,limit=150)
        if d:
            text(c,14,h-45,f"{d['temp']}°",31)
            text(c,w-13,h-40,d['words'],13,limit=115,right=True)
            text(c,w-15,h-23,f"{d['min']}° / {d['max']}°",12,(196,230,255),right=True)
        else:text(c,15,h-28,'meteo non disponibile' if feed.failed else 'carico il meteo…',13)
        c.reset_clip()
        shine=cairo.LinearGradient(0,0,w*.5,h)
        shine.add_color_stop_rgba(0,1,1,1,.13);shine.add_color_stop_rgba(.45,1,1,1,0)
        octagon(c,0,0,w,h);c.set_source(shine);c.fill()
        frame_lines(c,w,h)
        _over[0],_over[1]=key,surface
    return _over[1]

def animate(g,light):
    """Il cielo in movimento con sopra località e temperatura."""
    if feed is None:return
    scale=g.get_matrix().xx
    x,y,w,h=BOX
    over=writing(g)
    if feed.data:
        width,height=max(8,round(w*scale)),max(8,round(h*scale))
        frames=strip(g,scene(feed.data),width,height)
        g.save();octagon(g,x,y,w,h,1.2);g.clip()
        g.translate(x,y);g.scale(w/width,h/height)
        g.set_source_surface(frames,-(int(time.time()/(STEP*every()))%FRAMES)*width,0);g.paint();g.restore()
    g.save();g.translate(x,y);g.scale(1/scale,1/scale);g.set_source_surface(over,0,0);g.paint();g.restore()
