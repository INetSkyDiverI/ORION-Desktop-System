"""Raccoglie dai registri del server scansioni di porte e attacchi noti (sola lettura, senza root)."""
import datetime,glob,ipaddress,json,os,re,shutil,socket,subprocess,threading,time
from collections import defaultdict,deque

DAY=86400
CLEARED=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'logs','radar-pulito.json')
WINDOW=600                       # secondi in cui un evento tiene acceso l'allarme
os.environ['PATH']=os.environ.get('PATH','/usr/bin:/bin')+':/usr/sbin:/sbin'   # ip e ss su Slackware
HAS_JOURNAL=bool(shutil.which('journalctl')) and os.path.isdir('/run/systemd/system')
SENSOR_PID='/var/run/orion-radar.pid'
PAUSED=os.path.join(os.path.dirname(CLEARED),'radar-pausa.json')

def log_files():
    """Registri presenti su Debian, Arch e Slackware (con o senza systemd)."""
    files={}
    def first(name,*paths):
        for path in paths:
            if os.path.exists(path):files[name]=path;return
    first('ssh','/var/log/auth.log','/var/log/secure')
    first('ban','/var/log/fail2ban.log')
    if not HAS_JOURNAL:
        first('ssh',*([files['ssh']] if 'ssh' in files else []),'/var/log/messages','/var/log/syslog')
        first('sensore','/var/log/orion-radar.log')
        for name in ('firewall','psad'):first(name,'/var/log/messages','/var/log/syslog')
        first('posta','/var/log/maillog','/var/log/mail.log')
    for pattern in ('apache2/*access.log','httpd/*access_log','httpd/*access.log','nginx/*access.log'):
        for path in glob.glob('/var/log/'+pattern):files['web '+path[9:]]=path
    return files

FILES=log_files()
WEB=[('Scansione Nmap (web)',r'Nmap Scripting Engine|/nmaplowercheck|/HNAP1'),
     ('Scanner web noto',r'sqlmap|nikto|masscan|zgrab|gobuster|dirbuster|wpscan|nuclei'),
     ('Lettura file di sistema',r'\.\./\.\./|%2e%2e%2f|/etc/passwd'),
     ('SQL injection',r'union(\s|\+|%20)+select|information_schema|%27(\s|\+|%20)*or'),
     ('Ricerca file segreti',r'/\.env|/\.git/|wp-config|id_rsa'),
     ('Tentativo di comando remoto',r'\$\{jndi:|/cgi-bin/\.%2e|/bin/sh|cmd=(wget|curl)|eval-stdin')]
WEB+=[('Attacco XSS',r'<script|%3cscript|onerror=|%3Csvg'),
      ('Web shell',r'/(c99|r57|wso|shell|cmd|alfa)\.php|vendor/phpunit'),
      ('Attacco a router e IoT',r'/boaform|/GponForm|/goform/|Mozi\.|/picsdesc\.xml'),
      ('Furto credenziali cloud (SSRF)',r'169\.254\.169\.254'),
      ('Uso come proxy',r'^"(CONNECT |(GET|POST) https?://)'),
      ('Ricerca pannelli di amministrazione',r'(phpmyadmin|/pma/|/manager/html|/actuator|/solr/)[^"]*" 40\d')]
WEB=[(n,re.compile(p,re.I)) for n,p in WEB]
LOGIN_PAGE=re.compile(r'^"POST [^" ]*(wp-login|xmlrpc\.php|login|signin)',re.I)
GATEWAY=os.path.join(os.path.dirname(CLEARED),'radar-router.json')

def several_ports(line):
    """psad chiama scansione anche una sola connessione: servono molte porte e pacchetti."""
    ports=re.search(r'(?:tcp|udp): \[(\d+)-(\d+)\]',line)
    packets=sum(int(n) for n in re.findall(r'(?:tcp|udp) pkts: (\d+)',line))
    return bool(ports) and int(ports[2])-int(ports[1])>=11 and packets>=12

