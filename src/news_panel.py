"""Riquadro delle notizie: ANSA, cronaca di Latina e attacchi informatici, dai feed RSS pubblici, ogni 10 minuti.

Solo titoli, per uso personale: un clic apre l'articolo sul sito di chi l'ha pubblicato."""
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
LATINA='https://www.latinacorriere.it/feed/'              # di questo si tengono solo gli articoli di cronaca
SECURITY=('https://www.cybersecurity360.it/feed/','https://www.securityinfo.it/feed/')
ADVICE='https://www.acn.gov.it/portale/feedrss/-/journal/rss/20119/723192'   # bollettini dell'agenzia nazionale (CSIRT)
HOSTS=('ansa.it','latinacorriere.it','cybersecurity360.it','securityinfo.it','acn.gov.it')
ATTACK=re.compile(r'attacc|hacker|ransomware|malware|phishing|smishing|violazion|breach|esfiltr|rubat|furto di dati|'
                  r'cybercrim|truff|ddos|zero.?day|exploit|backdoor|botnet|spyware|trojan|sfruttat',re.I)
WIDTH,HEIGHT=820,240
NEWS,LOCAL,ALERTS=2,2,2
ROWS,TOP,ROW=NEWS+LOCAL+ALERTS,55,29
EVERY=600                                                  # secondi tra una lettura e l'altra
TURN=8                                                     # secondi di evidenza per ogni titolo
WHITE,SOFT,AQUA,SKY,ACCENT=(246,249,250),(150,184,212),(100,236,255),(135,198,255),(255,96,104)
AMBER=(255,184,92)
GREEN=(112,240,160)

def parse(data,accept=None,category=None):
    """[(ora di pubblicazione, titolo, indirizzo)] dal più recente. Il feed è un testo esterno: si legge e basta."""
    if len(data)>1_000_000 or b'<!DOCTYPE' in data[:2000]:raise ValueError('feed non accettato')
    items=[]
    for item in ET.fromstring(data).iter('item'):
        title=' '.join(html.unescape(item.findtext('title') or '').split()).strip('+ ')
        link=(item.findtext('link') or '').strip()
        try:when=parsedate_to_datetime(item.findtext('pubDate')).timestamp()
        except (TypeError,ValueError):when=0
        if category and category not in [(c.text or '').strip() for c in item.findall('category')]:continue
        if title and (accept or ansa)(link):items.append((when,title,link))
    return sorted(items,reverse=True)

def ansa(link):
    return trusted(link,('ansa.it',))

def local(link):
    return trusted(link,('latinacorriere.it',))

def trusted(link,hosts=HOSTS):
    u=urlparse(link)
    host=u.hostname or ''
    return u.scheme=='https' and any(host==h or host.endswith('.'+h) for h in hosts)

def alerts(attacks,advice):
    """Prima le notizie di attacchi, dalla più recente; se non bastano, i bollettini dell'agenzia."""
    chosen=sorted((i for i in attacks if ATTACK.search(i[1])),reverse=True)[:ALERTS]
    chosen+=sorted(advice,reverse=True)[:ALERTS-len(chosen)]
    return sorted(chosen,reverse=True)

class Feed:
    def __init__(self):
        self.items=[];self.updated=0;self.failed=False;self.version=0
        self.got={}                                        # ultima lettura riuscita di ogni fonte

    def start(self):
        threading.Thread(target=self.run,daemon=True).start()
        return self

    def run(self):
        while True:
            self.read()
            time.sleep(60 if self.failed else EVERY)

    def fetch(self,url):
        try:
            request=urllib.request.Request(url,headers={'User-Agent':'NetSkyDiver-ORION (lettore RSS personale)'})
            with urllib.request.urlopen(request,timeout=20) as answer:
                items=parse(answer.read(1_000_001),trusted,'Cronaca' if url==LATINA else None)
            if not items:raise ValueError('feed vuoto')
            self.got[url]=items
            return True
        except Exception as error:
            print('notizie:',urlparse(url).hostname,error,flush=True)
            return False

    def read(self):
        ok={url:self.fetch(url) for url in (URL,LATINA,ADVICE,*SECURITY)}
        news=[i for i in self.got.get(URL,[]) if ansa(i[2])][:NEWS]
        security=alerts([i for url in SECURITY for i in self.got.get(url,[])],self.got.get(ADVICE,[]))
        town=[i for i in self.got.get(LATINA,[]) if local(i[2])][:LOCAL]
        self.items=news+town+security
        self.failed=not ok[URL] or not ok[LATINA] or not any(ok[u] for u in (ADVICE,*SECURITY))
        if self.items and not self.failed:self.updated=time.time()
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
    if not trusted(link):return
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

