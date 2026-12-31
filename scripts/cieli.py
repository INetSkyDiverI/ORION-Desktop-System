"""Genera i cieli animati del meteo: python cieli.py <cartella> [prova]  (servono numpy e Pillow).

Ogni tempo è una striscia JPEG di 72 fotogrammi 240×146 che si ripete senza scatti."""
import math,os,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter

W,H,N=480,292,72                                   # si disegna al doppio e si rimpicciolisce
OW,OH=240,146
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)

def smooth(t):return t*t*(3-2*t)

def noise(seed,cells_x,cells_y):
    """Rumore morbido che si ripete in orizzontale ogni W pixel."""
    rng=np.random.default_rng(seed)
    grid=rng.random((cells_y+1,cells_x),np.float32)
    x=XX*cells_x/W;y=YY*cells_y/H
    x0=np.floor(x).astype(int);y0=np.floor(y).astype(int)
    fx=smooth(x-x0);fy=smooth(y-y0)
    a=grid[y0,x0%cells_x];b=grid[y0,(x0+1)%cells_x];c=grid[y0+1,x0%cells_x];d=grid[y0+1,(x0+1)%cells_x]
    return (a+(b-a)*fx)*(1-fy)+(c+(d-c)*fx)*fy

def fbm(seed,cx=5,cy=4,octaves=6):
    total=0;amp=1;norm=0
    for o in range(octaves):
        total=total+amp*noise(seed+o*17,cx<<o,cy<<o);norm+=amp;amp*=.55
    return total/norm

def shift(a,dx):
    """Scorrimento orizzontale anche a frazioni di pixel."""
    i=int(math.floor(dx));f=dx-i
    return np.roll(a,i,1)*(1-f)+np.roll(a,i+1,1)*f

def col(*c):return np.array(c,np.float32)

def gradient(top,bottom):
    t=(YY/H)[...,None]
    return col(*top)*(1-t)+col(*bottom)*t

def over(img,color,alpha):
    a=np.clip(alpha,0,1)[...,None]
    return img*(1-a)+color*a

def add(img,color,amount):return img+np.asarray(color,np.float32)*np.clip(amount,0,1)[...,None]

class Clouds:
    """Uno strato: densità dal rumore, cime illuminate e pance in ombra."""
    def __init__(self,seed,cover,lit,dark,low=1.0,speed=1,cx=4,cy=3,soft=.16,opacity=1.0,under=0.0):
        n=fbm(seed,cx,cy)
        band=np.clip((low*H-YY)/(H*.35),0,1) if low<1 else 1
        band=band*np.clip(YY/(H*.10)+.55,0,1)
        d=smooth(np.clip((n-(1-cover))/soft+.0,0,1))*band
        above=np.roll(n,14,0);above[:14]=n[:14]+(above[14]-n[14])
        shade=np.clip(.55+(n-above)*5.5-(n-(1-cover))*.9*under,0,1)[...,None]
        self.color=col(*dark)*(1-shade)+col(*lit)*shade
        self.d=np.clip(d*opacity,0,1);self.speed=speed
    def on(self,img,k,flash=0):
        dx=k/N*W*self.speed
        color=np.stack([shift(self.color[...,i],dx) for i in range(3)],-1)
        return over(img,np.clip(color+flash,0,255),shift(self.d,dx))

def disc(cx,cy,r,edge=1.5):return np.clip((r-np.hypot(XX-cx,YY-cy))/edge+.5,0,1)
def glow(cx,cy,r):return np.exp(-((XX-cx)**2+(YY-cy)**2)/(r*r))

def sun(img,k,cx,cy,power=1.0):
    t=k/N
    ang=np.arctan2(YY-cy,XX-cx);dist=np.hypot(XX-cx,YY-cy)
    rays=(np.sin(ang*9+t*math.tau)*.5+.5)**3+(np.sin(ang*14-t*math.tau*2)*.5+.5)**5*.7
    img=add(img,(255,214,130),rays*np.exp(-dist/110)*.30*power)
    img=add(img,(255,190,90),glow(cx,cy,95)*.55*power)
    img=add(img,(255,232,170),glow(cx,cy,48)*(.80+.06*math.sin(t*math.tau*3))*power)
    img=over(img,col(255,249,220),disc(cx,cy,29,3)*power)
    for i,(f,r,c) in enumerate(((.55,9,(150,210,255)),(.95,15,(255,190,140)),(1.3,6,(170,255,200)))):   # riflessi dell'obiettivo
        img=add(img,c,disc(cx+(W/2-cx)*f*1.5,cy+(H/2-cy)*f*1.5,r,3)*.10*power)
    return img

