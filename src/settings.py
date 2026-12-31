import os,json,fcntl
from pathlib import Path
from contextlib import contextmanager
config=Path('config/config.json')
defaults=Path('config/default.json')
def load():
    return json.loads(config.read_text())
@contextmanager
def transaction():
    with open('logs/config.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        c=load()
        yield c
        tmp=config.with_suffix('.tmp')
        tmp.write_text(json.dumps(c,indent=2,ensure_ascii=False))
        tmp.replace(config)
def autostart(enabled=None):
    link=Path.home()/'.config/autostart/orion-preview.desktop'
    target=Path('scripts/orion.desktop').resolve()
    if enabled and not link.exists():
        link.parent.mkdir(parents=True,exist_ok=True)
        link.symlink_to(target)
    owned=link.is_symlink() and link.readlink()==target
    if enabled is False and owned:
        link.unlink()
        return False
    return owned
