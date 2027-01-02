import time,datetime
from pathlib import Path
import wallpaper_manager as wall
from settings import transaction

def boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()

def refresh(c):
    boot=boot_id()
    if c['Rotazione'] and c.get('boot')!=boot:
        # Primo giro dopo un riavvio: si riparte dal Sole (primo file in ordine).
        with transaction() as current:
            if not current['Rotazione']:return
            current.update(index=0,queue=[],boot=boot)
            wall.change(current,0)
            current['due']=time.time()+current['Secondi']
        return
    active=wall.state.exists()
    due=c.get('due',0)
    now=time.time()
    day=datetime.date.today().isoformat()
    if c['Rotazione'] and (now>=due or not active):
        with transaction() as current:
            if not current['Rotazione']:return
            due=current.get('due',0)
            if not wall.state.exists():
                wall.change(current,0)
                current['due']=now+current['Secondi']
            elif now>=due:
                wall.change(current,1)
                interval=current['Secondi']
                current['due']=due+interval if now-due<interval else now+interval
    elif active and c['Calendario'] and c.get('day')!=day:
        with transaction() as current:
            if wall.state.exists() and current['Calendario']:
                pending=current['queue']
                wall.change(current,0)
                current['queue']=pending
