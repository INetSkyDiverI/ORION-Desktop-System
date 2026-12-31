# Icone del desktop con la cornice a vetro dei riquadri dell'HUD.
# Uso: python3 scripts/icone-desktop.py [cartella] [anteprima.jpg]   (servono Pillow e il font DejaVu)
import math,random,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageEnhance,ImageFont
if not hasattr(Image,'Resampling'):Image.Resampling=Image                 # Pillow < 9.1 (Slackware 15)

OUT=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'assets'/'icons'/'desktop');OUT.mkdir(parents=True,exist_ok=True)
S=256;K=4                                   # misura finale e sovracampionamento
INK=(246,249,250);ICE=(185,209,229);AQUA=(100,236,255);SKY=(135,198,255);VIO=(196,160,255)
AMB=(255,196,92);GRN=(110,240,170);RED=(255,105,120);ORA=(255,150,60)

def tile(accent):
    W=S*K
    pts=[(8,34),(34,8),(222,8),(248,34),(248,222),(222,248),(34,248),(8,222)]
    pts=[(x*K,y*K) for x,y in pts]
    mask=Image.new('L',(W,W),0);ImageDraw.Draw(mask).polygon(pts,fill=255)
    # vetro scuro, più chiaro in alto, con un riflesso del colore dell'icona in basso
    grad=Image.new('RGBA',(1,S))
    for y in range(S):
        t=y/S
        base=[int(a+(b-a)*t) for a,b in zip((64,82,104),(10,16,28))]
        glow=max(0,t-.55)/.45*.20
        grad.putpixel((0,y),tuple(int(base[i]*(1-glow)+accent[i]*glow) for i in range(3))+(235,))
    img=Image.new('RGBA',(W,W),(0,0,0,0))
    img.paste(grad.resize((W,W)),(0,0),mask)
    top=Image.new('RGBA',(W,W),(0,0,0,0))
    ImageDraw.Draw(top).ellipse((-60*K,-150*K,316*K,96*K),fill=(255,255,255,26))
    top=top.filter(ImageFilter.GaussianBlur(10*K))
    top.putalpha(ImageChops.multiply(top.getchannel('A'),mask));img.alpha_composite(top)
    glow=Image.new('RGBA',(W,W),(0,0,0,0));d=ImageDraw.Draw(glow)
    d.line(pts+[pts[0]],fill=ICE+(150,),width=9*K,joint='curve')
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5*K)))
    d=ImageDraw.Draw(img)
    d.line(pts+[pts[0]],fill=(214,232,246,255),width=4*K,joint='curve')
    inner=[(18,39),(39,18),(217,18),(238,39),(238,217),(217,238),(39,238),(18,217)]
    d.line([(x*K,y*K) for x,y in inner+[inner[0]]],fill=ICE+(80,),width=int(1.5*K))
    # tratti più luminosi agli angoli, come nelle cornici dell'HUD
    for line in ([(8,74),(8,34),(34,8),(92,8)],[(164,248),(222,248),(248,222),(248,182)]):
        d.line([(x*K,y*K) for x,y in line],fill=(255,255,255,255),width=6*K,joint='curve')
    for x,y in ((92,8),(164,248)):d.ellipse(((x-5)*K,(y-5)*K,(x+5)*K,(y+5)*K),fill=(255,255,255,255))
    return img

class Pen:
    """disegno in coordinate 0..100 dentro la cornice"""
    def __init__(self):
        self.img=Image.new('RGBA',(S*K,S*K),(0,0,0,0));self.d=ImageDraw.Draw(self.img)
    def p(self,x,y):return ((48+x*1.6)*K,(48+y*1.6)*K)
    def w(self,w):return max(1,int(w*1.6*K))
    def line(self,pts,c,w=6,close=False):
        q=[self.p(*a) for a in pts]
        if close:q+=q[:2]
        self.d.line(q,fill=c+(255,),width=self.w(w),joint='curve')
        r=self.w(w)/2
        for x,y in (() if close else (q[0],q[-1])):self.d.ellipse((x-r,y-r,x+r,y+r),fill=c+(255,))
    def poly(self,pts,c,a=255):self.d.polygon([self.p(*q) for q in pts],fill=c+(a,))
    def circle(self,x,y,r,c,w=0,a=255):
        box=[*self.p(x-r,y-r),*self.p(x+r,y+r)]
        if w:self.d.ellipse(box,outline=c+(a,),width=self.w(w))
        else:self.d.ellipse(box,fill=c+(a,))
    def arc(self,x0,y0,x1,y1,a,b,c,w=6):self.d.arc([*self.p(x0,y0),*self.p(x1,y1)],a,b,fill=c+(255,),width=self.w(w))
    def box(self,x0,y0,x1,y1,c,w=0,r=4,a=255):
        kw={'outline':c+(a,),'width':self.w(w)} if w else {'fill':c+(a,)}
        self.d.rounded_rectangle([*self.p(x0,y0),*self.p(x1,y1)],self.w(r),**kw)

