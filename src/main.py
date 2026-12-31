import os,sys,fcntl,signal
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,GLib
import layout,astronomy,cairo,hud,system_monitor,network_monitor,wallpaper_manager as wall

control='--control' in sys.argv
preview='--preview' in sys.argv
if preview:os.environ['ORION_TEST']='isolated'
lock=open('logs/control.pid' if control else ('logs/scheduler.pid' if os.environ.get('ORION_TEST')=='isolated' else 'logs/hud.pid'),'a+')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:sys.exit()
lock.seek(0)
lock.truncate()
lock.write(str(os.getpid()))
lock.flush()
from settings import load
from rotation import refresh
c=load()
if control:
    import control as center
    center.open_center()
else:
    windows=[]
    def render(w,g):
        g.set_operator(cairo.OPERATOR_SOURCE)
        g.set_source_rgba(0,0,0,0)
        g.paint()
        g.set_operator(cairo.OPERATOR_OVER)
        return hud.draw(w,g,data,c)
    def tick():
        global data,c
        c=load()
        if not preview:
            try:refresh(c)
            except Exception as error:print(error,flush=True)
        data=(*system_monitor.read(c),network_monitor.sample(),system_monitor.gpu())
        monitors=layout.screens()
        signature=tuple(monitors)
        if not preview and wall.state.exists() and signature!=getattr(tick,"last",None):
            try:
                from settings import transaction
                with transaction() as current:
                    pending=current['queue']
                    wall.change(current,0)
                    current['queue']=pending
            except Exception as error:
                print(error,flush=True)
            else:
                tick.last=signature
        elif not wall.state.exists():
            tick.last=signature
        scale,boxes=layout.arrange(monitors,c)
        c['Scala']=scale*100
        ox,oy,width,height=layout.canvas(monitors)
        active=preview or wall.state.exists()
        if not active and len(monitors)==2 and width>=3200:
            x,y,a,b=boxes[2]
            boxes[2]=(x,oy+int(height*.415),a,b)
        for w,(x,y,a,b) in zip(windows[:4]+[windows[7]],boxes):
            w.resize(a,b)
            w.move(x,y)
            w.set_visible(c['HUD'] if w.kind!=7 else active and c['Calendario'])
            w.queue_draw()
        for w,(left,right) in zip(windows[4:6],[(0,1),(1,2)]):
            x,y,a,_=boxes[left]
            end,z,_,_=boxes[right]
            span=end-x-a
            show=c['HUD'] and span>115*scale and abs(y-z)<100*scale
            w.set_visible(show)
            if show:
                base=min(y,z)+int(40*scale)
                w.move(x+a,base)
                w.resize(span,abs(y-z)+int(120*scale))
                w.route=(span/scale,(y-base)/scale+82,(z-base)/scale+82)
                w.queue_draw()
        bridge=windows[6]
        bridge.set_visible(c['HUD'] and active)
        if c['HUD'] and active:
            bridge.body=wall.files[6 if preview else c['index']]
            bridge.astro=astronomy.info(bridge.body)
            x,y,a,h=boxes[3]
            x+=a
            target,z,_,cal_height=boxes[4]
            center=ox+width//2
            start=y+h//2
            end=z+cal_height//2
            base=(start+end)//2
            if min(center-x,target-center)>455*scale and abs(start-end)<150*scale and c['Calendario']:
                top=min(start,end)-int(78*scale)
                bridge.move(x,top)
                bridge.resize(target-x,abs(start-end)+int(156*scale))
                bridge.route=tuple(v/scale for v in (target-x,center-x,start-top,base-top,end-top))
            else:
                bridge.move(center-int(398*scale),min(y,z)-int(160*scale))
                bridge.resize(int(796*scale)+1,int(140*scale)+1)
                bridge.route=(796,398,70,70,70)
            bridge.queue_draw()
        return True
    for i in range(8):
        w=Gtk.Window()
        w.kind=i
        w.set_visual(w.get_screen().get_rgba_visual())
        w.set_app_paintable(True)
        w.set_decorated(False)
        w.set_accept_focus(False)
        w.set_skip_taskbar_hint(True)
        w.set_skip_pager_hint(True)
        w.set_keep_below(True)
        w.stick()
        w.connect('draw',render)
        w.realize()
        w.get_window().set_pass_through(True)
        windows.append(w)
    tick()
    GLib.timeout_add(1000,tick)
    if preview:
        def capture():
            from PIL import Image
            wall.compose(wall.files[6],False,'logs/preview.jpg',Gdk.get_default_root_window().get_geometry()[2:])
            im=Image.open('logs/preview.jpg')
            for w in windows:
                if not w.get_visible():continue
                s=cairo.ImageSurface(cairo.FORMAT_ARGB32,*w.get_size())
                render(w,cairo.Context(s))
                s.write_to_png('logs/panel.png')
                panel=Image.open('logs/panel.png')
                im.paste(panel,tuple(w.get_position()),panel)
            im.save('Anteprima.png')
            Gtk.main_quit()
        GLib.timeout_add(2300,capture)
GLib.unix_signal_add(0,signal.SIGTERM,Gtk.main_quit)
Gtk.main()
