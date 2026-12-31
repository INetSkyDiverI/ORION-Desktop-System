import psutil,time
def read(cfg):
    cores=psutil.cpu_percent(percpu=True)
    cpu=psutil.cpu_percent()
    ram=psutil.virtual_memory()
    disk=psutil.disk_usage('/')
    sensors=psutil.sensors_temperatures()
    temp=max((s.current for k in ('coretemp','k10temp','zenpower') for s in sensors.get(k,[]) if s.current is not None),default=None)
    values=[cpu,ram.percent,disk.percent,temp]
    level=sum(any(v is not None and v>=limit for v,limit in zip(values,cfg[key])) for key in ('warning','critical'))
    up=int(time.time()-psutil.boot_time())
    return cores,cpu,ram,disk,temp,level,f'{up//86400}g {up//3600%24:02}:{up//60%60:02}'

import platform,re,subprocess
from concurrent.futures import ThreadPoolExecutor
host=platform.node()
kernel=platform.system()+' '+platform.release()
def distro_name():                                          # Python 3.9 (Slackware 15) non ha freedesktop_os_release
    try:
        with open('/etc/os-release',encoding='utf-8') as f:
            values=dict(line.rstrip().split('=',1) for line in f if '=' in line)
        return values.get('PRETTY_NAME','Linux').strip('"\'')
    except OSError:return 'Linux'
distro=distro_name()
def processor():
    """Nome del processore di questo computer, senza sigle di contorno."""
    try:
        with open('/proc/cpuinfo',encoding='utf-8') as f:
            name=next(line.split(':',1)[1] for line in f if line.startswith('model name'))
    except (OSError,StopIteration):return ''
    name=re.sub(r'\((tm|r)\)|@.*|\b(AMD|Intel|CPU|Processor|\d+-Core|with .*)\b',' ',name,flags=re.I)
    return ' '.join(name.split())
model=processor()
worker=ThreadPoolExecutor(max_workers=1)
pending=None
asked=0
reading=('GPU',None)
def query_gpu():
    try:
        result=subprocess.check_output(['nvidia-smi','--query-gpu=name,temperature.gpu','--format=csv,noheader,nounits'],timeout=.9,text=True,stderr=subprocess.DEVNULL)
        name,value=result.splitlines()[0].rsplit(',',1)
        return name.strip(),int(value)
    except (OSError,ValueError,IndexError,subprocess.SubprocessError):
        return 'GPU',None

def gpu():
    global pending,reading,asked
    if pending is None or (pending.done() and time.monotonic()-asked>=10):   # nvidia-smi ogni 10 s
        if pending is not None:reading=pending.result()
        pending=worker.submit(query_gpu)
        asked=time.monotonic()
    return gpu_ready()

def gpu_ready():
    global reading
    if pending is not None and pending.done():reading=pending.result()
    return reading