def save(name,accent,draw=None,logo=None):
    img=tile(accent)
    if logo is not None:
        art=logo.convert('RGBA').resize((164*K,164*K),Image.Resampling.LANCZOS);layer=Image.new('RGBA',img.size,(0,0,0,0))
        layer.paste(art,(46*K,46*K),art)
    else:
        pen=Pen();draw(pen);layer=pen.img
    halo=Image.new('RGBA',img.size,accent+(0,))
    halo.putalpha(layer.getchannel('A').filter(ImageFilter.GaussianBlur(5*K)).point(lambda v:int(v*.75)))
    img.alpha_composite(halo);img.alpha_composite(layer)
    img.resize((S,S),Image.Resampling.LANCZOS).save(OUT/(name+'.png'))

# ---------------------------------------------------------------- simboli
def star(n,cx,cy,R,r,rot=-90):
    return [(cx+(R if i%2==0 else r)*math.cos(math.radians(rot+i*180/n)),cy+(R if i%2==0 else r)*math.sin(math.radians(rot+i*180/n))) for i in range(2*n)]

def folder(c,symbol):
    def draw(p):
        outline=[(2,20),(10,12),(38,12),(46,22),(92,22),(98,28),(98,82),(92,90),(8,90),(2,82)]
        p.poly(outline,c,55);p.line(outline,c,5,close=True);p.line([(3,34),(97,34)],c,3)
        symbol(p)
    return draw
def s_lock(p):p.arc(38,42,62,68,180,360,INK,6);p.box(32,55,68,81,INK,r=4);p.circle(50,66,4,(30,44,66));p.line([(50,68),(50,74)],(30,44,66),4)
def s_code(p):p.line([(34,48),(20,62),(34,76)],INK);p.line([(66,48),(80,62),(66,76)],INK);p.line([(56,46),(44,78)],INK)
def s_doc(p):
    p.line([(33,42),(57,42),(68,53),(68,82),(33,82)],INK,5,close=True)
    for y in (56,65,73):p.line([(41,y),(60,y)],INK,4)
def s_pad(p):
    p.box(24,50,76,76,INK,r=13);dark=(30,44,66)
    p.line([(34,63),(46,63)],dark,4.5);p.line([(40,57),(40,69)],dark,4.5);p.circle(60,66,3.6,dark);p.circle(67,59,3.6,dark)
def s_image(p):
    p.box(26,44,74,82,INK,w=5,r=5);p.circle(61,55,5,AMB);p.poly([(30,78),(44,58),(54,70),(60,64),(70,78)],INK)
def s_note(p):
    p.circle(37,76,8,INK);p.circle(65,70,8,INK);p.line([(43,76),(43,48),(71,42),(71,70)],INK,5);p.line([(43,54),(71,48)],INK,5)
def s_gear(p):
    pts=[]
    for i in range(32):
        r=23 if i%4<2 else 16;a=math.radians(i*11.25-6)
        pts.append((50+r*math.cos(a),62+r*math.sin(a)))
    p.poly(pts,INK);p.circle(50,62,7,(30,44,66))
def s_delta(p):
    p.poly([(50,40),(68,83),(50,71),(32,83)],INK)
    for x,y in ((24,48),(78,56),(72,42)):p.poly(star(4,x,y,6,2),AMB)
def s_play(p):p.box(25,46,75,80,INK,w=5,r=6);p.poly([(43,54),(62,63),(43,72)],INK)
def s_brief(p):
    p.line([(41,52),(41,45),(59,45),(59,52)],INK,5);p.box(26,52,74,82,INK,r=5);p.line([(27,65),(73,65)],(30,44,66),3.5);p.box(45,61,55,70,AMB,r=2)
def s_net(p):
    for x,y in ((28,50),(72,48),(34,80),(70,78)):p.line([(50,63),(x,y)],INK,3.5);p.circle(x,y,6.5,INK)
    p.circle(50,63,9,GRN)