MONTHS={m:f'{i:02d}' for i,m in enumerate('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(),1)}

def numbered(text):
    """I registri scrivono i mesi in inglese: li trasformo in numeri, qualunque sia la lingua del sistema."""
    return re.sub(r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b',lambda m:MONTHS[m[1]],text,count=1)

def is_scan(kind):
    return 'nmap' in kind.lower() or 'porte' in kind

def own_addresses():
    try:return set(re.findall(r'inet6? ([0-9a-fA-F.:]+)',subprocess.run(['ip','-o','addr','show'],capture_output=True,text=True,timeout=5).stdout))
    except Exception:return set()

class Monitor:
    def __init__(self):
        self.lock=threading.Lock()
        self.events=[]                                   # [primo, ultimo, tipo, ip, livello, quante]
        self.ports=defaultdict(deque)                    # ip -> (ora, porta)
        self.fails=defaultdict(deque)
        self.offsets={}
        self.hits=defaultdict(deque)                     # (tipo, ip) -> orari
        self.scanners={}                                 # ip -> ora dell'ultima scansione
        self.broken=set()
        self.mine=own_addresses()
        self.since=self.slow_since=time.time()-DAY
        self.ready=False
        self.turn=0
        self.sensor=False
        try:
            with open(CLEARED) as f:self.cleared=dict(json.load(f))
        except (OSError,ValueError):self.cleared={}
        try:
            with open(PAUSED) as f:saved=json.load(f)
            self.paused,self.gaps=bool(saved['pausa']),[list(g) for g in saved['intervalli']]
        except (OSError,ValueError,KeyError,TypeError):self.paused,self.gaps=False,[]

    def start(self):
        self.sensor=self.sensor_running()                  # noto subito, anche se parte in pausa
        threading.Thread(target=self.run,daemon=True).start()
        return self

    def run(self):
        while True:
            try:
                if not self.paused:self.poll()
            except Exception as error:print('radar:',error,flush=True)
            self.ready=True
            time.sleep(5)

    def foreign(self,ip):
        try:a=ipaddress.ip_address(ip)
        except ValueError:return False
        return not (a.is_loopback or a.is_unspecified or a.is_multicast or ip in self.mine)

    def add(self,ts,kind,ip,level):
        if ts<time.time()-DAY or not self.foreign(ip):return
        if ts<=max(self.cleared.get('*',0),self.cleared.get(ip,0)):return
        if any(start<=ts and (end is None or ts<=end) for start,end in self.gaps):return
        if is_scan(kind):self.scanners[ip]=max(ts,self.scanners.get(ip,0))
        with self.lock:
            for e in reversed(self.events):
                if e[3]==ip and abs(ts-e[1])<300 and (e[2]==kind or is_scan(kind) and is_scan(e[2])):   # la stessa scansione vista da due fonti
                    if e[2]==kind:e[5]+=1
                    elif kind.startswith('Scansione nmap'):e[2]=kind
                    e[1]=max(e[1],ts)
                    return
            self.events.append([ts,ts,kind,ip,level,1])

    def toggle_pause(self):
        """Ferma o riprende il monitoraggio. Ciò che accade durante la pausa resta ignorato."""
        now=time.time()
        with self.lock:
            self.paused=not self.paused
            self.gaps=[g for g in self.gaps if g[1] is None or now-g[1]<DAY]
            if self.paused:self.gaps.append([now,None])
            else:
                for gap in self.gaps:
                    if gap[1] is None:gap[1]=now
            try:
                os.makedirs(os.path.dirname(PAUSED),exist_ok=True)
                with open(PAUSED,'w') as f:json.dump({'pausa':self.paused,'intervalli':self.gaps},f)
            except OSError as error:print('radar:',error,flush=True)
        return self.paused

    def clear(self,ip='*'):
        """Toglie dal radar gli eventi già visti (di un indirizzo o tutti). I registri di sistema restano."""
        now=time.time()
        if ip!='*' and ip==self.router()[0]:             # "Togli dal radar" sul router: la nuova scheda è accettata
            try:os.remove(GATEWAY)
            except OSError:pass
        with self.lock:
            self.cleared={k:v for k,v in self.cleared.items() if now-v<DAY and ip!='*'}
            self.cleared[ip]=now
            self.events=[] if ip=='*' else [e for e in self.events if e[3]!=ip]
            try:
                os.makedirs(os.path.dirname(CLEARED),exist_ok=True)
                with open(CLEARED,'w') as f:json.dump(self.cleared,f)
            except OSError as error:print('radar:',error,flush=True)

    def many(self,ts,kind,ip,limit,seconds):
        """True quando lo stesso indirizzo ripete un'azione almeno limit volte nel tempo dato."""
        q=self.hits[kind,ip];q.append(ts)
        while q and ts-q[0]>seconds:q.popleft()
        return len(q)>=limit

    def router(self):
        try:
            run=lambda *a:subprocess.run(a,capture_output=True,text=True,timeout=5).stdout
            ip=re.search(r'default via (\S+)',run('ip','route','show','default'))[1]
            return ip,re.search(r'lladdr (\S+)',run('ip','neigh','show',ip))[1]
        except Exception:return None,None

    def check_router(self):
        """Se il router cambia scheda di rete, qualcuno potrebbe fingersi il router."""
        ip,mac=self.router()
        if not mac:return
        try:
            with open(GATEWAY) as f:known=json.load(f)
        except (OSError,ValueError):known={}
        if known.get('ip')!=ip:
            try:
                os.makedirs(os.path.dirname(GATEWAY),exist_ok=True)
                with open(GATEWAY,'w') as f:json.dump({'ip':ip,'mac':mac},f)
            except OSError:pass
        elif known.get('mac')!=mac:
            self.add(time.time(),'ARP spoofing: router cambiato',ip,3)

    def journal(self,name,args):
        try:
            r=subprocess.run(['journalctl','--no-pager','-q','-o','short-unix','--since',f'@{int(self.since)}',*args],
                             capture_output=True,text=True,timeout=60,errors='replace')
            if r.returncode not in (0,1) or 'insufficient permissions' in r.stderr:raise OSError(r.stderr)
            self.broken.discard(name)
            return r.stdout.splitlines()
        except Exception:
            self.broken.add(name)
            return []

    def source(self,name,args):
        """Righe nuove che iniziano con l'ora in secondi: dal journal oppure da un file."""
        if HAS_JOURNAL:return self.journal(name,args)
        return [l if re.match(r'\d{9,}\.\d',l) else f'{self.stamp(l):.1f} {l}' for l in self.lines(name)]

    def sensor_running(self):
        if HAS_JOURNAL:
            try:return subprocess.run(['systemctl','is-active','--quiet','orion-radar'],capture_output=True,timeout=10).returncode==0
            except (OSError,subprocess.SubprocessError):return False
        try:
            with open(SENSOR_PID) as f:pid=int(f.read())
            with open(f'/proc/{pid}/cmdline','rb') as f:return b'orion-radar-sensor' in f.read()
        except (OSError,ValueError):return False

    def lines(self,name):
        """Solo le righe nuove; al primo giro gli ultimi 4 MB."""
        path=FILES.get(name)
        if not path:return []
        try:
            st=os.stat(path)
            inode,pos=self.offsets.get(name,(st.st_ino,max(0,st.st_size-4_000_000)))
            if inode!=st.st_ino or pos>st.st_size:pos=0
            with open(path,'rb') as f:
                f.seek(pos)
                chunk=f.read()
            end=chunk.rfind(b'\n')+1
            self.offsets[name]=(st.st_ino,pos+end)
            self.broken.discard(name)
            return chunk[:end].decode('utf-8','replace').splitlines()
        except FileNotFoundError:return []
        except OSError:
            self.broken.add(name)
            return []

    @staticmethod
    def stamp(line):
        try:
            if re.match(r'\d{9,}\.\d',line):return float(line.split(' ',1)[0])
            if line[:4].isdigit() and line[4]=='-':
                return datetime.datetime.fromisoformat(line[:19].replace('T',' ')).timestamp()
            t=datetime.datetime.strptime(f'{datetime.date.today().year} {numbered(line[:15])}','%Y %m %d %H:%M:%S')
            return t.timestamp()
        except ValueError:return 0

    def poll(self):
        begin=time.time()
        slow=self.turn%3==0                                # le fonti pesanti una volta su tre (15 secondi)
        self.turn+=1
        since=self.since
        # firewall: molte porte diverse dallo stesso indirizzo in un minuto = scansione
        self.since=self.slow_since if slow else since
        for line in (self.source('firewall',['-k','--grep','SRC=.*DPT=']) if slow else []):
            m=re.match(r'(\d+\.\d+) .*?SRC=(\S+) .*?DPT=(\d+)',line)
            if not m or not self.foreign(m[2]):continue
            ts,ip,port=float(m[1]),m[2],int(m[3])
            q=self.ports[ip];q.append((ts,port))
            while q and ts-q[0][0]>60:q.popleft()
            if len({p for _,p in q})>=12:self.add(ts,'Scansione porte',ip,2)
        self.since=since
        alerts=self.source('sensore',['-t','orion-radar'])
        for line in alerts:
            m=re.match(r'(\d+\.\d+) .*?SCAN (\S+) (\S+) \d+',line)
            if m:self.add(float(m[1]),f'Scansione nmap {m[2]}',m[3],2)
        for line in alerts:
            m=re.match(r'(\d+\.\d+) .*?ALERT (\S+) (\S+) (\d+) (\d+)',line)
            if not m:continue
            kind={'FLOOD':f'Sovraccarico (DoS) porta {m[5]}','PING':'Sovraccarico di ping',
                  'BRUTE':f'Forza bruta sulla porta {m[5]}'}.get(m[2])
            if kind:self.add(float(m[1]),kind,m[3],3)
        self.since=self.slow_since if slow else since
        for line in (self.source('posta',['--grep','authentication failed|authenticator failed']) if slow else []):
            m=re.match(r'(\d+\.\d+) .*?(?:authentication failed|authenticator failed).*?\[([0-9a-fA-F]*[.:][0-9a-fA-F.:]+)\]',line) or \
              re.match(r'(\d+\.\d+) .*?\[([0-9a-fA-F]*[.:][0-9a-fA-F.:]+)\].*?authentication failed',line)
            if m and self.many(float(m[1]),'posta',m[2],5,WINDOW):self.add(float(m[1]),'Forza bruta posta',m[2],3)
        if slow:
            self.check_router()
            self.sensor=self.sensor_running()
        for line in (self.source('psad',['-t','psad']) if slow else []):
            ts=float(line.split(' ',1)[0]) if line[:1].isdigit() else 0
            m=re.search(r'scan detected(?: \((.*?)\))?: (\S+) ->',line)
            if m and several_ports(line):self.add(ts,(m[1] or 'Scansione porte').replace(' scan',''),m[2],2)
            m=re.search(r'src: (\S+) signature match: "(.*?)"',line)
            if m:
                if re.search(r'scan|nmap',m[2],re.I):self.add(ts,f'Scansione porte: {m[2]}',m[1],2)   # firma di scansione, non attacco
                elif abs(ts-self.scanners.get(m[1],-1e9))<=300:pass   # psad giudica dalla sola porta: è la scansione in corso
                elif 'communication attempt' in m[2]:self.add(ts,m[2],m[1],1)     # una bussata isolata, non un attacco
                else:self.add(ts,m[2],m[1],3)
        self.since=since
        if 'ssh' in FILES:logins=self.lines('ssh')
        elif HAS_JOURNAL:logins=self.journal('ssh',['-t','sshd','-t','sshd-session'])
        else:logins=[];self.broken.add('ssh')
        for line in logins:
            ok=re.search(r'sshd(?:-session)?\[\d+\]: Accepted \S+ for \S+ from (\S+)',line)
            if ok:
                ts=self.stamp(line)
                if sum(1 for t in self.fails[ok[1]] if 0<=ts-t<=WINDOW)>=5:
                    self.add(ts,'Intrusione SSH dopo molti errori',ok[1],3)
                else:
                    try:public=ipaddress.ip_address(ok[1]).is_global
                    except ValueError:public=False
                    if public:self.add(ts,'Accesso SSH riuscito da Internet',ok[1],2)
            m=re.search(r'sshd(?:-session)?\[\d+\]: (?:Failed \S+ for .*?|Invalid user .*?) from (\S+)',line)
            if not m:continue
            ts=self.stamp(line);q=self.fails[m[1]];q.append(ts)
            while q and ts-q[0]>WINDOW:q.popleft()
            if len(q)>=5:self.add(ts,'Forza bruta SSH',m[1],3)
            else:self.add(ts,'Accesso SSH fallito',m[1],1)
        for line in self.lines('ban'):
            m=re.search(r'\] Ban (\S+)',line)
            if m:self.add(self.stamp(line),'IP bloccato (fail2ban)',m[1],3)
        for line in [l for name in list(FILES) if name.startswith('web') for l in self.lines(name)]:
            m=re.match(r'(?:\S+:\d+ )?(\S+) .*?\[([^\]]+)\] (.*)',line)
            if not m:continue
            try:when=datetime.datetime.strptime(numbered(m[2]),'%d/%m/%Y:%H:%M:%S %z').timestamp()
            except ValueError:continue
            if WEB[0][1].search(m[3]):                  # richiesta di nmap: è la scansione, qualunque cosa chieda
                self.add(when,WEB[0][0],m[1],2)
                continue
            scanning=abs(when-self.scanners.get(m[1],-1e9))<=300
            if LOGIN_PAGE.match(m[3]) and self.many(when,'login',m[1],10,300):self.add(when,'Forza bruta login web',m[1],3)
            if not scanning and re.search(r'" 404 ',m[3]) and self.many(when,'404',m[1],30,60):self.add(when,'Ricerca di cartelle web',m[1],2)
            for kind,pattern in WEB:
                if pattern.search(m[3]):
                    attack=re.search(r'SQL|XSS|shell|comando|file di sistema|SSRF',kind)
                    # durante una scansione le semplici ricognizioni ne fanno parte; gli attacchi veri no
                    if attack or not scanning or 'Scan' in kind:self.add(when,kind,m[1],3 if attack else 2)
                    break
        self.since=begin-1
        if slow:self.slow_since=begin-1

    def snapshot(self):
        now=time.time()
        with self.lock:
            self.events=[e for e in self.events if now-e[1]<DAY]
            events=sorted((list(e) for e in self.events),key=lambda e:-e[1])
        live=[e for e in events if now-e[1]<WINDOW]
        level=0 if self.paused else max((e[4] for e in live),default=0)
        return {'events':events,'live':live,'level':level,'broken':sorted(self.broken),'sensor':self.sensor,'paused':self.paused,'ready':self.ready,
                'scans':sum(1 for e in events if e[4]==2),'attacks':sum(1 for e in events if e[4]==3)}
