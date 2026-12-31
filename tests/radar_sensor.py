import importlib.util,socket,struct,sys
spec=importlib.util.spec_from_file_location('s',(sys.argv[1] if len(sys.argv)>1 else __file__.rsplit('/',2)[0]+'/src/radar_sensor.py'));s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
def pkt(src,dst,port,flags=2,proto=6,sport=40000):
    ip=bytes([0x45,0,0,40,0,0,0x40,0,64,proto,0,0])+socket.inet_aton(src)+socket.inet_aton(dst)
    return ip+struct.pack('!HH',sport,port)+bytes(9)+bytes([flags])+bytes(6)
me={'10.0.0.2'};d=s.Detector()
out=[d.feed(1+i*.01,*s.probe(pkt('10.0.0.9','10.0.0.2',p),me)) for i,p in enumerate(range(20,40))]
assert [x for x in out if x]==['SCAN SYN 10.0.0.9 12']
assert s.probe(pkt('10.0.0.9','10.0.0.2',22,flags=0x12),me) is None          # risposta SYN-ACK
assert s.probe(pkt('10.0.0.2','10.0.0.9',22),me) is None                     # in uscita
d=s.Detector();assert not any(d.feed(i,'10.0.0.9',22,'SYN') for i in range(50))  # stessa porta
assert s.probe(pkt('10.0.0.9','10.0.0.2',80,flags=0x29),me)[2]=='XMAS'
print('sensore: prove superate')
r=s.Rate()
def flood(port,n,step):
    r.__init__(); out=[]
    for i in range(n):
        p=pkt('10.0.0.9','10.0.0.2',port); out+=s.floods(r,i*step,p,s.probe(p,me),me)
    return out
assert flood(80,250,.01)==['ALERT FLOOD 10.0.0.9 200 80']
assert flood(445,35,1)==['ALERT BRUTE 10.0.0.9 30 445']
assert flood(80,100,1)==[] and flood(445,29,1)==[]
ping=bytes([0x45,0,0,28,0,0,0x40,0,64,1,0,0])+socket.inet_aton('10.0.0.9')+socket.inet_aton('10.0.0.2')+bytes([8,0,0,0,0,0,0,0])
r.__init__(); out=[l for i in range(120) for l in s.floods(r,i*.01,ping,s.probe(ping,me),me)]
assert out==['ALERT PING 10.0.0.9 100 0'],out
print('sovraccarico e forza bruta: prove superate')
