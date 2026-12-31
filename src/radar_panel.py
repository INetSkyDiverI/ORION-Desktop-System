"""Riquadro radar dell'HUD."""
import math,time,zlib,cairo,gi
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango,PangoCairo
import glass,hud

WIDTH,HEIGHT=540,294
CX,CY,R=147,166,103
GREEN,AMBER,RED,WHITE,SOFT,CYAN=(90,255,180),(255,188,80),(255,76,88),(246,250,252),(150,184,212),(110,226,255)

areas=[]                                                   # zone cliccabili: (x0,y0,x1,y1,ip)
_cache={}
_motion={'t':0.0,'phase':0.0}
DIAL_AREA=(CX-R-16,CY-R-16,2*R+32,2*R+32)                  # l'unica parte che si muove a riposo
CLEAR='#pulisci'
SIREN='#sirena'
PAUSE='#pausa'
siren_on=True
_ask={'until':0.0}                                         # conferma del pulsante PULISCI

def ask_clear():
    """Primo clic: chiede conferma. Secondo clic entro 4 secondi: True."""
    now=time.time()
    sure=now<_ask['until']
    _ask['until']=0.0 if sure else now+4
    _cache.pop('column',None)
    return sure

def hit(x,y):
    return next((ip for x0,y0,x1,y1,ip in areas if x0<=x<=x1 and y0<=y<=y1),None)

def rgba(g,rgb,a=1):
    g.set_source_rgba(rgb[0]/255,rgb[1]/255,rgb[2]/255,max(0,min(1,a)))

def circle(g,x,y,r):
    g.new_path();g.arc(x,y,r,0,math.tau)

def glow(g,x,y,r,rgb,a):
    p=cairo.RadialGradient(x,y,0,x,y,r)
    v=[c/255 for c in rgb]
    p.add_color_stop_rgba(0,*v,a);p.add_color_stop_rgba(.45,*v,a*.35);p.add_color_stop_rgba(1,*v,0)
    g.set_source(p);circle(g,x,y,r);g.fill()

def pill(g,x,y,w,h,r):
    g.new_path()
    g.arc(x+w-r,y+r,r,-math.pi/2,0);g.arc(x+w-r,y+h-r,r,0,math.pi/2)
    g.arc(x+r,y+h-r,r,math.pi/2,math.pi);g.arc(x+r,y+r,r,math.pi,math.pi*1.5);g.close_path()

def text(g,x,y,value,size,rgb=WHITE,limit=230,mono=False,a=1,align=0):
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('JetBrains Mono Bold' if mono else 'Noto Sans Display Semi-Condensed Bold')
    desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc)
    layout.set_text(value,-1)
    layout.set_width(int(limit*Pango.SCALE))
    layout.set_ellipsize(Pango.EllipsizeMode.END)
    if align:x-=layout.get_pixel_size()[0]*align
    rgba(g,rgb,a)
    g.move_to(x,y)
    PangoCairo.show_layout(g,layout)

_target=[None]

def surface(scale):
    """Superficie dello stesso tipo della finestra (nel server grafico): copiarla costa poco."""
    size=(int(WIDTH*scale)+1,int(HEIGHT*scale)+1)
    if _target[0] is None:return cairo.ImageSurface(cairo.FORMAT_ARGB32,*size)
    return _target[0].create_similar(cairo.CONTENT_COLOR_ALPHA,*size)

