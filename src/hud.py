from orion_type import write
import glass,clock_panel,holo
import datetime,math,cairo,gi
from functools import lru_cache
from io import BytesIO
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango,PangoCairo
from calendar_manager import aggiorna
from network_monitor import history,connection
import meteo,quadrante
from system_monitor import host,kernel,distro,model
ice=(185,209,229)
ink=(246,249,250)
amber=(255,190,115)
aqua=(100,236,255)
mint=(122,255,209)
lilac=(207,174,255)
gold=(255,215,132)
peach=(255,173,136)
sky=(135,198,255)
rose=(255,166,209)
titles={'ORA':sky,'DESKTOP':ice,'MEMORIA':aqua,'DISCO':gold,
        'RETE':mint,'PORTE':mint,'CARICO':sky,'CORE':lilac,'STATO':aqua}

@lru_cache(maxsize=12)
def frame(w,h):
    stream=BytesIO()
    aggiorna.orion_frame(w,h,ice).save(stream,'PNG')
    stream.seek(0)
    return cairo.ImageSurface.create_from_png(stream)

def core_color(percent,warning):
    if percent>=warning:return (255,85,87)
    if percent>=50:return (255,226,76)
    return (77,242,142)

@lru_cache(maxsize=14)
def thumbnail(path):
    from PIL import Image
    if not hasattr(Image,'Resampling'):Image.Resampling=Image                 # Pillow < 9.1 (Slackware 15)
    # Campo quadrato centrato sul corpo celeste, più ampio per gli anelli.
    field={7:1.55,10:1.95,11:1.38,12:1.3,13:2.05,14:1.4}.get(int(path.name[:2]),1.06)
    with Image.open(path) as source:
        x,y=source.width/2,source.height/2
        r=y*field
        crop=source.crop((x-r,y-r,x+r,y+r)).resize((192,192),Image.Resampling.LANCZOS)
        stream=BytesIO()
        crop.save(stream,'PNG')
        stream.seek(0)
        return cairo.ImageSurface.create_from_png(stream)

@lru_cache(maxsize=2)
def calendar_face(day):
    panel,_=aggiorna.deep_space_calendar(day,aggiorna.holiday(day),42)
    stream=BytesIO()
    panel.save(stream,'PNG')
    stream.seek(0)
    return cairo.ImageSurface.create_from_png(stream)

SEGMENTS=20

def load_text(g,value,name,tone):
    """Sotto l'anello: la percentuale in cifre luminose come l'orologio e il processore, centrati."""
    for weight,alpha in ((5.6,.10),(3.6,.22),(2.1,1)):
        write(g,120,197,value,27,6,tone,weight,alpha)
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('Noto Sans Display Semi-Condensed Bold');desc.set_absolute_size(13*Pango.SCALE)
    layout.set_font_description(desc);layout.set_text(name,-1)
    layout.set_width(196*Pango.SCALE);layout.set_ellipsize(Pango.EllipsizeMode.END)
    width=layout.get_pixel_size()[0]
    g.set_source_rgb(*(v/255 for v in lilac));g.move_to(120-width/2,231);PangoCairo.show_layout(g,layout)
    side=(208-width)/2-8                                   # due filetti ai lati del nome
    if side>6:
        for x in (16,224-side):
            g.rectangle(x,240,side,1);g.set_source_rgba(*(v/255 for v in lilac),.45);g.fill()