def rounded(g,x,y,w,h,r):
    g.new_path()
    for cx,cy,start in ((x+w-r,y+r,-1),(x+w-r,y+h-r,0),(x+r,y+h-r,1),(x+r,y+r,2)):
        g.arc(cx,cy,r,start*math.pi/2,(start+1)*math.pi/2)
    g.close_path()

def chip(g,x,y,label,colour):
    rgb=[v/255 for v in colour]
    rounded(g,x,y,76,21,10);g.set_source_rgba(*rgb,.13);g.fill_preserve()
    g.set_source_rgba(*rgb,.55);g.set_line_width(1);g.stroke()
    g.arc(x+13,y+10.5,3.5,0,math.tau);g.set_source_rgb(*rgb);g.fill()
    text(g,x+22,y+2,label,12,colour,54,True)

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
    text(g,34,17,'NOTIZIE',21,SKY,120,True)
    chip(g,140,19,'ITALIA',AQUA)
    chip(g,226,19,'LATINA',GREEN)
    chip(g,312,19,'HACKER',AMBER)
    line=cairo.LinearGradient(30,0,WIDTH-30,0)
    for at,a in ((0,.0),(.08,.55),(.92,.20),(1,0)):line.add_color_stop_rgba(at,.53,.78,1,a)
    g.set_source(line);g.rectangle(30,49,WIDTH-60,1);g.fill()
    if state['updated']:
        stamp=time.strftime('%H:%M',time.localtime(state['updated']))
        text(g,WIDTH-44,23,('non aggiornate dalle ' if state['failed'] else 'aggiornate alle ')+stamp,14,ACCENT if state['failed'] else SOFT,300,align=1)
    if not state['items']:
        text(g,WIDTH/2,112,'notizie non raggiungibili' if state['failed'] else 'carico le notizie…',20,SOFT,500,align=.5)
        return
    today=datetime.date.today()
    lit=highlighted(state)
    for i,(when,title,link) in enumerate(state['items'][:ROWS]):
        y=TOP+i*ROW
        hack=not ansa(link) or bool(ATTACK.search(title))      # in verde Latina, in ambra gli attacchi e gli avvisi
        colour=GREEN if local(link) else AMBER if hack else AQUA
        rgb=[v/255 for v in colour]
        if i and i!=lit and i-1!=lit:
            g.set_source_rgba(.62,.75,.90,.11);g.rectangle(112,y,WIDTH-146,1);g.fill()
        if i==lit:
            p=cairo.LinearGradient(24,0,WIDTH-24,0)
            p.add_color_stop_rgba(0,*rgb,.30);p.add_color_stop_rgba(.6,*rgb,.09);p.add_color_stop_rgba(1,*rgb,.03)
            rounded(g,24,y+1,WIDTH-48,ROW-2,8);g.set_source(p);g.fill_preserve()
            g.set_source_rgba(*rgb,.55);g.set_line_width(1);g.stroke()
        rounded(g,32,y+4,66,ROW-8,6)                          # targhetta dell'ora
        g.set_source_rgba(*rgb,.85 if i==lit else .14);g.fill_preserve()
        g.set_source_rgba(*rgb,.45);g.set_line_width(1);g.stroke()
        day=datetime.date.fromtimestamp(when)
        text(g,65,y+5.5,time.strftime('%H:%M' if day==today else '%d/%m',time.localtime(when)),13,
             (8,20,34) if i==lit else colour,62,True,align=.5)
        text(g,112,y+3,title,17,WHITE if i==lit else (214,228,240),WIDTH-158)
        if i==lit:
            g.new_path();g.move_to(WIDTH-40,y+9);g.line_to(WIDTH-33,y+ROW/2);g.line_to(WIDTH-40,y+ROW-9)
            g.set_source_rgb(*rgb);g.set_line_width(2.4);g.stroke()
