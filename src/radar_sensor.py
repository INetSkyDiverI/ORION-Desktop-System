#!/usr/bin/python3 -I
"""Sensore di scansioni per il radar di ORION: legge solo le intestazioni, non salva il traffico.
Scrive nel registro di sistema:
  SCAN <tipo> <indirizzo> <numero porte>
  ALERT <FLOOD|BRUTE|PING> <indirizzo> <quante volte> <porta>"""
import os,shutil,socket,struct,subprocess,sys,time
from collections import defaultdict,deque

PORTS,SECONDS,REPEAT=12,60,120
# connessioni in un minuto per parlare di forza bruta. nmap con -sV, -sC o -A ne apre decine sulla stessa
# porta: chi sta scansionando deve superare una soglia molto più alta.
BRUTE,BRUTE_SCANNING,SCAN_MEMORY=60,200,180

def probe(packet,mine):
    """(sorgente, porta, tipo) se il pacchetto IPv4 bussa a una porta di questo computer."""
    if len(packet)<28 or packet[0]>>4!=4:return None
    size=(packet[0]&15)*4
    src,dst=socket.inet_ntoa(packet[12:16]),socket.inet_ntoa(packet[16:20])
    if dst not in mine or src in mine or src.startswith('127.') or len(packet)<size+4:return None
    if struct.unpack('!H',packet[6:8])[0]&0x1fff:return None
    sport,dport=struct.unpack('!HH',packet[size:size+4])
    if packet[9]==6 and len(packet)>=size+14:
        flags=packet[size+13]&0x3f
        kind={0x02:'SYN',0x01:'FIN',0x00:'NULL',0x29:'XMAS'}.get(flags)
        return (src,dport,kind) if kind else None
    # UDP: si ignorano le risposte di DNS, DHCP, NTP e scoperta dei dispositivi
    if packet[9]==17 and sport not in (53,67,123,1900,5353):return (src,dport,'UDP')
    return None

# porte di servizi con password: molte connessioni nuove = tentativi a raffica (non 80/443, usate dai browser)
LOGIN={21,22,23,25,139,445,3306,3389,5432,5900,8443}

def echo(packet,mine):
    """Sorgente di un ping diretto a questo computer."""
    if len(packet)<28 or packet[0]>>4!=4 or packet[9]!=1:return None
    size=(packet[0]&15)*4
    src,dst=socket.inet_ntoa(packet[12:16]),socket.inet_ntoa(packet[16:20])
    if dst in mine and src not in mine and len(packet)>size and packet[size]==8:return src

class Rate:
    def __init__(self):
        self.seen=defaultdict(deque)
        self.told={}
    def feed(self,now,kind,src,port,limit,seconds):
        q=self.seen[kind,src,port]
        q.append(now)
        while q and now-q[0]>seconds:q.popleft()
        if len(q)>=limit and now-self.told.get((kind,src,port),-1e9)>=REPEAT:
            self.told[kind,src,port]=now
            return f'ALERT {kind} {src} {len(q)} {port}'

def floods(rate,now,packet,hit,mine,scanning=False):
    lines=[]
    if hit and hit[2]=='SYN':
        src,port,_=hit
        lines.append(rate.feed(now,'FLOOD',src,port,200,10))
        if port in LOGIN:lines.append(rate.feed(now,'BRUTE',src,port,BRUTE_SCANNING if scanning else BRUTE,60))
    ping=echo(packet,mine)
    if ping:lines.append(rate.feed(now,'PING',ping,0,100,10))
    return [l for l in lines if l]

class Detector:
    def __init__(self):
        self.seen=defaultdict(deque)
        self.told={}
        self.scans={}                       # sorgente -> ultima volta che stava scansionando
    def scanning(self,now,src):
        return now-self.scans.get(src,-1e9)<=SCAN_MEMORY
    def feed(self,now,src,port,kind):
        q=self.seen[src,kind]
        q.append((now,port))
        while q and now-q[0][0]>SECONDS:q.popleft()
        count=len({p for _,p in q})
        if count>=PORTS:self.scans[src]=now
        if count>=PORTS and now-self.told.get((src,kind),-1e9)>=REPEAT:
            self.told[src,kind]=now
            return f'SCAN {kind} {src} {count}'

def addresses():
    ip=shutil.which('ip',path='/usr/bin:/bin:/usr/sbin:/sbin')
    out=subprocess.run([ip,'-o','-4','addr','show'],capture_output=True,text=True).stdout.split()
    return {out[i+1].split('/')[0] for i,word in enumerate(out[:-1]) if word=='inet'}

def main():
    # SOCK_DGRAM su ETH_P_IP: pacchetti IPv4 senza intestazione Ethernet
    sock=socket.socket(socket.AF_PACKET,socket.SOCK_DGRAM,socket.htons(0x0800))
    detector,rate,mine,checked=Detector(),Rate(),addresses(),time.monotonic()
    # con --log FILE scrive su file (Slackware, senza journal)
    path=sys.argv[sys.argv.index('--log')+1] if '--log' in sys.argv else None
    log=open(path,'a') if path else None
    if path:os.chmod(path,0o644)
    def say(line):
        if log:print(f'{time.time():.1f} {socket.gethostname()} orion-radar: {line}',file=log,flush=True)
        else:print(line,flush=True)
    say('sensore attivo')
    while True:
        packet,info=sock.recvfrom(128)
        if info[2]==socket.PACKET_OUTGOING:continue
        now=time.monotonic()
        if now-checked>300:
            mine,checked=addresses(),now
            if len(detector.seen)>5000:detector.seen.clear()
            if len(detector.scans)>5000:detector.scans.clear()
            if len(rate.seen)>5000:rate.seen.clear()
        hit=probe(packet,mine)
        if hit:                                  # prima la scansione: serve a giudicare le raffiche
            line=detector.feed(now,*hit)
            if line:say(line)
        for line in floods(rate,now,packet,hit,mine,bool(hit) and detector.scanning(now,hit[0])):say(line)

if __name__=='__main__':main()
