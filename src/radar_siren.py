"""Avvisi vocali del radar: scansione, attacco, sistema di nuovo sicuro."""
import json,os,shutil,subprocess,time

LOGS=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'logs')
AUDIO=os.path.join(os.path.dirname(LOGS),'assets','audio')       # voci generate con Kokoro (Apache 2.0)
VOICES={'attacco':'sotto_attacco.wav','scansione':'scansione_in_corso.wav','sicuro':'sistema_sicuro.wav'}
PAUSE=30                                                   # secondi minimi prima di ripetere lo stesso avviso

class Siren:
    def __init__(self,folder=LOGS):
        self.settings=os.path.join(folder,'radar-sirena.json')
        self.known=set()
        self.started=time.time()
        self.last={}
        self.alarm=False                                   # il radar era giallo o rosso
        self.process=None
        try:
            with open(self.settings) as f:self.enabled=bool(json.load(f)['accesa'])
        except (OSError,ValueError,KeyError):self.enabled=True

    def toggle(self):
        self.enabled=not self.enabled
        if not self.enabled:self.stop()
        try:
            with open(self.settings,'w') as f:json.dump({'accesa':self.enabled},f)
        except OSError as error:print('radar:',error,flush=True)
        return self.enabled

    def check(self,state):
        """Annuncia un nuovo attacco, una nuova scansione e il ritorno al verde."""
        if state.get('paused'):                            # in pausa: silenzio
            self.alarm=False
            self.stop()
            return
        now,new=time.time(),set()
        for first,last,kind,ip,level,count in state['events']:
            if level<2 or (first,ip,level) in self.known:continue
            self.known.add((first,ip,level))
            if last>self.started-5 and now-last<120:new.add(level)
        if new:
            self.say('attacco' if 3 in new else 'scansione',now)
        green=state['level']<2 and state['ready'] and state['sensor'] and not state['broken']
        if state['level']>=2:self.alarm=True
        elif self.alarm and green:
            self.alarm=False
            self.say('sicuro',now)

    def say(self,name,now):
        if self.enabled and now-self.last.get(name,0)>=PAUSE:
            self.last[name]=now
            self.play(name)

    def play(self,name):
        player=next((p for p in (shutil.which(n) for n in ('pw-play','paplay','aplay')) if p),None)
        if not player:return print('radar: nessun programma per l’audio',flush=True)
        try:
            self.stop()
            print('radar: voce',name,flush=True)
            self.process=subprocess.Popen([player,os.path.join(AUDIO,VOICES[name])],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError as error:print('radar:',error,flush=True)

    def stop(self):
        if self.process and self.process.poll() is None:self.process.terminate()