MOONTEX=fbm(901,14,9,5)
def moon(img,k,cx,cy,r=36):
    img=add(img,(150,180,235),glow(cx,cy,80)*.30)
    u=(XX-cx)/r;v=(YY-cy)/r;q=np.clip(1-u*u-v*v,0,1)
    z=np.sqrt(q)
    light=np.clip(u*.55-v*.25+z*.80,0,1)
    seas=np.clip((fbm(77,9,6,4)-.50)*6,0,1)
    tex=(.86+(MOONTEX-.5)*.75)*(1-.30*seas)
    for dx,dy,cr in ((-.35,-.30,.16),(.22,.34,.12),(.40,-.20,.09),(-.10,.55,.08),(-.52,.20,.07),(.05,-.55,.10)):
        dd=np.hypot(u-dx,v-dy)/cr
        tex=tex-.16*np.clip(1-dd,0,1)+.22*np.exp(-((dd-1)*4)**2)
    surface=col(232,234,240)*np.clip(tex*(.16+.95*light),0,1.08)[...,None]
    return over(img,np.clip(surface,0,255),disc(cx,cy,r,2))

def stars(img,k,seed=5,count=75,below=.85):
    rng=np.random.default_rng(seed);layer=np.zeros((H,W),np.float32)
    for _ in range(count):
        x=rng.integers(3,W-3);y=rng.integers(3,int(H*below));b=rng.random()**2*.9+.15
        tw=.65+.35*math.sin(math.tau*(k/N*rng.integers(1,6)+rng.random()))
        layer[y-1:y+1,x-1:x+1]=b*tw
        if b>.8:layer[y-1:y+1,x-4:x+4]=np.maximum(layer[y-1:y+1,x-4:x+4],.3*tw);layer[y-4:y+4,x-1:x+1]=np.maximum(layer[y-4:y+4,x-1:x+1],.3*tw)
    return add(img,(225,235,255),layer)

def streaks(img,k,seed,count,length,width,alpha,cycles,slant=.20,color=(205,222,245),blur=.8):
    """Pioggia: ogni goccia compie un numero intero di cadute per giro, così il ciclo non scatta."""
    rng=np.random.default_rng(seed)
    mask=Image.new('L',(W,H),0);d=ImageDraw.Draw(mask)
    span=H+length*2
    for _ in range(count):
        x0=rng.random()*(W+80)-20;p=rng.random();s=cycles+int(rng.integers(0,3))
        y=((p+k/N*s)%1)*span-length;x=x0-(y*slant)
        l=length*(.7+rng.random()*.6);a=int(255*alpha*(.5+rng.random()*.5))
        d.line((x,y,x-l*slant,y+l),fill=a,width=width)
    m=np.asarray(mask.filter(ImageFilter.GaussianBlur(blur)),np.float32)/255
    return over(img,col(*color),m)

def flakes(img,k,seed,count,size,alpha,cycles,blur):
    rng=np.random.default_rng(seed)
    mask=Image.new('L',(W,H),0);d=ImageDraw.Draw(mask)
    for _ in range(count):
        x=rng.random()*W;p=rng.random();phase=rng.random()*math.tau;r=size*(.6+rng.random()*.8)
        y=((p+k/N*cycles)%1)*(H+20)-10
        xx=(x+math.sin(phase+k/N*math.tau*2)*size*3+k/N*40*0)%W
        for dx in (-W,0,W):d.ellipse((xx+dx-r,y-r,xx+dx+r,y+r),fill=int(255*alpha))
    m=np.asarray(mask.filter(ImageFilter.GaussianBlur(blur)),np.float32)/255
    return over(img,col(246,250,255),m)