def core_bars(g,text,cores,c):
    """Un indicatore a LED per ogni core: il colore dice quanto è carico."""
    spacing=170/max(1,len(cores))
    high=max(3,min(17,spacing*.62))
    size=16 if spacing>=18 else max(9,spacing)
    for i,v in enumerate(cores):
        mid=60+spacing*i+spacing/2-2
        tone=core_color(round(v),c['warning'][0])
        rgb=[n/255 for n in tone]
        text(274,mid-size*.68,f'Core {i}',size,sky,70)
        g.new_path();g.rectangle(341,mid-high/2-2,146,high+4)             # sede scura della barra
        g.set_source_rgba(.01,.05,.10,.55);g.fill_preserve()
        g.set_source_rgba(.62,.75,.90,.22);g.set_line_width(1);g.stroke()
        lit=min(SEGMENTS,math.ceil(v*SEGMENTS/100-.2)) if v>=1 else 0
        for k in range(SEGMENTS):
            x=344+k*7
            if k<lit:
                shine=cairo.LinearGradient(0,mid-high/2,0,mid+high/2)
                shine.add_color_stop_rgb(0,*(min(1,n*.45+.55) for n in rgb))
                shine.add_color_stop_rgb(.38,*rgb)
                shine.add_color_stop_rgb(1,*(n*.55 for n in rgb))
                g.rectangle(x-1,mid-high/2-1,7,high+2);g.set_source_rgba(*rgb,.20);g.fill()
                g.rectangle(x,mid-high/2,5,high);g.set_source(shine);g.fill()
            else:
                g.rectangle(x,mid-high/2,5,high);g.set_source_rgba(.50,.65,.85,.13);g.fill()
        value=f'{round(v)}%'
        text(541-len(value)*size*.6,mid-size*.68,value,size,tone,60)

def panels(window,g,c,items):
    """Fondo dei riquadri (vetro, cornice, titolo): si rifà solo se cambia qualcosa."""
    scale=g.get_matrix().xx
    key=(items,scale,c['Opacità'],glass.key())
    if getattr(window,'layer_key',None)!=key:
        width=math.ceil(max(x+w for x,_,w,_,_ in items)*scale)
        height=math.ceil(max(y+h for _,y,_,h,_ in items)*scale)
        surface=g.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,width,height)
        b=cairo.Context(surface);b.scale(scale,scale)
        for x,y,w,h,title in items:
            glass.under(b,x,y,w,h)
            b.set_source_surface(frame(w,h),x,y)
            b.paint_with_alpha(c['Opacità']/85 if c['Opacità']<=85 else 1)
            layout=PangoCairo.create_layout(b)
            desc=Pango.FontDescription('JetBrains Mono Bold' if len(title)<=17 else 'Noto Sans Display Semi-Condensed Bold')
            desc.set_absolute_size(21*Pango.SCALE)
            layout.set_font_description(desc);layout.set_text(title,-1)
            layout.set_width((w-50)*Pango.SCALE);layout.set_ellipsize(Pango.EllipsizeMode.END)
            b.set_source_rgb(*(v/255 for v in titles.get(title.split()[0],ice)))
            b.move_to(x+34,y+19);PangoCairo.show_layout(b,layout)
        window.layer_key,window.layer=key,surface
    g.save();g.identity_matrix();g.set_source_surface(window.layer,0,0);g.paint();g.restore()

