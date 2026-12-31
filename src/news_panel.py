"""Riquadro delle ultime notizie ANSA: legge il feed RSS pubblico ogni 10 minuti.

Il feed è per uso personale: il riquadro ne mostra i titoli e apre l'articolo sul sito dell'ANSA."""
import datetime,html,math,re,shutil,subprocess,threading,time,urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
import cairo,gi
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango,PangoCairo
import glass,hud

URL='https://www.ansa.it/sito/ansait_rss.xml'
SITE='https://www.ansa.it/'
WIDTH,HEIGHT=820,240
ROWS,TOP,ROW=5,58,34
EVERY=600                                                  # secondi tra una lettura e l'altra
TURN=8                                                     # secondi di evidenza per ogni titolo
WHITE,SOFT,AQUA,SKY,ACCENT=(246,249,250),(150,184,212),(100,236,255),(135,198,255),(255,96,104)

def parse(data):
    """[(ora di pubblicazione, titolo, indirizzo)] dal più recente. Il feed è un testo esterno: si legge e basta."""
    if len(data)>1_000_000 or b'<!DOCTYPE' in data[:2000]:raise ValueError('feed non accettato')
    items=[]
    for item in ET.fromstring(data).iter('item'):
        title=' '.join(html.unescape(item.findtext('title') or '').split()).strip('+ ')
        link=(item.findtext('link') or '').strip()
        try:when=parsedate_to_datetime(item.findtext('pubDate')).timestamp()
        except (TypeError,ValueError):when=0
        if title and ansa(link):items.append((when,title,link))
    return sorted(items,reverse=True)

def ansa(link):
    u=urlparse(link)
    host=u.hostname or ''
    return u.scheme=='https' and (host=='ansa.it' or host.endswith('.ansa.it'))

class Feed:
    def __init__(self):
        self.items=[];self.updated=0;self.failed=False;self.version=0

    def start(self):
        threading.Thread(target=self.run,daemon=True).start()
        return self

    def run(self):
        while True:
            self.read()
            time.sleep(60 if self.failed else EVERY)

    def read(self):
        try:
            request=urllib.request.Request(URL,headers={'User-Agent':'NetSkyDiver-ORION (lettore RSS personale)'})
            with urllib.request.urlopen(request,timeout=20) as answer:
                items=parse(answer.read(1_000_001))
            if not items:raise ValueError('feed vuoto')
            self.items,self.updated,self.failed=items[:ROWS],time.time(),False
        except Exception as error:
            print('notizie:',error,flush=True)
            self.failed=True
        self.version+=1

    def snapshot(self):
        return {'items':list(self.items),'updated':self.updated,'failed':self.failed}

def highlighted(state,now=None):
    return int((now or time.time())/TURN)%len(state['items']) if state['items'] else -1

def link_at(state,x,y):
    """Indirizzo sotto il puntatore (coordinate del riquadro): un titolo, oppure il sito dall'intestazione."""
    if y<TOP:return SITE
    row=int((y-TOP)//ROW)
    return state['items'][row][2] if 0<=row<len(state['items']) else None

def open_link(link):
    if not ansa(link):return
    command=['xdg-open',link]
    if shutil.which('systemd-run'):command=['systemd-run','--user','--scope','--quiet','--collect',*command]   # il browser non muore con l'HUD
    try:subprocess.Popen(command,start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    except OSError as error:print('notizie:',error,flush=True)

def text(g,x,y,value,size,rgb=WHITE,limit=600,mono=False,align=0):
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('JetBrains Mono Bold' if mono else 'Noto Sans Display Semi-Condensed Bold')
    desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc)
    layout.set_text(value,-1)
    layout.set_width(int(limit*Pango.SCALE));layout.set_ellipsize(Pango.EllipsizeMode.END)
    if align:x-=layout.get_pixel_size()[0]*align
    g.set_source_rgb(*(v/255 for v in rgb));g.move_to(x,y);PangoCairo.show_layout(g,layout)

def draw(window,g,state,c,scale):
    """Fondo conservato; si ridisegna solo quando cambiano i titoli o quello in evidenza."""
    opacity=min(1,c['Opacità']/85)
    key=(scale,opacity,glass.key())
    if getattr(window,'layer_key',None)!=key:
        surface=g.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(WIDTH*scale),math.ceil(HEIGHT*scale))
        b=cairo.Context(surface);b.scale(scale,scale)
        glass.under(b,0,0,WIDTH,HEIGHT)
        b.set_source_surface(hud.frame(WIDTH,HEIGHT),0,0);b.paint_with_alpha(opacity)
        window.layer_key,window.layer=key,surface
    g.save();g.set_source_surface(window.layer,0,0);g.paint();g.restore()
    g.scale(scale,scale)
    text(g,34,19,'ANSA · ULTIME NOTIZIE',21,SKY,400,True)
    if state['updated']:
        stamp=time.strftime('%H:%M',time.localtime(state['updated']))
        text(g,WIDTH-44,23,('non aggiornate dalle ' if state['failed'] else 'aggiornate alle ')+stamp,14,ACCENT if state['failed'] else SOFT,300,align=1)
    if not state['items']:
        text(g,WIDTH/2,112,'notizie non raggiungibili' if state['failed'] else 'carico le notizie…',20,SOFT,500,align=.5)
        return
    today=datetime.date.today()
    lit=highlighted(state)
    for i,(when,title,_) in enumerate(state['items'][:ROWS]):
        y=TOP+i*ROW
        if i==lit:
            p=cairo.LinearGradient(24,0,WIDTH-24,0)
            p.add_color_stop_rgba(0,.39,.92,1,.22);p.add_color_stop_rgba(1,.39,.92,1,.03)
            g.set_source(p);g.rectangle(24,y,WIDTH-48,ROW-3);g.fill()
            g.set_source_rgb(*(v/255 for v in AQUA));g.rectangle(24,y+4,3,ROW-11);g.fill()
        day=datetime.date.fromtimestamp(when)
        text(g,38,y+6,time.strftime('%H:%M' if day==today else '%d/%m',time.localtime(when)),15,AQUA,70,True)
        text(g,108,y+4,title,19,WHITE if i==lit else (214,228,240),WIDTH-140)