def bolt(seed):
    rng=np.random.default_rng(seed)
    mask=Image.new('L',(W,H),0);d=ImageDraw.Draw(mask)
    def branch(x,y,end,width,sway):
        while y<end:
            nx=x+rng.normal(0,sway);ny=y+rng.uniform(9,20)
            d.line((x,y,nx,ny),fill=255,width=width);x,y=nx,ny
            if width>2 and rng.random()<.20:branch(x,y,y+rng.uniform(30,80),max(1,width-3),sway*1.3)
    branch(rng.uniform(W*.45,W*.72),H*.20,H*.98,5,9)
    core=np.asarray(mask.filter(ImageFilter.GaussianBlur(.7)),np.float32)/255
    halo=np.asarray(mask.filter(ImageFilter.GaussianBlur(9)),np.float32)/255
    return core,halo

def land(img,color=(14,20,30),snowy=False):
    """Profilo di colline in basso: dà la scala al cielo."""
    xs=np.arange(W)
    ridge=H*.90-13*np.sin(xs/W*math.tau+1.1)-7*np.sin(xs/W*math.tau*3+.4)-3*np.sin(xs/W*math.tau*9)
    a=np.clip(YY-ridge[None,:]+.5,0,1)
    if snowy:
        cap=np.clip(1-(YY-ridge[None,:])/14,0,1)
        img=over(img,col(*color),a);return over(img,col(215,225,240),a*cap*.9)
    return over(img,col(*color),a)

def scene(kind,night):
    """Restituisce la funzione che disegna il fotogramma k."""
    if kind=='sereno':
        if night:
            sky=gradient((5,10,32),(32,48,92))
            wisp=Clouds(31,.34,(92,108,150),(40,52,92),speed=1,cx=3,cy=9,soft=.3,opacity=.45)
            return lambda k:land(wisp.on(moon(stars(sky,k),k,W*.72,H*.34),k))
        sky=gradient((28,105,205),(160,208,245))
        wisp=Clouds(32,.36,(255,255,255),(205,228,250),speed=1,cx=3,cy=9,soft=.3,opacity=.55)
        return lambda k:land(sun(wisp.on(sky,k),k,W*.74,H*.30),(26,52,48))
    if kind=='variabile':
        if night:
            sky=gradient((8,14,40),(40,56,98))
            far=Clouds(41,.45,(84,100,140),(30,40,70),speed=1,cx=5,cy=4,opacity=.85)
            near=Clouds(42,.42,(128,142,180),(34,44,76),speed=1,low=1.0,cx=3,cy=3)
            return lambda k:land(near.on(moon(far.on(stars(sky,k,count=45),k),k,W*.70,H*.30),k))
        sky=gradient((48,122,212),(172,212,244))
        far=Clouds(43,.45,(240,246,255),(168,192,226),speed=1,cx=5,cy=4,opacity=.85)
        near=Clouds(44,.43,(255,255,255),(132,154,190),speed=1,cx=3,cy=3,under=.3)
        return lambda k:land(near.on(sun(far.on(sky,k),k,W*.72,H*.28,.95),k),(26,52,48))
    if kind=='coperto':
        if night:
            sky=gradient((14,18,30),(46,56,76))
            a=Clouds(51,.70,(78,88,112),(22,28,42),speed=1,soft=.3);b=Clouds(52,.52,(96,106,130),(28,34,50),speed=1,cx=3,cy=3,under=.4)
        else:
            sky=gradient((110,128,152),(178,190,204))
            a=Clouds(53,.70,(206,214,226),(112,126,148),speed=1,soft=.3);b=Clouds(54,.52,(226,232,242),(104,116,138),speed=1,cx=3,cy=3,under=.4)
        return lambda k:land(b.on(a.on(sky,k),k))
    if kind=='pioggia':
        sky=gradient((12,16,28),(44,56,76)) if night else gradient((66,82,104),(132,148,166))
        lit,dark=((82,94,118),(18,24,38)) if night else ((158,170,188),(52,62,82))
        a=Clouds(61,.78,lit,dark,speed=1,soft=.3,low=.95,under=.4);b=Clouds(62,.60,lit,dark,speed=1,cx=3,cy=3,low=.75,under=.6)
        def draw(k):
            img=land(b.on(a.on(sky,k),k))
            img=streaks(img,k,1,260,16,1,.34,9,blur=.6)
            img=streaks(img,k,2,95,34,2,.55,7,blur=.8)
            return streaks(img,k,3,16,62,4,.30,6,blur=2.2)          # gocce vicine, sfocate
        return draw
    if kind=='temporale':
        sky=gradient((6,8,18),(30,38,58)) if night else gradient((30,36,54),(84,94,116))
        a=Clouds(71,.80,(112,122,152),(8,11,22),speed=1,soft=.3,under=.6);b=Clouds(72,.62,(128,138,170),(12,15,28),speed=1,cx=3,cy=3,low=.7,under=.8)
        strikes={8:(1,1.0),9:(1,.35),10:(1,.8),11:(1,.25),43:(2,1.0),44:(2,.5),45:(2,.15),62:(0,.45),63:(0,.2)}
        bolts={i:bolt(i*13) for i in (1,2)}
        def draw(k):
            which,power=strikes.get(k,(0,0))
            img=a.on(sky,k,70*power);img=b.on(img,k,95*power)
            img=img+col(120,135,190)*power*.22
            if which:
                core,halo=bolts[which]
                img=add(img,(150,170,255),halo*power*1.6);img=over(img,col(250,250,255),core*power)
            img=land(img,(8,11,18))
            img=streaks(img,k,4,240,20,1,.36,10,.28);return streaks(img,k,5,80,40,2,.50,8,.28)
        return draw
    if kind=='neve':
        sky=gradient((20,28,52),(78,92,124)) if night else gradient((132,152,182),(204,214,230))
        lit,dark=((106,118,148),(34,44,70)) if night else ((238,242,250),(140,154,180))
        a=Clouds(81,.72,lit,dark,speed=1,soft=.32,low=.9)
        def draw(k):
            img=land(a.on(sky,k),(40,52,76) if night else (110,126,154),snowy=True)
            img=flakes(img,k,1,190,1.6,.70,2,.7)
            img=flakes(img,k,2,70,3.2,.90,3,.9)
            return flakes(img,k,3,12,8,.60,4,3.5)
        return draw
    sky=gradient((24,30,44),(66,76,94)) if night else gradient((150,164,180),(196,204,214))     # nebbia
    tone=(112,122,144) if night else (226,232,240)
    layers=[(fbm(91+i,3+i,7),1) for i in range(3)]
    def draw(k):
        img=land(sky,(30,38,52) if night else (88,102,118))
        for i,(n,speed) in enumerate(layers):
            band=np.exp(-((YY-H*(.45+.2*i))/(H*.22))**2)
            img=over(img,col(*tone),shift(np.clip((n-.30)*2.1,0,1),k/N*W*speed*(1 if i%2==0 else -1))*band*.85+band*.12)
        return img
    return draw

