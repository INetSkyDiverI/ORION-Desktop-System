import time,datetime
import wallpaper_manager as wall
from settings import transaction

def refresh(c):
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
