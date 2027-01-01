"""Coordinate logiche GDK per desktop XFCE esteso o singolo."""
from dataclasses import dataclass
from math import ceil

@dataclass(frozen=True)
class Screen:
    name:str
    x:int
    y:int
    width:int
    height:int
    primary:bool=False

def screens():
    from gi.repository import Gdk
    display=Gdk.Display.get_default()
    main=display.get_primary_monitor()
    outputs=[]
    for i in range(display.get_n_monitors()):
        monitor=display.get_monitor(i)
        r=monitor.get_geometry()
        # XFCE identifica i monitor con il connettore RandR, non il modello EDID.
        name=display.get_default_screen().get_monitor_plug_name(i)
        outputs.append(Screen(name or str(i),r.x,r.y,r.width,r.height,monitor==main))
    return outputs

def canvas(outputs):
    left=min(outputs,key=lambda m:m.x)
    right=max(outputs,key=lambda m:m.x+m.width)
    top=max(m.y for m in outputs)
    bottom=min(m.y+m.height for m in outputs)
    if len(outputs)==2 and left.x+left.width==right.x and bottom-top>=.72*max(left.height,right.height):
        return left.x,top,left.width+right.width,bottom-top
    primary=next((m for m in outputs if m.primary),outputs[0])
    return primary.x,primary.y,primary.width,primary.height

def arrange(outputs,c):
    x,y,width,height=canvas(outputs)
    margin=min(355,round(width*.103))
    right=max(10,round(width*.01))
    available=width-margin-right
    stacked=available<1530
    scale=min(available/(1870 if stacked else 2330),
              max(1,height-102)/(1250 if stacked else 870),
              min(width/3300,height/1080)**.46*c['Scala']/100)
    scale=max(.1,scale)
    top=max(42,round(height*.055))
    bottom=height-max(60,round(height*.055))
    center=width//2
    logo=max(margin+530*scale,min(center-410*scale,width-right-1650*scale))
    items=[(margin,top,480,174),(logo,top-9,820,154),
           (width-right-780*scale,top,780,399),
           (margin,bottom-260*scale,980,260)]
    if stacked:
        items[1]=(width-right-820*scale,top,820,154)
        items[2]=(width-right-780*scale,top+195*scale,780,399)
    cal=(width-right-820*scale,bottom-294*scale,820,294)
    if stacked:
        items[3]=(margin,bottom-260*scale,980,260)
    items.append(cal)
    boxes=[]
    for i,(px,py,a,b) in enumerate(items):
        w,h=ceil(a*scale),ceil(b*scale)
        if i<4:
            dx,dy=c.get('offsets',[[0,0]]*4)[i]
            px+=c['X']+dx
            py+=c['Y']+dy
        px=max(margin,min(width-w-right,round(px)))
        py=max(36,min(height-h-36,round(py)))
        boxes.append((x+px,y+py,w,h))
    return scale,boxes


def card_position(boxes,scale):
    """Scheda astronomica sotto l'orologio quando il ponte non entra."""
    x,y,a,h=boxes[0]
    net_x,net_y,_,net_h=boxes[2]
    cpu_x,cpu_y,_,_=boxes[3]
    cal_x,cal_y,_,_=boxes[4]
    w,h_card=ceil(796*scale),ceil(140*scale)
    top=y+h+ceil(20*scale)
    if x+w<=net_x and top+h_card<=min(cpu_y,cal_y):
        return x,top,w,h_card
    return x,min(cpu_y,cal_y)-ceil(160*scale),w,h_card


def side_panels(boxes,scale,radar_size,news_size):
    """Radar e notizie su monitor singolo, tra il riquadro della rete e il calendario.
    Restituisce (x,y,zoom) per ciascuno: uno sopra l'altro se ci stanno, altrimenti affiancati."""
    x,y,a,b=boxes[2]
    cal_x,cal_y,cal_w,_=boxes[4]
    rw,rh=radar_size
    nw,nh=news_size
    gap=ceil(14*scale)
    top=y+b+gap
    free=max(0,cal_y-gap-top)
    rz,nz=a/rw,cal_w/nw
    k=min(1,max(0,free-gap-2)/(rh*rz+nh*nz))
    if k>=.65:
        rz,nz=rz*k,nz*k
        below=top+int(rh*rz)+gap
        return ((x+a-int(rw*rz),top,rz),
                (cal_x+cal_w-int(nw*nz),below+max(0,cal_y-gap-below-int(nh*nz))//2,nz))
    rz,nz=min(rz,free/rh),min(nz,free/nh)
    news=(cal_x+cal_w-int(nw*nz),top+(free-int(nh*nz))//2,nz)
    return (min(x,news[0])-int(rw*rz)-gap,top,rz),news