def dial(tone,scale):
    """Parte ferma del quadrante, disegnata una volta sola per colore e dimensione."""
    key=(tone,round(scale,3))
    if key not in _cache:
        s=surface(scale)
        g=cairo.Context(s);g.scale(scale,scale)
        glow(g,CX,CY,R+30,tone,.22)
        p=cairo.RadialGradient(CX,CY-30,8,CX,CY,R)
        p.add_color_stop_rgba(0,.03+tone[0]/2600,.07+tone[1]/2600,.09+tone[2]/2600,.97)
        p.add_color_stop_rgba(1,.004,.018,.028,.98)
        g.set_source(p);circle(g,CX,CY,R);g.fill()
        for k in (.25,.5,.75):
            circle(g,CX,CY,R*k);rgba(g,tone,.20);g.set_line_width(.9);g.stroke()
        for i in range(8):
            a=i*math.tau/8
            g.move_to(CX+math.cos(a)*9,CY+math.sin(a)*9);g.line_to(CX+math.cos(a)*R,CY+math.sin(a)*R)
            rgba(g,tone,.20 if i%2==0 else .09);g.set_line_width(.9);g.stroke()
        for i in range(72):                                # ghiera graduata
            a=i*math.tau/72;long=i%6==0
            g.move_to(CX+math.cos(a)*(R-(7 if long else 3)),CY+math.sin(a)*(R-(7 if long else 3)))
            g.line_to(CX+math.cos(a)*R,CY+math.sin(a)*R)
            rgba(g,tone,.75 if long else .35);g.set_line_width(1.3 if long else .8);g.stroke()
        for width,a in ((6,.10),(3,.22),(1.4,.95)):
            circle(g,CX,CY,R);rgba(g,tone,a);g.set_line_width(width);g.stroke()
        _cache[key]=s
    return _cache[key]

def dome(scale):
    """Cupola di vetro, bassa, sopra il quadrante: disegnata una volta sola e appoggiata a ogni fotogramma."""
    key=('cupola',round(scale,3))
    if key not in _cache:
        s=surface(scale)
        g=cairo.Context(s);g.scale(scale,scale)
        circle(g,CX,CY,R);g.clip()
        # curvatura: il vetro si scurisce appena verso il bordo e poi rifrange la luce
        p=cairo.RadialGradient(CX,CY-R*.10,0,CX,CY,R)
        for stop,white,a in ((0,1,.035),(.45,1,.008),(.74,0,0),(.88,0,.16),(.955,1,.10),(1,1,.24)):
            p.add_color_stop_rgba(stop,white,white,white,a)
        g.set_source(p);g.paint()
        # riflesso a mezzaluna in alto
        g.save();g.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        circle(g,CX,CY,R*.93);g.clip()
        g.rectangle(CX-R,CY-R,2*R,2*R);g.arc(CX,CY+R*.23,R*1.02,0,math.tau);g.clip()
        p=cairo.LinearGradient(0,CY-R,0,CY-R*.30)
        p.add_color_stop_rgba(0,.93,.98,1,.30);p.add_color_stop_rgba(1,.93,.98,1,.02)
        g.set_source(p);g.paint();g.restore()
        # punto di luce morbido
        g.save();g.translate(CX-R*.46,CY-R*.50);g.rotate(-math.pi/4);g.scale(1,.48)
        glow(g,0,0,R*.30,WHITE,.34);g.restore()
        # controriflesso in basso a destra
        g.set_line_cap(cairo.LINE_CAP_ROUND)
        for width,a in ((7,.05),(3,.09),(1.1,.22)):
            g.new_path();g.arc(CX,CY,R-6,.35,1.35);g.set_source_rgba(.85,.95,1,a);g.set_line_width(width);g.stroke()
        g.reset_clip()
        circle(g,CX,CY,R+1.2);g.set_source_rgba(.88,.95,1,.28);g.set_line_width(1);g.stroke()
        g.set_operator(cairo.OPERATOR_DEST_IN);g.set_source_rgba(0,0,0,.65);g.paint()   # effetto discreto
        _cache[key]=s
    return _cache[key]

def layer(name,key,scale,paint):
    """Ridisegna uno strato solo quando cambia la sua chiave."""
    old=_cache.get(name)
    if not old or old[0]!=key:
        s=surface(scale)
        g=cairo.Context(s);g.scale(scale,scale)
        _cache[name]=old=(key,s,paint(g))
    return old

def stamp(g,surface,scale):
    g.save();g.scale(1/scale,1/scale);g.set_source_surface(surface,0,0);g.paint();g.restore()

