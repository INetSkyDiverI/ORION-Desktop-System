from pathlib import Path
import tempfile,sys,os,json,time,random,datetime
from unittest.mock import patch
from PIL import Image
os.chdir(Path(__file__).resolve().parents[1])
sys.path.insert(0,'src')
import wallpaper_manager as w,rotation,settings,system_monitor,network_monitor,psutil
from calendar_manager import aggiorna
assert len(w.files)==14
cfg=json.loads(settings.defaults.read_text())
assert cfg['Secondi']==300
for mode in (False,True):
    c=dict(index=6,queue=[],Casuale=mode)
    for cycle in range(50):
        seen=set()
        for i in range(14):
            before=c['index']
            w.choose(c,1)
            assert c['index']!=before
            seen.add(c['index'])
            c=json.loads(json.dumps(c))
        assert len(seen)==14
print('100 cicli verificati')
with tempfile.TemporaryDirectory(dir='tests') as tmp:
    path=Path(tmp)
    state=path/'desktop.json'
    state.touch()
    w.outputs=lambda:[('a',1920,1080),('b',1920,1080)]
    props={'a-last-image':'start','b-last-image':'start'}
    def fake(k,*args):
        if args:props[k]=args[-1]
        return props[k]
    with patch.object(w,'state',state),patch.object(w,'folder',path.resolve()),patch.object(w,'prepare',return_value={'a-last-image':'','b-last-image':'','a-image-style':'6','b-image-style':'6'}),patch.object(w,'xf',fake),patch.object(settings,'config',path/'config.json'):
        cfg.update(Rotazione=True,index=13,due=300,day=datetime.date.today().isoformat())
        settings.config.write_text(json.dumps(cfg))
        for i in range(14):
            with patch('time.time',return_value=300*(i+1)-.001):
                rotation.refresh(settings.load())
                assert settings.load()['index']==(i-1)%14
            with patch('time.time',return_value=300*(i+1)):
                rotation.refresh(settings.load())
                assert settings.load()['index']==i
                assert settings.load()['due']==300*(i+2)
                im=Image.open(props['a-last-image'])
                im.load()
                assert im.size==(3840,1080)
                assert props['a-last-image']==props['b-last-image']
        print('14 scadenze simulate e composizioni reali OK')
for d in (datetime.date(2026,12,31),datetime.date(2027,1,1),datetime.date(2027,1,8)):
    panel,_=aggiorna.deep_space_calendar(d,aggiorna.holiday(d),42)
    assert panel.size==(820,294)
    print(d,aggiorna.holiday(d))
system_monitor.read(cfg)
dev=network_monitor.sample()
time.sleep(1)
cores,cpu,ram,disk,temp,level,up=system_monitor.read(cfg)
assert len(cores)==os.cpu_count()
assert ram.total==os.sysconf('SC_PHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')
assert disk.total==os.statvfs('/').f_blocks*os.statvfs('/').f_frsize
assert network_monitor.sample()==dev
print('CPU',cpu,cores,'RAM',ram.percent,'disco',disk.percent,'temperatura',temp,dev,[h[-1] if h else None for h in network_monitor.history])
