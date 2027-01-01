import os,sys,fcntl,signal,time,ctypes
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,GLib
import layout,astronomy,cairo,hud,system_monitor,network_monitor,wallpaper_manager as wall

try:
    libc=ctypes.CDLL(None)
    libc.mallopt(-8,2)                                     # due sole riserve di memoria per i thread
    trim=libc.malloc_trim                                  # restituisce al sistema la memoria liberata
except (OSError,AttributeError):
    trim=lambda _:None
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
    import usb_panel,threat_monitor,radar_panel,radar_detail,radar_siren,glass,clock_panel,holo,news_panel,meteo
    news=news_panel.Feed().start()
    weather=meteo.start()
    try:
        gi.require_version('Wnck','3.0')
        from gi.repository import Wnck
        desktop=Wnck.Screen.get_default()
    except (ImportError,ValueError):desktop=None
    covered=[]                                             # finestre a schermo intero o ingrandite: sotto non si anima
    siren=radar_siren.Siren()
    radar_panel.siren_on=siren.enabled
    threats=threat_monitor.Monitor().start()
    def where(w):
        # posizione ricordata: chiederla al server grafico a ogni fotogramma costava metà del lavoro
        return getattr(w,'origin',None) or w.get_position()
    def moved(w,event):
        # l'evento arriva anche quando non cambia niente: si richiede la posizione solo se è diversa
        seen=(event.x,event.y,event.width,event.height)
        if seen!=getattr(w,'seen',None):
            w.seen,w.origin,w.extent=seen,w.get_position(),w.get_size()
        return False
    def render(w,g):
        g.set_operator(cairo.OPERATOR_SOURCE)
        g.set_source_rgba(0,0,0,0)
        g.paint()
        g.set_operator(cairo.OPERATOR_OVER)
        glass.view['origin']=tuple(where(w))
        if w.kind==10:
            g.scale(c['Scala']/100,c['Scala']/100)
            hud.panels(w,g,c,((0,0,usb_panel.WIDTH,usb_panel.HEIGHT,'PORTE USB'),))
            light=min(1,c['Luce']/100+.1)
            usb_panel.draw(w,g,light)
            return True
        if w.kind==8:
            radar_panel.draw(g,threats.snapshot(),c,w.zoom)
            return True
        if w.kind==9:
            news_panel.draw(w,g,news.snapshot(),c,w.zoom)
            return True
        return hud.draw(w,g,getattr(w,'data',data),c)
    ticks=[0]
    def fullscreen():
        if desktop is None:return []
        desktop.force_update()
        space=desktop.get_active_workspace()
        return [w.get_geometry() for w in desktop.get_windows()
                if (w.is_fullscreen() or w.is_maximized()) and not w.is_minimized() and space and w.is_on_workspace(space)]
    def hidden(window):
        """Vero se una finestra a schermo intero o ingrandita lo copre del tutto."""
        if not covered:return False
        x,y=where(window);w,h=getattr(window,'extent',None) or window.get_size()
        return any(a<=x and b<=y and x+w<=a+cw and y+h<=b+ch for a,b,cw,ch in covered)
    def tick():
        global data,c
        ticks[0]+=1
        if ticks[0]%20==5:trim(0)
        covered[:]=fullscreen()
        c=load()
        if not preview:
            try:refresh(c)
            except Exception as error:print(error,flush=True)
        data=(*system_monitor.read(c),network_monitor.sample(),system_monitor.gpu())
        monitors=layout.screens()
        if not preview:
            siren.check(threats.snapshot())
            glass.update(monitors,layout.canvas(monitors),wall.state.exists())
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
        look=(c['Opacità'],c['Luce'],c['Scala'],glass.key()[1])
        def redraw(w,*content):
            """Ridisegna solo se il contenuto è cambiato (e comunque ogni minuto)."""
            signature=(look,tuple(where(w)),content,int(time.time())//60)
            if signature!=getattr(w,'drawn',None):
                w.drawn=signature
                w.queue_draw()
        for w,(x,y,a,b) in zip(windows[:4]+[windows[7]],boxes):
            w.resize(a,b)
            w.move(x,y)
            w.set_visible(c['HUD'] if w.kind!=7 else active and c['Calendario'])
            if w.kind in (1,7):redraw(w,a,b,time.strftime('%x'),weather.version if w.kind==1 else 0)   # cambiano di rado
            elif w.kind==0 or ticks[0]%2==0 or not hasattr(w,'layer'):       # misure ogni 2 secondi
                w.data=data
                w.queue_draw()
        # porte USB: a sinistra della memoria, se c'è posto
        usb=windows[10]
        mx,my,_,_=boxes[2]
        left_of=mx-int((usb_panel.WIDTH+12)*scale)
        room=bool(c['HUD']) and left_of>=boxes[1][0]+boxes[1][2]
        usb.set_visible(room)
        if room:
            if ticks[0]%2==1:usb_panel.scan()              # ogni 2 secondi
            usb.resize(int(usb_panel.WIDTH*scale)+int(12*scale)+1,int(usb_panel.HEIGHT*scale))
            usb.move(left_of,my)
            redraw(usb,usb_panel.signature())
        for w,(left,right) in zip(windows[4:6],[(0,1),(1,2)]):
            x,y,a,_=boxes[left]
            end,z,_,_=boxes[right]
            if right==2 and room:end=left_of                  # il binario si ferma alle porte USB
            span=end-x-a
            show=c['HUD'] and span>115*scale and abs(y-z)<100*scale
            w.set_visible(show)
            if show:
                base=min(y,z)+int(40*scale)
                w.move(x+a,base)
                w.resize(span,abs(y-z)+int(120*scale))
                w.route=(span/scale,(y-base)/scale+82,(z-base)/scale+82)
                redraw(w,w.route)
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
                bx,by,bw,bh=layout.card_position(boxes,scale)
                bridge.move(bx,by)
                bridge.resize(bw,bh)
                bridge.route=(796,398,70,70,70)
            redraw(bridge,bridge.route,bridge.body,bridge.astro)
        # radar: tra la scheda centrale e il calendario in basso a destra
        radar=windows[8]
        cal_x,cal_y,_,cal_h=boxes[4]
        edge=ox+width//2+int(398*scale)
        zoom=min(cal_h/radar_panel.HEIGHT,(cal_x-edge-int(30*scale))/radar_panel.WIDTH)
        single=zoom<.6*scale
        if not single:
            w,h=radar_panel.WIDTH*zoom,radar_panel.HEIGHT*zoom
            place=(edge+(cal_x-edge-int(w))//2,cal_y+cal_h-int(h))
        else:                                              # monitor singolo: radar e notizie si dividono lo spazio
            (rx,ry,zoom),beside=layout.side_panels(boxes,scale,(radar_panel.WIDTH,radar_panel.HEIGHT),(news_panel.WIDTH,news_panel.HEIGHT))
            place=(rx,ry)
        # notizie: nello spazio libero a destra, tra il riquadro della rete e il calendario
        paper=windows[9]
        _,net_y,_,net_h=boxes[2]
        gap=int(14*scale)
        top=net_y+net_h+gap
        size=min(boxes[4][2]/news_panel.WIDTH,(cal_y-gap-top)/news_panel.HEIGHT)
        if single:size=beside[2]
        paper.set_visible(bool(c['HUD']) and size>=.6*scale)
        if paper.get_visible():
            pw,ph=int(news_panel.WIDTH*size),int(news_panel.HEIGHT*size)
            paper.zoom=size
            paper.resize(pw,ph)
            paper.move(*(beside[:2] if single else (cal_x+boxes[4][2]-pw,top+(cal_y-gap-top-ph)//2)))
            state=news.snapshot()
            redraw(paper,pw,ph,news.version,news_panel.highlighted(state),time.strftime('%x'))
        show=c['HUD'] and zoom>0
        radar.set_visible(show)
        if show:
            rw,rh=int(radar_panel.WIDTH*zoom),int(radar_panel.HEIGHT*zoom)
            radar.zoom=zoom
            radar.resize(rw,rh)
            radar.move(*place)
            state=threats.snapshot()
            redraw(radar,rw,rh,state['level'],state.get('paused'),state.get('ready'),state.get('sensor'),radar_panel.summary(state),radar_panel.pending(),radar_panel.siren_on,int(time.time())//30)
        return True
    for i in range(11):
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
        if not preview:w.connect('configure-event',moved)
        w.connect('draw',render)
        w.realize()
        w.get_window().set_pass_through(i not in (8,9))       # radar e notizie ricevono i clic
        windows.append(w)
    windows[8].zoom=windows[9].zoom=1
    def read_news(w,event):
        link=news_panel.link_at(news.snapshot(),event.x/w.zoom,event.y/w.zoom)
        if event.button==1 and link:news_panel.open_link(link)
        return True
    windows[9].add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    windows[9].connect('button-press-event',read_news)
    windows[9].get_window().set_cursor(Gdk.Cursor.new_from_name(windows[9].get_display(),'pointer'))
    def click(w,event):
        state=threats.snapshot()
        # fuori da un indirizzo preciso si apre l'evento più recente
        ip=radar_panel.hit(event.x/w.zoom,event.y/w.zoom) or (state['events'][0][3] if state['events'] else None)
        print('radar: clic',int(event.x),int(event.y),event.button,ip,flush=True)
        if event.button==1:siren.stop()                       # un clic sul radar la zittisce
        if event.button==1 and ip==radar_panel.PAUSE:
            threats.toggle_pause()
            w.queue_draw()
        elif event.button==1 and ip==radar_panel.SIREN:
            radar_panel.siren_on=siren.toggle()
            if siren.enabled:siren.play('sicuro' if threats.snapshot()['level']<2 else 'scansione')                     # riaccendendola si sente com'è
            w.queue_draw()
        elif event.button==1 and ip==radar_panel.CLEAR:
            if radar_panel.ask_clear():threats.clear()
            w.queue_draw()
        elif event.button==1 and ip:
            try:radar_detail.open_window(ip,state,threats.clear)
            except Exception as error:print('radar:',error,flush=True)
        return True
    windows[8].add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    windows[8].connect('button-press-event',click)
    windows[8].get_window().set_cursor(Gdk.Cursor.new_from_name(windows[8].get_display(),'pointer'))
    tick()
    GLib.timeout_add(1000,tick)
    beat=[0]
    def animate():
        """Un solo timer per tutte le animazioni: meno risvegli del processore."""
        beat[0]+=1
        radar=windows[8]
        level=0
        if radar.get_visible() and not threats.paused and not hidden(radar):
            level=threats.snapshot()['level']
            if level>=2:radar.queue_draw()
            else:radar.queue_draw_area(*(int(v*radar.zoom) for v in radar_panel.DIAL_AREA))
        zoom=c['Scala']/100
        slow=2 if level>=2 else 1
        # (finestra, zona, ogni quanti battiti, sfasamento): le lente si alternano
        usb=windows[10]
        if usb.get_visible() and not hidden(usb):
            usb.queue_draw_area(*(int(v*zoom) for v in usb_panel.AREA))
        bridge=windows[6]
        if bridge.get_visible() and not hidden(bridge) and getattr(bridge,'body',None) and bridge.body.stem.split('_')[1] in holo.SPIN:
            turn=holo.planet_frame(bridge.body.stem.split('_')[1])
            if turn!=getattr(bridge,'turn',None):
                bridge.turn=turn
                spot=holo.area(bridge.route[1],bridge.route[3],holo.PLANET_RADIUS)
                bridge.queue_draw_area(*(int(v*zoom) for v in spot))
        for window,spot,every,shift in ((windows[3],holo.area(120,122,60),1,0),
                                        (windows[2],holo.area(350,288,68),1,0),
                                        (windows[2],holo.area(70,98,39),2,0),(windows[2],holo.area(466,98,40),2,0),
                                        (windows[0],clock_panel.DIAL_AREA,2,1),(windows[1],holo.LOGO_AREA,1,0),(windows[1],meteo.AREA,meteo.every(),0)):
            if (beat[0]+shift)%(every*slow)==0 and window.get_visible() and not hidden(window):
                window.queue_draw_area(*(int(v*zoom) for v in spot))
        GLib.timeout_add(55 if level>=2 else 150,animate)  # a riposo circa 7 volte al secondo, in allarme 18
        return False
    animate()
    if preview:
        def capture():
            from PIL import Image
            wall.compose(wall.files[6],False,'logs/preview.jpg',Gdk.get_default_root_window().get_geometry()[2:])
            im=Image.open('logs/preview.jpg')
            glass.show('logs/preview.jpg')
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
