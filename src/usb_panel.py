"""Riquadro delle porte USB: quali prese ci sono, quali sono libere e, per penne e dischi, il modello 3D e lo spazio.

Il computer non sa quali porte del chip hanno davvero una presa: si parte dalle USB 3.0 e da quelle occupate,
e ogni presa nuova si impara (e si ricorda in ~/.config/orion-usb.json) la prima volta che ci si inserisce qualcosa."""
import glob,json,math,os,re,shutil,time
import cairo,gi
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
from gi.repository import Pango,PangoCairo
import holo

WIDTH,HEIGHT=384,158
CONFIG=os.path.expanduser('~/.config/orion-usb.json')
INK,AQUA,MINT,SKY,ICE,LILAC,GOLD=(246,249,250),(100,236,255),(122,255,209),(135,198,255),(185,209,229),(207,174,255),(255,215,132)
state={'sockets':[],'drives':[]}
_known=None

def read(path,default=''):
    try:
        with open(path,encoding='utf-8',errors='replace') as f:return f.read().strip()
    except OSError:return default

def controller(path):
    """Scheda e funzione PCI separate: le porte USB 1.1 e 2.0 della stessa presa stanno sulla stessa scheda."""
    found=re.findall(r'[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}\.[0-7]',path)
    return found[-1].rsplit('.',1)[0] if found else path

def kind_of(device):
    """Che cosa è collegato, dalle classi delle sue interfacce."""
    seen=set()
    for i in glob.glob(device+'/*:*'):
        seen.add((read(i+'/bInterfaceClass'),read(i+'/bInterfaceProtocol')))
    classes={c for c,_ in seen}
    if '08' in classes:return 'disco'
    if {('03','01'),('03','02')}<=seen:return 'ricevitore'
    if ('03','01') in seen:return 'tastiera'
    if ('03','02') in seen:return 'mouse'
    for code,name in (('0e','webcam'),('01','audio'),('07','stampante'),('e0','radio'),('09','hub'),('06','telefono')):
        if code in classes:return name
    return 'altro'

def ports(sys='/sys'):
    """{presa: {'usb3':bool, 'device':cartella o None}} per tutte le porte dei controller."""
    found={}
    for hub in glob.glob(sys+'/bus/usb/devices/usb*'):
        bus=hub.rsplit('usb',1)[1];fast=float(read(hub+'/speed','0') or 0)>=5000
        where=controller(os.path.realpath(hub))
        for port in glob.glob(f'{hub}/{bus}-0:1.0/usb{bus}-port*'):
            number=port.rsplit('port',1)[1]
            entry=found.setdefault(f'{where}/{number}',{'usb3':False,'device':None})
            entry['usb3']|=fast
            device=f'{sys}/bus/usb/devices/{bus}-{number}'
            if os.path.isdir(device):entry['device']=os.path.realpath(device)
    return found

def mounts(table='/proc/mounts'):
    out={}
    for line in read(table).splitlines():
        parts=line.split()
        if len(parts)>1 and parts[0].startswith('/dev/'):
            out.setdefault(os.path.realpath(parts[0]),parts[1].encode().decode('unicode_escape').encode('latin1').decode('utf-8','replace'))
    return out

def drives(device,sys='/sys',table='/proc/mounts'):
    """I dischi con un supporto dentro che appartengono a questo dispositivo USB."""
    out=[];mounted=mounts(table)
    for block in sorted(glob.glob(sys+'/block/sd*')):
        if not os.path.realpath(block).startswith(device+os.sep):continue
        size=int(read(block+'/size','0') or 0)*512
        if not size:continue                              # lettore di schede vuoto
        name=os.path.basename(block)
        parts=[os.path.basename(p) for p in glob.glob(f'{block}/{name}*')] or [name]
        used=total=0;where=''
        for part in sorted(parts):
            point=mounted.get('/dev/'+part)
            if not point:continue
            try:u=shutil.disk_usage(point)
            except OSError:continue
            used+=u.used;total+=u.total;where=where or point
        label=os.path.basename(where) if where else ''
        if not label or re.fullmatch(r'[0-9A-Fa-f-]{8,}',label):
            label=' '.join((read(device+'/manufacturer')+' '+read(device+'/product')).split()) or 'Disco USB'
        out.append({'name':label,'size':size,'used':used,'total':total,'stick':read(block+'/removable')=='1'})
    return out

