import os,sys,json,time,subprocess
from pathlib import Path
assert os.environ.get('ORION_TEST')=='isolated'
os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0,'src')
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,GLib
import control,settings,wallpaper_manager as wall
from unittest.mock import patch
import tempfile
with tempfile.TemporaryDirectory(dir='tests') as tmp:
    path=Path(tmp)
    settings.config=path/'test.json'
    settings.config.write_text(settings.defaults.read_text())
    wall.state=path/'state'
    wall.folder=path.resolve()
    props={'a-last-image':'original','b-last-image':'original','a-enable':'true','b-enable':'true'}
    def fake(k,*args):
        if args:props[k]=args[-1]
        return props[k]
    def prepare():
        if not wall.state.exists():wall.state.write_text(json.dumps(props))
        return json.loads(wall.state.read_text())
    wall.outputs=lambda:[('a',1280,720),('b',1280,720)]
    wall.xf=fake
    wall.prepare=prepare
    control.open_center()
    win=Gtk.Window.list_toplevels()[0]
    def descendants(container):
        for child in container.get_children():
            yield child
            if isinstance(child,Gtk.Container):
                yield from descendants(child)
    widgets=list(descendants(win))
    buttons={b.get_label():b for b in widgets if isinstance(b,Gtk.Button)}
    assert len([k for k in buttons if k and k[:2].isdigit()])==14
    buttons['14_Girandola_M101'].clicked()
    assert settings.load()['index']==13
    buttons['Successivo'].clicked()
    assert settings.load()['index']==0
    buttons['Precedente'].clicked()
    assert settings.load()['index']==13
    buttons['Calendario'].clicked()
    assert not settings.load()['Calendario']
    buttons['Casuale'].clicked()
    assert settings.load()['Casuale']
    buttons['Rotazione'].clicked()
    assert settings.load()['Rotazione']
    buttons['HUD'].clicked()
    assert not settings.load()['HUD']
    with patch('os.execv'):
        buttons['Ripristina sfondo'].clicked()
        assert props['a-last-image']=='original' and props['b-enable']=='true'
    print('GTK anteprime, selezione, avanti e indietro, calendario, modalità, HUD, ripristino OK')