def draw(window,g,data,c):
    cores,cpu,ram,disk,temp,level,up,dev,(gpu_name,gpu_temp)=data
    now=datetime.datetime.now()
    g.scale(c['Scala']/100,c['Scala']/100)
    def color(rgb,alpha=1):
        g.set_source_rgba(*(v/255 for v in rgb),alpha)
    def line(points,rgb=ice,size=1,opacity=1):
        g.new_path()
        for p in points:g.line_to(*p)
        color(rgb,opacity*c['Luce']/100)
        g.set_line_width(size)
        g.stroke()
    def text(x,y,value,size=20,rgb=ink,limit=800,bold=True):
        layout=PangoCairo.create_layout(g)
        desc=Pango.FontDescription('JetBrains Mono Bold' if size<=21 and len(value)<=17 else 'Noto Sans Display Semi-Condensed Bold')
        desc.set_absolute_size(size*Pango.SCALE)
        layout.set_font_description(desc)
        layout.set_text(value,-1)
        layout.set_width(limit*Pango.SCALE)
        layout.set_ellipsize(Pango.EllipsizeMode.END)
        color(rgb)
        g.move_to(x,y)
        PangoCairo.show_layout(g,layout)
    def ring(x,y,r,value,tone,label=True):
        for v,col in [(100,(42,61,79)),(value,tone)]:
            color(col)
            g.set_line_width(7)
            g.new_path()
            g.arc(x,y,r,-math.pi/2,math.pi*(v/50-.5))
            g.stroke()
        for i in range(24):
            a=i*math.pi/12
            line([(x+math.cos(a)*f,y+math.sin(a)*f) for f in (r+7,r+12)],ice,1,.65)
        if label:
            height=21 if r>50 else 14
            write(g,x,y-height/2,f'{value:.0f}%',height,4,tone)
    def beam(points):
        line(points,(3,15,27),7,.8)
        line(points,(92,183,240),5,.18)
        line(points,ice,1.65)
    def star(x,y,r):
        for factor,alpha in ((4,.045),(2,.18),(1,.95)):
            g.new_path()
            g.arc(x,y,r*factor,0,math.tau)
            color(ice,alpha*c['Luce']/100)
            g.fill()
        line([(x-r*3,y),(x+r*3,y)],ink,1)
        line([(x,y-r*3),(x,y+r*3)],ink,1)
    if window.kind==7:
        glass.under(g,0,0,820,294)
        g.set_source_surface(calendar_face(now.date()),0,0)
        g.paint()
        return True
    if window.kind==6:
        screen=g
        scale=g.get_matrix().xx
        span,center,start,base,end=window.route
        body=window.body.stem.split('_')[1]
        key=(scale,c['Opacità'],c['Luce'],glass.key(),glass.view.get('origin'),window.route,window.body,window.astro,now.date())
        if getattr(window,'content_key',None)!=key:
            surface=screen.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(span*scale),math.ceil((base+90)*scale+abs(end-base)*scale))
            g=cairo.Context(surface);g.scale(scale,scale)
            span,center,start,base,end=window.route
            for edge,y,d in ((0,start,1),(span,end,-1)):
                length=abs(center-edge)
                gap=length-398
                if gap<1:continue
                shoulder=min(gap*.42,abs(y-base)+112)
                def rail(points,col=ice,size=1,opacity=1):
                    line([(edge+d*x,v) for x,v in points],col,size,opacity)
                beam([(edge,y),(edge+d*max(0,shoulder-abs(y-base)),y),
                      (edge+d*shoulder,base),(center-d*398,base)])
                rail([(0,y),(min(38,gap*.25),y)],ink,4)
                if gap>185:
                    for i in range(4):
                        t=48+i*10
                        rail([(t,y+5),(t+7,y-5)],ice,3,1-.16*i)
                    star(edge+d*shoulder,base,3)
                    rail([(gap-47,base-8),(gap-38,base-17),(gap-5,base-17)],ice,1.5)
                if gap>360:
                    rail([(shoulder+21,base+12),(shoulder+33,base+24),
                          (gap-67,base+24),(gap-43,base)],ice,1.2,.78)
                    rail([(shoulder+37,base+17),(shoulder+99,base+17)],ice,3)
                    for i in range(7):
                        t=gap-80-i*9
                        rail([(t,base+18),(t+3,base+12)],ice,1.6,.8-i*.05)
            name,kind,distance=window.astro
            left=center-398
            top=base-69
            glass.under(g,left,top,796,138)
            g.set_source_surface(frame(796,138),left,top)
            g.paint_with_alpha(min(1,c['Opacità']/85))
            text(left+35,top+18,'OGGETTO CELESTE',16,ice,292)
            text(left+33,top+38,name,26 if len(name)>12 else 33,gold,294)
            text(left+34,top+90,kind,18,aqua,293)
            text(center+76,top+19,'DISTANZA DALLA TERRA',17,ice,295)
            text(center+76,top+51,distance,22 if len(distance)>21 else 24,mint,299)
            text(center+76,top+93,'NASA  /  HUBBLE' if 'Galassia' in kind else 'STIMA ORBITALE  ·  '+now.strftime('%d.%m.%Y'),15,sky,293)
            g.save()
            g.translate(center,base)
            g.new_path()
            g.arc(0,0,51,0,math.tau)
            color((3,12,22),.89)
            g.fill()
            for radius,angle,extent,thick in [(51,0,math.tau,1.6),(45,.28,2.1,3),(45,3.42,2.1,3),(57,4.14,1.15,1)]:
                g.new_path()
                g.arc(0,0,radius,angle,angle+extent)
                color(ice,.93)
                g.set_line_width(thick)
                g.stroke()
            for i in range(36):
                a=math.tau*i/36
                line([(math.cos(a)*r,math.sin(a)*r) for r in (53,60 if i%3==0 else 56)],ice,1,.75)
            if body not in holo.SPIN:
                g.save()                                           # galassie: immagine ferma
                g.new_path()
                g.arc(0,0,42,0,math.tau)
                g.clip()
                g.scale(84/192,84/192)
                g.set_source_surface(thumbnail(window.body),-96,-96)
                g.get_source().set_filter(cairo.FILTER_BEST)
                g.paint()
                g.restore()
            g.restore()
            window.content_key,window.content=key,surface
            g=screen
        g.save();g.identity_matrix();g.set_source_surface(window.content,0,0);g.paint();g.restore()
        holo.planet(g,body,center,base,1)
        return True
    if window.kind>=4:
        span,start,end=window.route
        mid=(start+end)/2-32
        inset=min(span*.28,abs(start-end)/2+98)
        points=[(0,start),(inset-abs(start-mid),start),(inset,mid),
                (span-inset,mid),(span-inset+abs(end-mid),end),(span,end)]
        beam(points)
        for x,y,direction in [(0,start,1),(span,end,-1)]:
            line([(x,y),(x+direction*22,y)],ink,4)
            for i in range(3):
                pos=x+direction*(30+i*8)
                line([(pos,y+4),(pos+direction*5,y-4)],ice,2)
        center=span/2
        if span>380:
            for x,direction in [(inset,1),(span-inset,-1)]:
                star(x,mid,2.5)
                line([(x+direction*15,mid-7),(x+direction*23,mid-15),(x+direction*85,mid-15)],ice,1,.8)
                line([(x+direction*25,mid-10),(x+direction*47,mid-10)],ink,2)
        line([(center-33,mid),(center-23,mid+10),(center+23,mid+10),(center+33,mid)],ice,1.3)
        line([(center-12,mid+5),(center+12,mid+5)],ink,3)
        return True
    if window.kind==0:
        panels(window,g,c,((0,0,480,174,'ORA LOCALE'),))
        clock_panel.draw(g,c)
    elif window.kind==1:
        panels(window,g,c,((0,0,820,154,'DESKTOP SYSTEM'),))
        screen=g
        scale=g.get_matrix().xx
        light=min(1,c['Luce']/100+.1)
        key=(scale,c['Luce'],host,distro,kernel,meteo.feed.version if meteo.feed else 0)
        if getattr(window,'content_key',None)!=key:
            surface=screen.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(820*scale),math.ceil(154*scale))
            g=cairo.Context(surface);g.scale(scale,scale)
            text(268,15,host,30,mint,322)
            text(268,62,distro,19,lilac,322)
            text(268,97,kernel,19,sky,322)
            line([(250,24),(250,129)],ice,1,.55)
            window.content_key,window.content=key,surface
            g=screen
        g.save();g.identity_matrix();g.set_source_surface(window.content,0,0);g.paint();g.restore()
        meteo.animate(g,light)
        holo.logo(g,light)
    elif window.kind==2:
        panels(window,g,c,((0,0,384,158,'MEMORIA RAM'),(396,0,384,158,'DISCO   /'),(263,170,517,229,'RETE    /    '+dev)))
        screen=g
        scale=g.get_matrix().xx
        key=(id(data),scale,c['Luce'])
        if getattr(window,'content_key',None)!=key:
            surface=screen.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(780*scale),math.ceil(399*scale))
            g=cairo.Context(surface);g.scale(scale,scale)
            line([(384,82),(396,82)],ice,3)
            for x,m in [(0,ram),(396,disk)]:
                ring(x+70,98,42,m.percent,mint if x==0 else peach,False)
                holo.halo(g,x+70,98,39,mint if x==0 else peach,min(1,c['Luce']/100+.1))
                text(x+302,21,f'{m.percent:.0f}%',21,mint if x==0 else peach)
                text(x+128,57,f'{m.used/1e9:.1f} / {m.total/1e9:.1f} GB',24,ink if x==0 else gold)
                line([(x+130,101),(x+345,101)],ice,6,.22)
                line([(x+130,101),(x+130+2.15*m.percent,101)],ice,6)
                text(x+129,110,f'Liberi {m.free/1e9:.1f} GB',16,sky if x==0 else lilac)
            for h,y,name,col in zip(history,[221,301],['RX','TX'],[(77,242,142),(255,85,87)]):
                value='N/D' if not h else (f'{h[-1]/1000:.2f} MB/s' if h[-1]>=1000 else f'{h[-1]:.1f} KB/s')
                text(430,y,name+'     '+value,18,col)
                for i in range(4):line([(430,y+29+i*13),(748,y+29+i*13)],ice,1,.2)
                peak=max(1,max(h,default=0))
                line([(748-3.55*i,y+68-39*v/peak) for i,v in enumerate(reversed(h))],col,2)
            holo.halo(g,350,288,68,mint,min(1,c['Luce']/100+.1))
            window.content_key,window.content=key,surface
            g=screen
        g.save();g.identity_matrix();g.set_source_surface(window.content,0,0);g.paint();g.restore()
        light=min(1,c['Luce']/100+.1)
        traffic=sum(h[-1] for h in history if h)           # KB/s: più passa roba, più corrono impulsi e LED
        kind,label=connection(dev)                         # porta Ethernet oppure antenne Wi-Fi
        holo.draw(g,kind,350,288,68,light,0 if label=='NESSUNA RETE' else 3+min(13,math.log10(1+traffic)*4))
        text(350-len(label)*4.2,361,label,14,mint)
        holo.draw(g,'ram',70,98,39,light,8)
        holo.draw(g,'disk',466,98,40,light,8)
    else:
        panels(window,g,c,((0,0,240,260,'CARICO CPU'),(252,0,310,260,'CORE LOGICI'),(574,0,406,260,'STATO SISTEMA')))
        tone=aqua if cpu<c['warning'][0] else amber if cpu<c['critical'][0] else (255,105,92)
        screen=g
        scale=g.get_matrix().xx
        key=(id(data),scale,c['Luce'])
        if getattr(window,'content_key',None)!=key:
            surface=screen.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil(980*scale),math.ceil(260*scale))
            g=cairo.Context(surface);g.scale(scale,scale)
            for edge in (240,562):
                line([(edge,130),(edge+12,130)],ice,3)
            ring(120,122,62,cpu,tone,False)
            holo.halo(g,120,122,60,tone,min(1,c['Luce']/100+.1))
            load_text(g,f'{cpu:.0f}%',model.upper(),tone)
            core_bars(g,text,cores,c)
            state=['OPTIMAL','WARNING','CRITICAL'][level]
            text(948-len(state)*11,18,state,18,[(140,238,191),amber,(255,105,92)][level])
            # due strumenti da cruscotto: temperatura di CPU e GPU
            light=min(1,c['Luce']/100+.1)
            quadrante.draw(g,676,148,96,0,temp,' '.join(model.split()[-2:]),light)
            quadrante.draw(g,878,148,96,1,gpu_temp,gpu_name.replace('NVIDIA','').replace('GeForce','').strip(),light)
            text(777-len('UPTIME '+up)*3.6,234,'UPTIME '+up,12,gold,150)   # al centro tra i due quadranti
            window.content_key,window.content=key,surface
            g=screen
        g.save();g.identity_matrix();g.set_source_surface(window.content,0,0);g.paint();g.restore()
        light=min(1,c['Luce']/100+.1)
        holo.draw(g,'cpu',120,122,60,light,4+cpu/100*12)
    return True
