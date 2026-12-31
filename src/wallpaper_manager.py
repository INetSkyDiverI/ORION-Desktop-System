from pathlib import Path
import random,subprocess,json,datetime,shutil
from calendar_manager import compose
files=sorted(Path('assets/wallpapers').glob('*/*.png'),key=lambda p:p.name)
state=Path('backups/desktop.json')
folder=Path('assets/graphics').resolve()
def xf(key,*args):
    return subprocess.check_output(['xfconf-query','-c','xfce4-desktop','-p',key,*args],text=True).strip()

def outputs():
    import re
    result=[]
    listing=subprocess.check_output(['xrandr','--query'],text=True)
    for name,w,h in re.findall(r'^(\S+) connected (?:primary )?(\d+)x(\d+)[+-]\d+[+-]\d+',listing,re.M):
        result.append((name,int(w),int(h)))
    if not result:raise RuntimeError('Nessuna uscita XRandR attiva')
    return result

def prepare():
    props=json.loads(state.read_text()) if state.exists() else {}
    keys=set(subprocess.check_output(['xfconf-query','-c','xfce4-desktop','-l'],text=True).splitlines())
    active={}
    for i,(name,w,h) in enumerate(outputs()):
        for suffix in dict.fromkeys([name,str(i)]):
            base='/backdrop/screen0/monitor'+suffix+'/workspace0/'
            if base+'last-image' in keys:break
        else:
            raise RuntimeError('Sfondo XFCE non configurato per '+name)
        for field in ('last-image','backdrop-cycle-enable','image-style'):
            key=base+field
            if key not in keys and field!='last-image':continue
            if key not in props:
                props[key]=xf(key)
                if field=='last-image' and Path(props[key]).is_file() and Path(props[key]).parent!=folder:
                    shutil.copy2(props[key],Path('backups')/('original-'+name+'-'+Path(props[key]).name))
            active[key]=props[key]
    tmp=state.with_suffix('.tmp')
    tmp.write_text(json.dumps(props,indent=2))
    tmp.replace(state)
    return active

def choose(c,step):
    if step==1 and c['Casuale']:
        if not c['queue']:
            c['queue']=[i for i in range(len(files)) if i!=c['index']]
            random.shuffle(c['queue'])
            c['queue'].append(c['index'])
        c['index']=c['queue'].pop(0)
    else:
        c['index']=(c['index']+step)%len(files)
        c['queue']=[]

def change(c,step):
    choose(c,step)
    props=prepare()
    screens=outputs()
    images=[key for key in props if key.endswith('last-image')]
    combined=all(props.get(k.replace('last-image','image-style'))=='6' for k in images)
    root=subprocess.check_output(['xrandr','--current'],text=True).splitlines()[0]
    import re
    size=tuple(map(int,re.search(r'current (\d+) x (\d+)',root).groups()))
    cache={}
    try:
        for i,key in enumerate(images):
            dims=size if combined else screens[i][1:]
            if dims not in cache:
                prefix='first' if 'first' not in Path(xf(key)).stem else 'second'
                target=folder/f'{prefix}-{dims[0]}x{dims[1]}.jpg'
                compose(files[c['index']],False,target,dims)
                cache[dims]=target
            cycle=key.replace('last-image','backdrop-cycle-enable')
            if cycle in props and xf(cycle)=='true':
                xf(cycle,'-s','false')
            style=key.replace('last-image','image-style')
            if not combined and style in props and xf(style)!='5':
                xf(style,'-s','5')
            xf(key,'-s',str(cache[dims]))
        c['day']=datetime.date.today().isoformat()
        c['outputs']=screens
    except Exception:
        restore()
        raise

def restore():
    if state.exists():
        props=json.loads(state.read_text())
        for key,value in props.items():
            if key.endswith('last-image') and Path(xf(key)).parent==folder:
                xf(key,'-s',value)
        for key,value in props.items():
            if key.endswith(('enable','image-style')) and xf(key)!=value:
                xf(key,'-s',value)
        state.unlink()