def draw(g,state,c,scale):
    _target[0]=g.get_target()
    g.scale(scale,scale)
    now=time.time()
    paused=state.get('paused',False)
    level=state['level'] if state['level']>=2 else 0
    tone=SOFT if paused else {0:GREEN,2:AMBER,3:RED}[level]
    beat=.5+.5*math.sin(now*(7 if level==3 else 4.2 if level else 1.8))
    dt=min(.2,max(0,now-_motion['t']));_motion['t']=now
    _motion['phase']=(_motion['phase']+(0 if paused else dt*(2.7 if level else 1.45)))%math.tau
    sweep=_motion['phase']
    opacity=min(1,c['Opacità']/85);light=min(1,c['Luce']/100+.1)
    def background(b):
        glass.under(b,0,0,WIDTH,HEIGHT)                    # vetro cotto nello strato fermo
        b.set_source_surface(hud.frame(WIDTH,HEIGHT),0,0);b.paint_with_alpha(opacity)
        stamp(b,dial(tone,scale),scale)
        text(b,CX,17,'NetSkyRadar',23,hud.titles['CORE'],250,True,a=light,align=.5)
    stamp(g,layer('back',(tone,scale,opacity,light,glass.key()),scale,background)[1],scale)
    # la colonna di destra si ridisegna 8 volte al secondo: basta e costa poco
    key=(int(now*8) if level else int(now//30),scale,level,summary(state),state['ready'],state['sensor'],now<_ask['until'],siren_on,paused)
    column=layer('column',key,scale,lambda r:status(r,state,now,beat,level))
    stamp(g,column[1],scale)
    areas[:]=column[2]
    if paused:                                             # quadrante fermo, con il segno di pausa
        stamp(g,dome(scale),scale)
        for dx in (-17,5):
            pill(g,CX+dx,CY-24,12,48,3);rgba(g,WHITE,.75*light);g.fill()
        return
    # anelli esterni che ruotano in senso opposto
    for k,(start,length) in enumerate(((0,1.1),(2.1,.5),(3.6,.9),(5.2,.35))):
        a=start-now*(.55 if level else .22)
        g.new_path();g.arc(CX,CY,R+7,a,a+length);rgba(g,tone,.75 if k%2==0 else .4);g.set_line_width(2.2);g.stroke()
    g.set_dash([1.5,6]);circle(g,CX,CY,R+12);rgba(g,CYAN,.35);g.set_line_width(1.2)
    g.set_dash([1.5,6],now*9);g.stroke();g.set_dash([])
    # scia sfumata e fascio
    trail=20
    g.set_antialias(cairo.ANTIALIAS_NONE)                 # senza righe tra uno spicchio e l'altro
    for i in range(trail):
        a1=sweep-i*.099
        g.new_path();g.move_to(CX,CY);g.arc(CX,CY,R-1,a1-.099,a1);g.close_path()
        rgba(g,tone,.46*(1-i/trail)**2.2);g.fill()
    g.set_antialias(cairo.ANTIALIAS_DEFAULT)
    ex,ey=CX+math.cos(sweep)*(R-1),CY+math.sin(sweep)*(R-1)
    for width,a in ((7,.10),(3.5,.28),(1.4,1)):
        g.move_to(CX,CY);g.line_to(ex,ey);rgba(g,tone if width>2 else (225,255,245),a);g.set_line_width(width)
        g.set_line_cap(cairo.LINE_CAP_ROUND);g.stroke()
    glow(g,ex,ey,9,WHITE,.8)
    # onde: lente a riposo, fitte e marcate in allarme
    for i in range(3 if level else 1):
        t=(now/(1.6 if level else 4.5)+i/3)%1
        circle(g,CX,CY,R*t);rgba(g,tone,(1-t)*(.55 if level else .25));g.set_line_width(2.4 if level else 1.4);g.stroke()
    # indirizzi rilevati
    shown=set()
    for first,last,kind,ip,lv,count in state['events']:
        if ip in shown or now-last>3600:continue
        shown.add(ip)
        h=zlib.crc32(ip.encode())
        a=(h%3600)/3600*math.tau
        d=R*(.28+.58*min(1,(now-last)/3600))                # più vecchio = più lontano dal centro
        x,y=CX+math.cos(a)*d,CY+math.sin(a)*d
        areas.append((x-14,y-14,x+14,y+14,ip))
        lit=(1-((sweep-a)%math.tau)/math.tau)**4            # si accende quando passa il fascio
        dot={1:WHITE,2:AMBER,3:RED}[lv]
        glow(g,x,y,13+13*lit,dot,.30+.55*lit)
        if now-last<600:
            for i in range(2):
                t=(now/1.4+i/2)%1
                circle(g,x,y,4+18*t);rgba(g,dot,(1-t)*.85);g.set_line_width(1.5);g.stroke()
            g.move_to(CX,CY);g.line_to(x,y);rgba(g,dot,.30);g.set_line_width(1)
            g.set_dash([3,4],-now*22);g.stroke();g.set_dash([])
            for k in range(4):                              # mirino rotante
                b=now*1.6+k*math.tau/4
                g.new_path();g.arc(x,y,11,b,b+.6);rgba(g,dot,.95);g.set_line_width(1.8);g.stroke()
        circle(g,x,y,4.2+1.4*lit);rgba(g,dot);g.fill()
        circle(g,x,y,1.8);rgba(g,WHITE,.6+.4*lit);g.fill()
        if len(shown)>=14:break
    glow(g,CX,CY,15+4*beat,tone,.75)
    circle(g,CX,CY,3.4);rgba(g,WHITE);g.fill()
    stamp(g,dome(scale),scale)                             # la cupola sta sopra fascio e indirizzi

def summary(state):
    """Ciò che si legge nel riquadro: se non cambia, non si ridisegna."""
    return (len(state['events']),tuple((e[1],e[2],e[3],e[5]) for e in state['events'][:3]),state['scans'],state['attacks'],tuple(state['broken']))

def pending():
    return time.time()<_ask['until']

def status(g,state,now,beat,level):
    """Stato, contatori ed elenco; restituisce le zone cliccabili."""
    rows=[]
    partial=bool(state['broken']) or not state['sensor']
    x=282
    if state.get('paused'):word,badge,level='IN PAUSA',SOFT,0
    elif not state['ready']:word,badge='AVVIO…',SOFT
    elif level==3:word,badge='ATTACCO',RED
    elif level==2:word,badge='SCANSIONE',AMBER
    elif partial:word,badge='PARZIALE',AMBER
    else:word,badge='PROTETTO',GREEN
    pill(g,x,15,230,37,10)
    rgba(g,badge,.12+(.20*beat if level else .03*beat));g.fill_preserve()
    rgba(g,badge,.55+.4*beat*bool(level));g.set_line_width(1.4);g.stroke()
    glow(g,x+19,33.5,11+5*beat,badge,.8)
    circle(g,x+19,33.5,4.5);rgba(g,badge);g.fill()
    text(g,x+36,17,word,23,badge,190)
    for i,(label,value,rgb) in enumerate((('SCANSIONI',state['scans'],AMBER),('ATTACCHI',state['attacks'],RED))):
        bx=x+i*118
        pill(g,bx,60,112,40,8);rgba(g,(120,190,230),.09);g.fill()
        rgba(g,rgb if value else SOFT,.9);g.rectangle(bx+8,68,3,24);g.fill()
        text(g,bx+18,62,str(value),21,rgb if value else WHITE,40,True)
        text(g,bx+104,66,label,10,SOFT,80,align=1)
        text(g,bx+104,81,'ultime 24 ore',9,SOFT,80,a=.75,align=1)

    y=108
    for first,last,kind,ip,lv,count in state['events'][:3]:
        dot={1:SOFT,2:AMBER,3:RED}[lv]
        fresh=now-last<600
        pill(g,x,y,230,46,8)
        p=cairo.LinearGradient(x,0,x+230,0)
        p.add_color_stop_rgba(0,dot[0]/255,dot[1]/255,dot[2]/255,.24+(.10*beat if fresh else 0))
        p.add_color_stop_rgba(1,dot[0]/255,dot[1]/255,dot[2]/255,.03)
        g.set_source(p);g.fill()
        rgba(g,dot,1 if fresh else .6);g.rectangle(x,y+7,3,32);g.fill()
        if fresh:                                           # riflesso che scorre sulla scheda
            g.save();pill(g,x,y,230,46,8);g.clip()
            sx=x-60+((now*.55)%1.6)*260
            p=cairo.LinearGradient(sx,0,sx+60,0)
            p.add_color_stop_rgba(0,1,1,1,0);p.add_color_stop_rgba(.5,1,1,1,.13);p.add_color_stop_rgba(1,1,1,1,0)
            g.set_source(p);g.rectangle(sx,y,60,46);g.fill();g.restore()
        text(g,x+12,y+4,ip,15,WHITE,160,True)
        text(g,x+222,y+5,time.strftime('%H:%M',time.localtime(last)),12,dot,60,True,align=1)
        text(g,x+12,y+25,kind+(f'  ×{count}' if count>1 else ''),12,dot,195)
        text(g,x+222,y+21,'›',18,WHITE,20,a=.7,align=1)
        rows.append((x,y,x+230,y+46,ip))
        y+=50
    if not state['events'] and state['ready']:
        pill(g,x,108,230,96,10);rgba(g,(120,190,230),.06);g.fill()
        off=state.get('paused')
        text(g,x+115,128,'Monitoraggio fermo' if off else 'Cielo sereno',18,SOFT if off else GREEN,220,align=.5)
        text(g,x+115,160,'premi AVVIA per riprendere' if off else 'nessun evento nelle ultime 24 ore',11,SOFT,220,align=.5)

    if state.get('paused'):pass
    elif state['ready'] and not state['sensor']:text(g,x,265,'sensore scansioni non attivo',12,AMBER,235)
    elif state['broken']:text(g,x,265,'non leggo: '+', '.join(state['broken']),12,AMBER,235)
    elif state['events']:
        more=len(state['events'])-3
        text(g,x,264,(f'+{more} altri' if more>0 else 'clic: dettagli'),11,SOFT,110)
        sure=now<_ask['until']
        bx,bw,tint=(x+112,118,RED) if sure else (x+132,98,CYAN)
        pill(g,bx,258,bw,24,8);rgba(g,tint,.30 if sure else .14);g.fill_preserve()
        rgba(g,tint,.85);g.set_line_width(1.2);g.stroke()
        text(g,bx+bw/2,261,'CONFERMA?' if sure else 'PULISCI',13,WHITE,bw,align=.5)
        rows.append((bx,256,bx+bw,284,CLEAR))
    bx,by=28,252                                           # interruttore della sirena
    pill(g,bx,by,50,22,7);rgba(g,GREEN if siren_on else SOFT,.20 if siren_on else .08);g.fill_preserve()
    rgba(g,GREEN if siren_on else SOFT,.85);g.set_line_width(1.1);g.stroke()
    g.move_to(bx+8,by+8);g.line_to(bx+11,by+8);g.line_to(bx+16,by+4);g.line_to(bx+16,by+18)
    g.line_to(bx+11,by+14);g.line_to(bx+8,by+14);g.close_path();rgba(g,WHITE,1 if siren_on else .55);g.fill()
    if siren_on:
        for r in (4,7):
            g.new_path();g.arc(bx+17,by+11,r,-.8,.8);rgba(g,WHITE,.9);g.set_line_width(1.2);g.stroke()
    text(g,bx+29,by+4,'ON' if siren_on else 'OFF',10,WHITE if siren_on else SOFT,20)
    rows.append((bx-2,by-4,bx+54,by+26,SIREN))
    off=state.get('paused')                                # pulsante pausa / avvio
    bx,by,tint=216,254,GREEN if off else CYAN
    pill(g,bx,by,60,22,7);rgba(g,tint,.32 if off else .10);g.fill_preserve()
    rgba(g,tint,.9);g.set_line_width(1.1);g.stroke()
    if off:
        g.move_to(bx+8,by+5);g.line_to(bx+17,by+11);g.line_to(bx+8,by+17);g.close_path();rgba(g,WHITE);g.fill()
    else:
        for dx in (8,14):g.rectangle(bx+dx,by+6,3,10)
        rgba(g,WHITE);g.fill()
    text(g,bx+22,by+4,'AVVIA' if off else 'PAUSA',10,WHITE,36)
    rows.append((bx-3,by-4,bx+63,by+26,PAUSE))
    return rows
