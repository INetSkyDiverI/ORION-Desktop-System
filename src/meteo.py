"""Meteo nel riquadro Desktop System: dati di Open-Meteo, riletti ogni 15 minuti.

La località si sceglie in ~/.config/orion-meteo.json, per esempio {"nome":"Roma","lat":41.89,"lon":12.48}."""
import json,math,os,threading,time,urllib.parse,urllib.request
import cairo,gi
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango,PangoCairo
import holo

URL='https://api.open-meteo.com/v1/forecast'
PLACE={'nome':'Roma','lat':41.89,'lon':12.48}
CONFIG=os.path.expanduser('~/.config/orion-meteo.json')
EVERY=900
SUN,MOON,FAIR_DAY,FAIR_NIGHT,CLOUD,RAIN,STORM,SNOW,FOG=range(9)      # ordine delle icone in meteo.png

def place(path=CONFIG):
    try:
        with open(path,encoding='utf-8') as f:d=json.load(f)
        lat,lon=float(d['lat']),float(d['lon'])
        if abs(lat)<=90 and abs(lon)<=180:return {'nome':str(d['nome'])[:18],'lat':lat,'lon':lon}
    except (OSError,ValueError,KeyError,TypeError):pass
    return dict(PLACE)

def describe(code,day):
    """(icona, descrizione) dal codice del tempo WMO."""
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
    return {'temp':round(float(now['temperature_2m'])),'icon':icon,'words':words,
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

def text(g,x,y,value,size,rgb,limit):
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('Noto Sans Display Semi-Condensed Bold');desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc);layout.set_text(value,-1)
    layout.set_width(limit*Pango.SCALE);layout.set_ellipsize(Pango.EllipsizeMode.END)
    g.set_source_rgb(*(v/255 for v in rgb));g.move_to(x,y);PangoCairo.show_layout(g,layout)

def draw(g,light):
    """A destra, dentro il riquadro 820×154."""
    if feed is None:return
    mint,sky,white,soft=(140,238,191),(135,198,255),(246,249,250),(150,184,212)
    g.set_source_rgba(.86,.95,1,.4);g.set_line_width(1);g.move_to(598,24);g.line_to(598,129);g.stroke()
    text(g,614,20,feed.where['nome'].upper(),18,sky,180)
    d=feed.data
    if d is None:
        text(g,614,70,'meteo non disponibile' if feed.failed else 'carico il meteo…',15,soft,190)
        return
    text(g,702,45,f"{d['temp']}°",40,white,100)
    text(g,614,113,f"{d['words']}  ·  {d['min']}° / {d['max']}°",15,mint if not feed.failed else soft,192)

def animate(g,light):
    """L'icona del tempo in movimento: un giro di 24 fotogrammi in 3 secondi."""
    if feed is not None and feed.data is not None:
        holo.draw(g,f"meteo{feed.data['icon']}",652,78,38,light,16)
