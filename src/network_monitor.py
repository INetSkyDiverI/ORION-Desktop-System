import os,time,psutil
from collections import deque
history=[deque(maxlen=90),deque(maxlen=90)]
last=None
def connection(dev,sys='/sys/class/net',wireless='/proc/net/wireless'):
    """('wifi' oppure 'net', scritta) per l'interfaccia che porta a Internet."""
    if not dev or dev=='N/D':return 'net','NESSUNA RETE'
    base=os.path.join(sys,dev)
    if os.path.isdir(base+'/wireless') or os.path.isdir(base+'/phy80211'):
        try:
            with open(wireless) as f:row=next(l.split() for l in f if l.strip().startswith(dev+':'))
            return 'wifi',f'WI-FI {min(100,round(float(row[2])/70*100))}%'
        except (OSError,StopIteration,ValueError,IndexError):return 'wifi','WI-FI'
    try:
        with open(base+'/speed') as f:speed=int(f.read())
    except (OSError,ValueError):speed=0
    if speed<=0:return 'net','CAVO'
    return 'net',f'CAVO {speed/1000:g} Gb/s' if speed>=1000 else f'CAVO {speed} Mb/s'

def sample():
    global last
    now=time.monotonic()
    try:
        dev=next(row.split()[0] for row in open('/proc/net/route') if row.split()[1]=='00000000')
        s=psutil.net_io_counters(pernic=True)[dev]
        counters=(s.bytes_recv,s.bytes_sent)
    except (OSError,StopIteration,KeyError):
        last=None
        return 'N/D'
    for i,h in enumerate(history):
        if last and last[0]==dev:
            h.append(max(0,counters[i]-last[2][i])/(now-last[1])/1000)
        else:
            h.clear()
    last=dev,now,counters
    return dev
