"""Selettore di tema per il desktop XFCE."""
import os,sys,subprocess,time
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk
from settings import transaction,autostart
import wallpaper_manager as wall

def select(mode):
    if mode=='center':
        subprocess.Popen(['scripts/center.sh'],start_new_session=True)
        return
    if mode=='old':
        with transaction() as c:
            c['Rotazione']=False
            c['HUD']=False
            c['resume_start']=autostart()
            c['Autostart']=autostart(False)
        subprocess.run(['scripts/stop.sh'],check=True)
        return
    if mode=='hide':
        with transaction() as c:
            c['HUD']=False
        return
    if mode!='on':raise ValueError(mode)
    with transaction() as c:
        if not wall.state.exists():
            wall.change(c,0)
        c['HUD']=True
        if c.pop('resume_start',False):c['Autostart']=autostart(True)
        c['Rotazione']=True
        c['due']=time.time()+c['Secondi']
    subprocess.run(['scripts/start.sh'],check=True)

def launcher():
    win=Gtk.Window(title='NetSkyDiver · ORION')
    win.set_icon_from_file('assets/icons/planet.png')
    win.set_position(Gtk.WindowPosition.CENTER)
    win.set_resizable(False)
    win.connect('destroy',Gtk.main_quit)
    css=Gtk.CssProvider()
    css.load_from_data(b"""
    window {background:#081420;color:#ddf6ff;}
    button {background:#11283a;color:#d4efff;border:1px solid #39617a;border-radius:7px;padding:12px;}
    button:hover {background:#1b4058;border-color:#76edff;}
    button.suggested-action {background:#94e7ff;color:#081420;}
    """)
    Gtk.StyleContext.add_provider_for_screen(win.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10,margin=22)
    win.add(box)
    box.pack_start(Gtk.Image.new_from_file('assets/icons/planet.png'),False,False,0)
    title=Gtk.Label()
    title.set_markup('<span size="large" weight="bold">NetSkyDiver   /   ORION</span>')
    box.pack_start(title,False,False,4)
    def clicked(button,mode):
        try:
            select(mode)
            win.destroy()
        except Exception as error:
            dialog=Gtk.MessageDialog(transient_for=win,modal=True,message_type=Gtk.MessageType.ERROR,buttons=Gtk.ButtonsType.CLOSE,text=str(error))
            dialog.run()
            dialog.destroy()
    for mode,name in [('on','Attiva ORION'),('hide','Disattiva HUD · mantieni gli sfondi'),('old','Ripristina tema precedente'),('center','Control Center')]:
        button=Gtk.Button(label=name)
        button.set_size_request(320,42)
        if mode=='on':button.get_style_context().add_class('suggested-action')
        button.connect('clicked',clicked,mode)
        box.pack_start(button,False,False,0)
    win.show_all()
    Gtk.main()

if __name__=='__main__':
    if len(sys.argv)>1:select(sys.argv[1])
    else:launcher()
