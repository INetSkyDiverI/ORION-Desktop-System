import os,sys,time,json
from gi.repository import Gtk,Gdk,GdkPixbuf
import wallpaper_manager as wall
from settings import load,transaction,defaults,autostart

def open_center():
    win=Gtk.Window(title='ORION Control Center')
    win.set_icon_from_file('assets/icons/orion.png')
    win.connect('destroy',Gtk.main_quit)
    grid=Gtk.Grid(column_spacing=12,row_spacing=6,margin=16)
    scroll=Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
    monitor=Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)
    area=monitor.get_workarea()
    win.set_default_size(min(area.width-50,960),min(area.height-70,680))
    scroll.add(grid)
    win.add(scroll)
    c=load()
    def apply(callback,*args):
        try:
            with transaction() as current:
                callback(current,*args)
        except Exception as error:
            dialog=Gtk.MessageDialog(transient_for=win,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=str(error))
            dialog.run()
            dialog.destroy()
    def update(current,key,value):
        current[key]=value
        if key=='Autostart':
            current[key]=autostart(value)
        if key in ('Rotazione','Secondi'):
            current['due']=time.time()+current['Secondi']
            if key=='Rotazione' and value and not wall.state.exists():
                wall.change(current,0)
        if key=='Casuale':current['queue']=[]
        if key=='Calendario' and wall.state.exists():
            pending=current['queue']
            wall.change(current,0)
            current['queue']=pending
    def toggle(widget,key):
        apply(update,key,widget.get_active())
    def spin(widget,key):
        apply(update,key,widget.get_value_as_int())
    for i,k in enumerate(['HUD','Rotazione','Casuale','Calendario','Autostart']):
        widget=Gtk.CheckButton(label=k)
        widget.set_active(autostart() if k=='Autostart' else c[k])
        widget.connect('toggled',toggle,k)
        grid.attach(widget,0,i,2,1)
    for i,(key,low,high) in enumerate([('Secondi',10,86400),('Opacità',10,100),('Luce',10,100),('Scala',65,120),('X',-150,150),('Y',-40,40)],5):
        grid.attach(Gtk.Label(label=key),0,i,1,1)
        w=Gtk.SpinButton.new_with_range(low,high,1)
        w.set_value(c[key])
        w.connect('value-changed',spin,key)
        grid.attach(w,1,i,1,1)
    def select(current,index):
        current['index']=index
        wall.change(current,0)
        current['due']=time.time()+current['Secondi']
    for i,p in enumerate(wall.files):
        b=Gtk.Button(label=p.stem)
        b.set_image(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(p),155,55,True)))
        b.set_image_position(Gtk.PositionType.TOP)
        b.set_always_show_image(True)
        b.connect('clicked',lambda button,index:apply(select,index),i)
        grid.attach(b,2+i%3,2*(i//3),1,2)
    def action(current,i):
        if i<2:
            wall.change(current,[-1,1][i])
            current['due']=time.time()+current['Secondi']
        else:
            wall.restore()
            current['Rotazione']=False
            if i==3:
                autostart(False)
                current.clear()
                current.update(json.loads(defaults.read_text()))
    def click(button,i):
        apply(action,i)
        if i>=2:os.execv(sys.executable,[sys.executable,*sys.argv])
    for i,name in enumerate(['Precedente','Successivo','Ripristina sfondo','Ripristina ORION']):
        b=Gtk.Button(label=name)
        b.connect('clicked',click,i)
        grid.attach(b,2+i%3,10+i//3,1,1)
    names=['Ora','Logo','RAM / Disco / Rete','CPU / Stato']
    chooser=Gtk.ComboBoxText()
    for name in names:chooser.append_text(name)
    chooser.set_active(0)
    grid.attach(chooser,0,12,2,1)
    def move(current,index,axis,value):
        current.setdefault('offsets',[[0,0] for _ in names])[index][axis]=value
    def adjust(w,axis):
        apply(move,chooser.get_active(),axis,w.get_value_as_int())
    for axis in (0,1):
        field=Gtk.SpinButton.new_with_range(-3840,3840,1)
        field.set_value(c.get('offsets',[[0,0]])[0][axis])
        field.connect('value-changed',adjust,axis)
        chooser.connect('changed',lambda box,f,a:f.set_value(load().get('offsets',[[0,0]]*4)[box.get_active()][a]),field,axis)
        grid.attach(Gtk.Label(label=['Δ X','Δ Y'][axis]),axis*2,13,1,1)
        grid.attach(field,axis*2+1,13,1,1)
    win.show_all()
