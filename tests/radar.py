# Prove del radar: registri simulati, sirena, funzionamento senza systemd.
import os,sys,tempfile,time,datetime
sys.path.insert(0,(sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src')))
import threat_monitor as t
t.HAS_JOURNAL=True
d=tempfile.mkdtemp(); os.makedirs(d+'/s'); t.CLEARED=d+'/logs/pulito.json'; t.PAUSED=d+'/logs/pausa.json'; t.GATEWAY=d+'/logs/router.json'
now=datetime.datetime.now().astimezone()
iso=now.strftime('%Y-%m-%dT%H:%M:%S'); web=now.strftime('%d/%b/%Y:%H:%M:%S %z')
w=lambda ip,req,agent='Mozilla':f'{ip} - - [{web}] "GET {req} HTTP/1.1" 404 1 "-" "{agent}"'
files={'ssh':[f'{iso} h sshd[1]: Failed password for root from 203.0.113.1 port 5 ssh2']*6+[f'{iso} h sshd[1]: Invalid user a from 203.0.113.2 port 5'],
 'ban':[f'{iso},000 fail2ban.actions [1]: NOTICE [sshd] Ban 203.0.113.3'],
 'web':[w('203.0.113.4','/','Nmap Scripting Engine'),w('203.0.113.5','/','sqlmap/1.0'),w('203.0.113.6','/../../../etc/passwd'),
        w('203.0.113.7','/a?id=1+union+select+1'),w('203.0.113.8','/.env'),w('203.0.113.9','/?x=${jndi:ldap://a}'),w('203.0.113.10','/index.html')]}
print('registri web letti:',sorted(v for k,v in t.FILES.items() if k.startswith('web')))
files['web altro']=['sito.example:443 '+w('203.0.113.11','/.git/config')]
t.FILES={}
for k,v in files.items():
    t.FILES[k]=f'{d}/{k}.log'; open(t.FILES[k],'w').write('\n'.join(v)+'\n')
m=t.Monitor(); m.journal=lambda *a:[]; m.poll()
for e in sorted(m.events,key=lambda e:e[3]):print(' ',e[3],e[2],'(gravità %d)'%e[4])
m.clear('203.0.113.1'); assert all(e[3]!='203.0.113.1' for e in m.events) and m.events
m.clear(); assert not m.events
m2=t.Monitor(); m2.journal=lambda *a:[]; m2.poll(); assert not m2.events, m2.events     # resta pulito dopo il riavvio
m2.add(time.time()+2,'Scansione nmap SYN','203.0.113.1',2); assert len(m2.events)==1   # i nuovi compaiono
print('pulizia: prove superate')
f=t.several_ports
assert not f('scan detected: a -> b tcp: [22] flags: SYN tcp pkts: 4 DL: 2')
assert not f('scan detected: a -> b tcp: [22-25] flags: SYN tcp pkts: 40 DL: 2')
assert f('scan detected: a -> b tcp: [1-8080] flags: SYN tcp pkts: 100 DL: 3')
print('filtro psad: prove superate')
t.FILES={k:f'{d}/n-{k}.log' for k in ('ssh','web','ban')}
open(t.FILES['ban'],'w').close()
hit=lambda ip,req,code=404:f'{ip} - - [{web}] "{req} HTTP/1.1" {code} 1 "-" "x"'
new={'web':[hit('203.0.113.20','GET /?q=<script>'),hit('203.0.113.21','GET /c99.php'),hit('203.0.113.22','POST /boaform/a'),
   hit('203.0.113.23','GET /?u=http://169.254.169.254/'),hit('203.0.113.24','CONNECT example.com:443',405),hit('203.0.113.25','GET /phpmyadmin/'),
   hit('203.0.113.26','GET /phpmyadmin/',200)]+[hit('203.0.113.27',f'GET /p{i}') for i in range(30)]+[hit('203.0.113.28','POST /wp-login.php',200)]*10,
  'ssh':[f'{iso} h sshd[1]: Failed password for root from 203.0.113.30 port 5 ssh2']*5+[f'{iso} h sshd[1]: Accepted password for root from 203.0.113.30 port 5 ssh2',
   f'{iso} h sshd[1]: Accepted publickey for u from 8.8.8.8 port 5 ssh2',f'{iso} h sshd[1]: Accepted password for u from 192.168.77.5 port 5 ssh2']}
for k,v in new.items():open(t.FILES[k],'w').write('\n'.join(v)+'\n')
j={'sensore':[f'{time.time()} h orion-radar[1]: ALERT FLOOD 203.0.113.40 200 80',f'{time.time()} h orion-radar[1]: ALERT PING 203.0.113.41 100 0',f'{time.time()} h orion-radar[1]: ALERT BRUTE 203.0.113.42 30 445'],
   'posta':[f'{time.time()} h postfix/smtpd[1]: warning: unknown[203.0.113.43]: SASL LOGIN authentication failed']*5}
t.CLEARED=d+'/n/pulito.json'; t.GATEWAY=d+'/n/router.json'
m=t.Monitor(); m.journal=lambda name,a:j.get(name,[]); m.router=lambda:('192.168.77.1','aa'); m.poll()
m.router=lambda:('192.168.77.1','bb'); m.check_router()
for e in sorted(m.events,key=lambda e:e[3]):print(' ',e[3],e[2],e[4])
got={e[3] for e in m.events}
assert {'203.0.113.%d'%i for i in (20,21,22,23,24,25,27,28,30,40,41,42,43)}|{'8.8.8.8','192.168.77.1'}<=got,got
assert '203.0.113.26' not in got and '192.168.77.5' not in got
m.clear('192.168.77.1'); m.check_router(); assert all(e[3]!='192.168.77.1' for e in m.events)
import radar_detail
for e in m.events: assert radar_detail.advice(e[2])[2]
print('nuovi rilevamenti: prove superate')
import radar_siren
sir=radar_siren.Siren(d+'/s'); played=[]; sir.play=played.append
now=time.time(); ev=lambda lv,ago,ip:[now-ago,now-ago,'x',ip,lv,1]
st=lambda level,*e:{'events':list(e),'level':level,'ready':True,'sensor':True,'broken':[]}
sir.check(st(0,ev(3,4000,'a'))); assert played==[]                        # eventi vecchi: silenzio
sir.check(st(2,ev(2,0,'b'))); sir.check(st(2,ev(2,0,'b'))); assert played==['scansione']
sir.check(st(3,ev(3,0,'c'),ev(2,0,'b'))); assert played[-1]=='attacco'
sir.check(st(0)); sir.check(st(0)); assert played==['scansione','attacco','sicuro']
sir.last={}; sir.toggle(); sir.check(st(3,ev(3,0,'e'))); assert len(played)==3      # spenta
assert radar_siren.Siren(d+'/s').enabled is False
for name in radar_siren.VOICES.values():assert os.path.getsize(os.path.join(radar_siren.AUDIO,name))>50000
print('sirena: prove superate')
# senza journal (Slackware): tutto arriva da file
t.HAS_JOURNAL=False
t.FILES={k:f'{d}/s-{k}.log' for k in ('ssh','sensore')}
sys_time='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[time.localtime().tm_mon-1]+time.strftime(' %e %H:%M:%S')   # come syslog: mese in inglese
open(t.FILES['ssh'],'w').write(f'{sys_time} h sshd[1]: Failed password for root from 203.0.113.60 port 5 ssh2\n'*5)
open(t.FILES['sensore'],'w').write(f'{time.time():.1f} h orion-radar: SCAN SYN 203.0.113.61 12\n{time.time():.1f} h orion-radar: ALERT BRUTE 203.0.113.62 30 22\n')
t.CLEARED=d+'/z/pulito.json'; t.GATEWAY=d+'/z/router.json'
m=t.Monitor(); m.router=lambda:(None,None); m.poll()
assert {'203.0.113.60','203.0.113.61','203.0.113.62'}<={e[3] for e in m.events},m.events
assert not m.snapshot()['broken'],m.broken
print('senza systemd: prove superate')
t.HAS_JOURNAL=True; t.FILES={}
t.CLEARED=d+'/p/pulito.json'; t.PAUSED=d+'/p/pausa.json'; t.GATEWAY=d+'/p/router.json'
m=t.Monitor(); m.journal=lambda *a:[]
assert m.toggle_pause() is True
m.add(time.time(),'Forza bruta SSH','203.0.113.70',3); assert not m.events and m.snapshot()['level']==0
assert t.Monitor().paused is True                                          # resta in pausa dopo il riavvio
during=time.time()
assert m.toggle_pause() is False
m.add(during,'Forza bruta SSH','203.0.113.70',3); assert not m.events      # accaduto in pausa: ignorato
m.add(time.time()+1,'Forza bruta SSH','203.0.113.70',3); assert m.snapshot()['level']==3
sir=radar_siren.Siren(d+'/s'); sir.enabled=True; sir.alarm=True; said=[]; sir.play=said.append
sir.check({'paused':True,'events':[],'level':0}); assert not said and not sir.alarm
print('pausa: prove superate')
t.HAS_JOURNAL=True; t.FILES={'web':d+'/q.log','psad':d+'/q2.log'}
t.CLEARED=d+'/q/pulito.json'; t.PAUSED=d+'/q/pausa.json'; t.GATEWAY=d+'/q/router.json'
hit=lambda req,code=404,agent='x':f'203.0.113.80 - - [{web}] "{req} HTTP/1.1" {code} 1 "-" "{agent}"'
open(t.FILES['web'],'w').write('\n'.join([hit(f'GET /p{i}') for i in range(40)]+[hit('GET /.git/HEAD'),hit('GET /phpmyadmin/'),
    hit('GET /x/../../etc/passwd',404,'Mozilla/5.0 (compatible; Nmap Scripting Engine)'),hit('GET /?id=1+union+select+1')])+'\n')
m=t.Monitor(); m.router=lambda:(None,None)
m.journal=lambda name,a:{'sensore':[f'{time.time()} h orion-radar[1]: SCAN SYN 203.0.113.80 12'],
    'psad':[f'{time.time()} h psad[1]: src: {ip} signature match: "{sig}"' for ip,sig in (('203.0.113.81','ET SCAN NMAP -sS window 1024'),
        ('203.0.113.80','P2P napster communication attempt'),('203.0.113.82','MISC MS Terminal Server communication attempt'))]}.get(name,[])
m.poll()
got=sorted((e[3],e[2],e[4]) for e in m.events); print(got)
if len(got)<3: print('DBG', repr(open(t.FILES['web']).read()[-400:]), t.WEB[0][1].pattern, m.scanners)
assert [g for g in got if g[0]=='203.0.113.80' and g[2]==3]==[('203.0.113.80','SQL injection',3)]     # resta solo l'attacco vero
assert len([g for g in got if g[0]=='203.0.113.80'])==2                                             # una scansione + un attacco
assert [g[2] for g in got if g[0]=='203.0.113.81']==[2]
assert [g[2] for g in got if g[0]=='203.0.113.82']==[1]
print('scansione distinta dagli attacchi: prove superate')