def load(path=CONFIG):
    try:
        with open(path,encoding='utf-8') as f:return [str(k) for k in json.load(f)['prese']]
    except (OSError,ValueError,KeyError,TypeError):return []

def save(keys,path=CONFIG):
    try:
        os.makedirs(os.path.dirname(path),exist_ok=True)
        with open(path,'w',encoding='utf-8') as f:json.dump({'prese':keys},f)
    except OSError as error:print('usb:',error,flush=True)

def scan(sys='/sys',table='/proc/mounts',config=CONFIG):
    global _known
    if _known is None:_known=load(config)
    found=ports(sys);disks=[];changed=False
    for key,port in sorted(found.items()):
        device=port['device']
        inside=device and read(device+'/removable')=='fixed'
        if (port['usb3'] or (device and not inside)) and key not in _known:
            _known.append(key);changed=True
    if changed:save(_known,config)
    sockets=[]
    for key in sorted((k for k in _known if k in found),key=lambda k:(not found[k]['usb3'],k)):
        device=found[key]['device']
        what=kind_of(device) if device else None
        mine=drives(device,sys,table) if what=='disco' else []
        if device and what=='disco' and read(device+'/idVendor')=='048d':what,mine='schede',mine   # lettore di schede interno
        if what=='schede' and not mine and read(device+'/removable')=='fixed':continue
        disks+=mine
        if what=='disco' and mine and all(d['stick'] for d in mine):what='penna'
        sockets.append({'key':key,'usb3':found[key]['usb3'],'kind':what})
    for port in found.values():                            # dischi dietro un hub: non occupano una presa nuova
        device=port['device']
        if device and kind_of(device)=='hub':
            for child in glob.glob(device+'/*-*.*'):
                if ':' not in os.path.basename(child):disks+=drives(os.path.realpath(child),sys,table)
    state['sockets'],state['drives']=sockets,disks
    return state

def current(now=None):
    """Con più dischi, uno alla volta, 5 secondi ciascuno."""
    d=state['drives']
    return d[int((time.time() if now is None else now)/5)%len(d)] if d else None

def signature():
    return (tuple((s['key'],s['kind']) for s in state['sockets']),tuple((d['name'],d['used'],d['total']) for d in state['drives']),
            int(time.time()/5) if len(state['drives'])>1 else 0)

AREA=holo.area(70,98,40)

def text(g,x,y,value,size,rgb=INK,limit=240,mono=False,align=0):
    layout=PangoCairo.create_layout(g)
    desc=Pango.FontDescription('JetBrains Mono Bold' if mono else 'Noto Sans Display Semi-Condensed Bold')
    desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc);layout.set_text(value,-1)
    layout.set_width(int(limit*Pango.SCALE));layout.set_ellipsize(Pango.EllipsizeMode.END)
    if align:x-=layout.get_pixel_size()[0]*align
    g.set_source_rgb(*(v/255 for v in rgb));g.move_to(x,y);PangoCairo.show_layout(g,layout)

def gigabytes(value):
    return f'{value/1e12:.1f} TB' if value>=1e12 else f'{value/1e9:.1f} GB' if value>=1e9 else f'{value/1e6:.0f} MB'

