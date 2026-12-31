import time,psutil
from collections import deque
history=[deque(maxlen=90),deque(maxlen=90)]
last=None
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
