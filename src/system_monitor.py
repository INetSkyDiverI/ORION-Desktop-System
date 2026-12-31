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

import platform,subprocess
from concurrent.futures import ThreadPoolExecutor
host=platform.node()
kernel=platform.system()+' '+platform.release()
distro=platform.freedesktop_os_release()['PRETTY_NAME']
worker=ThreadPoolExecutor(max_workers=1)
pending=None
reading=('GPU',None)
def query_gpu():
    try:
        result=subprocess.check_output(['nvidia-smi','--query-gpu=name,temperature.gpu','--format=csv,noheader,nounits'],timeout=.9,text=True,stderr=subprocess.DEVNULL)
        name,value=result.splitlines()[0].rsplit(',',1)
        return name.strip(),int(value)
    except (OSError,ValueError,IndexError,subprocess.SubprocessError):
        return 'GPU',None

def gpu():
    global pending,reading
    if pending is None or pending.done():
        if pending is not None:reading=pending.result()
        pending=worker.submit(query_gpu)
    return reading