def socket(g,x,y,w,s):
    """Una presa con la sua versione: 3.0 su fondo blu, 2.0 su fondo grigio; illuminata se occupata."""
    busy=s['kind'] is not None
    tone=[v/255 for v in (AQUA if busy else (150,175,200))]
    g.new_path();g.rectangle(x,y-2,w,17)
    g.set_source_rgba(*((.08,.42,.95,.95) if s['usb3'] else (.34,.41,.52,.75)));g.fill_preserve()
    g.set_source_rgba(*tone,1 if busy else .45);g.set_line_width(1.6 if busy else 1);g.stroke()
    text(g,x+w/2,y-.5,'3.0' if s['usb3'] else '2.0',10.5,INK,w,True,.5)
    names={'penna':'penna','disco':'disco','schede':'schede','tastiera':'tast.','mouse':'mouse','ricevitore':'radio','webcam':'video',
           'audio':'audio','stampante':'stampa','radio':'radio','hub':'hub','telefono':'tel.','altro':'usb'}
    text(g,x+w/2,y+17,names[s['kind']] if busy else 'libera',9.5,AQUA if busy else MINT,w+6,True,.5)

def draw_content(g,light,now=None):
    """Tutto quello che sta sopra il fondo del riquadro (escluso il modello che si muove)."""
    sockets=state['sockets'];free=sum(1 for s in sockets if s['kind'] is None)
    text(g,366,21,f'{free} libere' if free!=1 else '1 libera',15,MINT if free else GOLD,140,True,1)
    disk=current(now)
    ratio=disk['used']/disk['total'] if disk and disk['total'] else 0
    for value,rgb in ((1,(42,61,79)),(ratio,GOLD)):
        if value:
            g.new_path();g.arc(70,98,42,-math.pi/2,-math.pi/2+value*math.tau)
            g.set_source_rgb(*(v/255 for v in rgb));g.set_line_width(7);g.stroke()
    holo.halo(g,70,98,39,GOLD if disk else AQUA,light)
    if disk:
        text(g,128,48,disk['name'],17,INK,238)
        if disk['total']:
            free_space=disk['total']-disk['used']
            text(g,128,71,('Penna · ' if disk['stick'] else 'Disco · ')+f'{gigabytes(free_space)} liberi su {gigabytes(disk["total"])}',13,GOLD,238)
        else:
            text(g,128,71,('Penna' if disk['stick'] else 'Disco')+f' · {gigabytes(disk["size"])} · non montato',13,LILAC,238)
    else:
        text(g,128,52,'Nessuna penna o disco',16,ICE,238)
        text(g,128,73,'inseriscine uno per vederlo in 3D',11.5,SKY,238)
    shown=sockets[:12]
    rows=1 if len(shown)<=6 else 2
    per=6
    for i,s in enumerate(shown):
        row,col=divmod(i,per)
        top=100+row*28 if rows==2 else 108
        socket(g,130+col*40,top-(6 if rows==2 else 0),30,s)

def draw(window,g,light):
    """Testi, prese e linea verso la memoria si rifanno solo se cambia qualcosa; il modello a ogni fotogramma."""
    scale=g.get_matrix().xx
    key=(scale,light,signature())
    if getattr(window,'content_key',None)!=key:
        surface=g.get_target().create_similar(cairo.CONTENT_COLOR_ALPHA,math.ceil((WIDTH+13)*scale),math.ceil(HEIGHT*scale))
        b=cairo.Context(surface);b.scale(scale,scale)
        draw_content(b,light)
        b.set_source_rgba(185/255,209/255,229/255,min(1,light));b.set_line_width(3)      # collegamento con la memoria
        b.move_to(WIDTH,82);b.line_to(WIDTH+12,82);b.stroke()
        window.content_key,window.content=key,surface
    g.save();g.identity_matrix();g.set_source_surface(window.content,0,0);g.paint();g.restore()
    draw_model(g,light)

def draw_model(g,light):
    disk=current()
    if disk:holo.draw(g,'usb-penna' if disk['stick'] else 'usb-disco',70,98,39,light,10)
    else:holo.draw(g,'usb-vuoto',70,98,40,light,12)                # una penna che entra nella presa
