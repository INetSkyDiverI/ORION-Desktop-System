import os,sys,json,time,subprocess,tempfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0,'src')
import settings,wallpaper_manager as wall
import gi
gi.require_version('Gtk','3.0')
from gi.repository import GLib
if os.environ.get('ORION_TEST')!='isolated':sys.exit(1)
with tempfile.TemporaryDirectory(dir='tests') as tmp:
    path=Path(tmp)
    settings.config=path/'test.json'
    c=json.loads(settings.defaults.read_text())
    c.update(Rotazione=True,Secondi=10,boot=__import__('rotation').boot_id())
    settings.config.write_text(json.dumps(c))
    wall.state=path/'state'
    wall.folder=path.resolve()
    props={'test-last-image':'original'}
    def fake(k,*args):
        if args:props[k]=args[-1]
        return props[k]
    wall.outputs=lambda:[('a',1280,720),('b',1280,720)]
    wall.xf=fake
    def prepare():
        wall.state.touch()
        return dict(props)
    wall.prepare=prepare
    start=time.monotonic()
    def finish():
        print('Scadenze',settings.load()['index'],time.monotonic()-start,flush=True)
        GLib.timeout_add(11000,end)
        return False
    def end():
        print('Scadenze',settings.load()['index'],time.monotonic()-start,flush=True)
        from gi.repository import Gtk
        Gtk.main_quit()
        return False
    GLib.timeout_add(11000,finish)
    sys.argv=['src/main.py']
    exec(compile(Path('src/main.py').read_text(),'src/main.py','exec'),dict(__file__=str(Path('src/main.py').resolve())))
    assert settings.load()['index']==8