# nome del file -> (tempo, notte); l'ordine delle icone segue meteo.py
SCENES={'sereno':('sereno',False),'sereno-n':('sereno',True),'variabile':('variabile',False),'variabile-n':('variabile',True),
        **{n+s:(n,bool(s)) for n in ('coperto','pioggia','temporale','neve','nebbia') for s in ('','-n')}}

def frame(draw,k):
    return Image.fromarray(np.clip(draw(k),0,255).astype(np.uint8)).resize((OW,OH),Image.LANCZOS)

if __name__=='__main__':
    out=sys.argv[1];test='prova' in sys.argv
    if test:
        picks=[(n,k) for n,k in (('sereno',0),('variabile',10),('variabile-n',10),('sereno-n',0),('pioggia',5),('pioggia-n',5),('temporale',8),('neve',7),('neve-n',7),('nebbia',0),('coperto',20),('temporale-n',43))]
        sheet=Image.new('RGB',(OW*4+15,OH*3+10),(18,26,40))
        for i,(n,k) in enumerate(picks):sheet.paste(frame(scene(*SCENES[n]),k),((i%4)*(OW+5),(i//4)*(OH+5)))
        sheet.resize((sheet.width*3//2,sheet.height*3//2),Image.LANCZOS).save(os.path.join(out,'prova.png'))
    else:
        for name,(kind,night) in SCENES.items():
            draw=scene(kind,night);strip=Image.new('RGB',(OW*N,OH))
            for k in range(N):strip.paste(frame(draw,k),(k*OW,0))
            strip.save(os.path.join(out,f'cielo-{name}.jpg'),quality=86,optimize=True)
            print('fatto',name,flush=True)