def trash(p):
    p.line([(18,24),(82,24)],ICE,7);p.line([(38,22),(40,10),(60,10),(62,22)],ICE,6)
    p.poly([(26,32),(74,32),(69,92),(31,92)],ICE,55);p.line([(26,32),(31,92),(69,92),(74,32)],ICE,6)
    for x in (40,50,60):p.line([(x,45),(x,79)],ICE,5)
def trash_full(p):
    trash(p);p.poly([(30,31),(36,14),(48,22),(58,8),(70,31)],AMB)
def home(p):
    p.poly([(18,46),(50,18),(82,46),(82,90),(18,90)],SKY,55)
    p.line([(6,50),(50,10),(94,50)],INK,8);p.line([(18,46),(18,90),(82,90),(82,46)],SKY,6)
    p.box(40,58,60,90,AQUA,r=3)
def disk(p):
    p.box(16,8,84,92,ICE,w=6,r=9);p.circle(50,40,24,ICE,w=5);p.circle(50,40,7,AQUA)
    p.line([(70,72),(52,46)],INK,6);p.circle(30,79,4.5,GRN);p.line([(46,79),(70,79)],ICE,5)
def fireworks(p):
    for cx,cy,R,c in ((30,30,24,AMB),(70,24,20,(255,110,180)),(62,48,13,AQUA)):
        for i in range(10):
            a=math.radians(i*36)
            p.line([(cx+R*.35*math.cos(a),cy+R*.35*math.sin(a)),(cx+R*math.cos(a),cy+R*math.sin(a))],c,3.4)
            p.circle(cx+(R+5)*math.cos(a),cy+(R+5)*math.sin(a),2.2,c)
    f=ImageFont.truetype(FONT,int(33*1.6*K));p.d.text(p.p(50,83),'2027',font=f,fill=AMB+(255,),anchor='mm')
def gauge(p):
    p.arc(8,8,92,92,135,405,ICE,6);p.arc(8,8,92,92,135,330,AQUA,9)
    for i in range(9):
        a=math.radians(135+i*33.75);p.line([(50+27*math.cos(a),50+27*math.sin(a)),(50+32*math.cos(a),50+32*math.sin(a))],ICE,3)
    p.line([(50,50),(68,32)],INK,6);p.circle(50,50,7,INK);p.line([(32,82),(42,74),(50,84),(58,70),(68,80)],GRN,4.5)
def orion(p):
    p.circle(50,50,27,SKY);p.circle(43,42,11,(200,232,255));p.circle(50,50,27,AQUA,w=3)
    ring=[(50+48*math.cos(t)*math.cos(-.42)-15*math.sin(t)*math.sin(-.42),50+48*math.cos(t)*math.sin(-.42)+15*math.sin(t)*math.cos(-.42)) for t in (math.radians(a) for a in range(-12,194,4))]
    p.line(ring,INK,5);p.poly(star(4,84,14,12,3),AMB);p.poly(star(4,14,82,8,2),INK)
def globe(p):
    p.circle(46,56,38,SKY,a=45);p.circle(46,56,38,SKY,w=5);p.arc(28,18,64,94,0,360,SKY,3.5);p.line([(9,56),(83,56)],SKY,3.5);p.line([(46,19),(46,93)],SKY,3.5)
    p.arc(36,4,104,76,180,300,RED,5);p.circle(36,40,8,GRN);p.circle(86,10,8,RED)
def shield(p):
    s=[(50,4),(90,18),(86,62),(50,96),(14,62),(10,18)];p.poly(s,GRN,45);p.line(s,GRN,6,close=True)
    p.circle(50,47,25,AQUA,w=3.5);p.circle(50,47,12,AQUA,w=3);p.poly([(50,47),(70,31),(74,43)],GRN,190);p.line([(50,47),(70,31)],INK,4);p.circle(36,56,5.5,RED)
def snow(p):
    for x,y,r in ((34,38,18),(54,28,23),(72,42,17)):p.circle(x,y,r,ICE)
    p.box(16,38,89,60,ICE,r=11)
    for x,y,r in ((26,77,10),(52,86,11),(78,75,10)):
        for i in range(3):
            a=math.radians(i*60+30);p.line([(x-r*math.cos(a),y-r*math.sin(a)),(x+r*math.cos(a),y+r*math.sin(a))],INK,3.4)
def playlist(p):
    p.box(4,16,96,82,RED,r=18,a=70);p.box(4,16,96,82,RED,w=6,r=18);p.poly([(38,30),(70,49),(38,68)],INK)
    p.line([(14,93),(86,93)],ICE,4);p.circle(58,93,6,RED)
