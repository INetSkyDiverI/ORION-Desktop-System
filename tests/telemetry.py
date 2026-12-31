import os,sys,time,json,psutil,subprocess
from pathlib import Path
sys.path.insert(0,'src')
import system_monitor as sm,network_monitor as net
cfg=json.loads(Path('config/config.json').read_text())
def stats():
    cpu=list(map(int,open('/proc/stat').readline().split()[1:9]))
    return sum(cpu),cpu[3]+cpu[4]
def nic(dev):
    return [int(Path(f'/sys/class/net/{dev}/statistics/{k}_bytes').read_text()) for k in ('rx','tx')]
sm.read(cfg)
dev=net.sample()
a,b=stats()
old=nic(dev)
start=time.monotonic()
time.sleep(2)
c,d=stats()
cpu=sm.read(cfg)[1]
net.sample()
new=nic(dev)
elapsed=time.monotonic()-start
real=100*(1-(d-b)/(c-a))
print('CPU psutil / proc',cpu,real)
print('rete KB/s psutil / sysfs',dev,[h[-1] for h in net.history],[(y-x)/elapsed/1000 for x,y in zip(old,new)])
assert abs(cpu-real)<4
for h,x,y in zip(net.history,old,new):
    assert abs(h[-1]-(y-x)/elapsed/1000)<max(5,h[-1]*.15)
