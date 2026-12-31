from pathlib import Path
import subprocess,os,json,shutil
root=Path.cwd()
desktop=Path(subprocess.check_output(['xdg-user-dir','DESKTOP'],text=True).strip())
if not desktop.is_dir() or desktop==Path.home():raise SystemExit('Cartella desktop XDG non disponibile')
def entry(name,command,icon):
    return f"""[Desktop Entry]
Type=Application
Name={name}
Exec="{root}/scripts/{command}"
Icon={root}/assets/icons/{icon}.png
Terminal=false
Categories=Utility;
"""
for name,title,command in [('control','ORION Control Center','center.sh'),('orion','ORION','start.sh')]:
    Path('scripts/'+name+'.desktop').write_text(entry(title,command,'orion'))
app=Path.home()/'.local/share/applications/orion-center.desktop'
target=root/'scripts/control.desktop'
if not app.is_symlink() or app.resolve()!=target:
    app.symlink_to(target)
link=desktop/'NetSkyDiver ORION.desktop'
record=Path('backups/launcher.json')
if link.is_symlink() or (link.exists() and (not record.exists() or link.read_text()!=json.loads(record.read_text())['content'])):
    raise SystemExit('Collegamento preesistente protetto: '+str(link))
data=entry('NetSkyDiver ORION','theme.sh','netsky-glass-orion')
link.write_text(data)
link.chmod(0o755)
record.write_text(json.dumps(dict(path=str(link),content=data)))
subprocess.run(['gio','set',str(link),'metadata::trusted','true'],check=False)
print(link)