def skull(p):
    bone=INK
    for a,b in (((10,66),(90,96)),((90,66),(10,96))):
        p.line([a,b],ICE,8)
        for x,y in (a,b):p.circle(x,y,6,ICE)
    p.circle(50,38,33,bone);p.box(32,52,68,80,bone,r=7);dark=(22,32,50)
    p.circle(37,42,10,dark);p.circle(63,42,10,dark);p.poly([(50,50),(44,62),(56,62)],dark)
    for x in (42,50,58):p.line([(x,69),(x,79)],dark,3)
def terminal(p):
    p.box(4,14,96,86,ICE,w=5,r=8);p.line([(5,30),(95,30)],ICE,4)
    for x,c in ((15,RED),(25,AMB),(35,GRN)):p.circle(x,22,3.4,c)
    p.line([(18,43),(34,56),(18,69)],GRN,7);p.line([(44,71),(72,71)],INK,7)
def winamp(p):
    p.poly([(58,2),(20,56),(44,56),(32,98),(82,38),(56,38),(74,2)],ORA)
    p.line([(58,2),(20,56),(44,56),(32,98),(82,38),(56,38),(74,2),(58,2)],(255,224,170),3.5)
def suno(p):
    for i,h in enumerate((16,34,58,86,48,70,30,14)):
        x=8+i*12;c=tuple(int(a+(b-a)*i/7) for a,b in zip((255,120,170),AMB))
        p.line([(x,50-h/2),(x,50+h/2)],c,7)
def gamepad(p):
    p.poly([(22,26),(78,26),(92,40),(98,74),(88,86),(70,68),(30,68),(12,86),(2,74),(8,40)],VIO,70)
    p.line([(22,26),(78,26),(92,40),(98,74),(88,86),(70,68),(30,68),(12,86),(2,74),(8,40)],VIO,5,close=True)
    p.line([(20,46),(40,46)],INK,7);p.line([(30,36),(30,56)],INK,7)
    for x,y,c in ((70,36,AMB),(60,46,SKY),(80,46,RED),(70,56,GRN)):p.circle(x,y,5.5,c)

FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
ICONS={
 'cestino':(ICE,trash),'cestino-pieno':(AMB,trash_full),'home':(SKY,home),'disco':(AQUA,disk),
 'capodanno':(AMB,fireworks),'hud':(AQUA,gauge),'orion':(SKY,orion),'netskymonitor':(SKY,globe),'netradar':(GRN,shield),
 'neve':(ICE,snow),'playlist':(RED,playlist),'terminale-led':(GRN,skull),'terminali':(GRN,terminal),'winamp':(ORA,winamp),
 'suno':((255,120,170),suno),'vendetta':(VIO,gamepad),
 'cartella':(SKY,folder(SKY,lambda p:None)),
 'cartella-cybersecurity':(RED,folder(RED,s_lock)),'cartella-dev':(GRN,folder(GRN,s_code)),'cartella-documenti':(SKY,folder(SKY,s_doc)),
 'cartella-giochi':(VIO,folder(VIO,s_pad)),'cartella-grafica':((255,130,200),folder((255,130,200),s_image)),
 'cartella-musica':(AQUA,folder(AQUA,s_note)),'cartella-sistema':(ICE,folder(ICE,s_gear)),'cartella-spazio':(AMB,folder(AMB,s_delta)),
 'cartella-video':(ORA,folder(ORA,s_play)),'cartella-lavoro':((214,176,120),folder((214,176,120),s_brief)),'cartella-nmap':((90,220,200),folder((90,220,200),s_net)),
}
for name,(accent,draw) in ICONS.items():save(name,accent,draw)
names=list(ICONS)
sheet=Image.new('RGB',(7*150,((len(names)+6)//7)*150),(10,15,26))
for i,n in enumerate(names):
    a=Image.open(OUT/(n+'.png')).resize((128,128),Image.Resampling.LANCZOS);sheet.paste(a,((i%7)*150+11,(i//7)*150+11),a)
small=Image.new('RGB',(len(names)*56,60),(10,15,26))
for i,n in enumerate(names):
    a=Image.open(OUT/(n+'.png')).resize((48,48),Image.Resampling.LANCZOS);small.paste(a,(i*56+4,6),a)
full=Image.new('RGB',(max(sheet.width,small.width),sheet.height+60),(10,15,26));full.paste(sheet,(0,0));full.paste(small,(0,sheet.height));full.save(sys.argv[2] if len(sys.argv)>2 else OUT/'anteprima.jpg',quality=92)
print(len(names),'icone')
