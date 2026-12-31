"""Vetro smerigliato: dietro ogni riquadro si vede, sfocato, lo sfondo che gli sta sotto."""
import glob,os
from functools import lru_cache
import cairo
from PIL import Image,ImageEnhance,ImageFilter
if not hasattr(Image,'Resampling'):Image.Resampling=Image                 # Pillow < 9.1 (Slackware 15)

FOLDER=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets','graphics')
view={'sources':[],'origin':(0,0)}                         # sfondi (file, x, y) e posizione della finestra

@lru_cache(maxsize=2)
def blurred(path,mtime):
    """Sfondo sfocato a un quarto di risoluzione: dopo la sfocatura non si perde nulla."""
    with Image.open(path) as source:
        size=source.size
        small=source.convert('RGB').resize((size[0]//4,size[1]//4),Image.Resampling.BILINEAR)
    soft=small.filter(ImageFilter.GaussianBlur(4))
    soft=ImageEnhance.Color(ImageEnhance.Brightness(soft).enhance(1.12)).enhance(1.25)
    data=bytearray(soft.convert('RGBA').tobytes('raw','BGRA'))
    surface=cairo.ImageSurface.create_for_data(data,cairo.FORMAT_ARGB32,soft.width,soft.height,soft.width*4)
    return surface,data,(size[0]/soft.width,size[1]/soft.height)

def newest(width,height):
    """Lo sfondo ORION più recente di quella misura: è quello sul desktop."""
    found=[p for slot in ('first','second') for p in glob.glob(os.path.join(FOLDER,f'{slot}-{width}x{height}.jpg'))]
    return max(found,key=os.path.getmtime,default=None)

def update(monitors,canvas,active):
    ox,oy,width,height=canvas
    sources=[]
    if active:
        whole=newest(width,height)
        if whole:sources=[(whole,ox,oy)]
        else:sources=[(p,m.x,m.y) for m in monitors if (p:=newest(m.width,m.height))]
    view['sources']=sources
    stamp()

def stamp():
    view['stamps']=tuple((p,x,y,os.path.getmtime(p) if os.path.exists(p) else 0) for p,x,y in view['sources'])

def key():
    """Cambia quando cambiano sfondo o posizione: serve a chi conserva il disegno."""
    return (view['origin'],view.get('stamps',()))

def show(path,x=0,y=0):
    view['sources']=[(path,x,y)]
    stamp()

def under(g,x,y,w,h):
    """Disegna lo sfondo sfocato nella sagoma ottagonale del riquadro."""
    if not view['sources']:return
    wx,wy=view['origin']
    g.save()
    g.new_path()
    for px,py in ((4,35),(35,4),(w-24,4),(w-4,24),(w-4,h-35),(w-35,h-4),(23,h-4),(4,h-23)):
        g.line_to(x+px,y+py)
    g.close_path();g.clip()
    g.identity_matrix()                                    # da qui le misure sono pixel dello schermo
    for path,sx,sy in view['sources']:
        try:surface,_,scale=blurred(path,os.path.getmtime(path))
        except OSError:continue
        g.save();g.translate(sx-wx,sy-wy);g.scale(*scale)
        g.set_source_surface(surface,0,0)
        g.get_source().set_filter(cairo.FILTER_BILINEAR);g.get_source().set_extend(cairo.EXTEND_PAD)
        g.rectangle(0,0,surface.get_width(),surface.get_height());g.fill();g.restore()
    g.restore()
