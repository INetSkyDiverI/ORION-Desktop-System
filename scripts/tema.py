#!/usr/bin/env python3
"""Tema ORION HUD per XFCE: icone 3D, menu e barre.

Uso, come utente della sessione grafica:
    python3 scripts/tema.py installa [--senza-cornice]
    python3 scripts/tema.py rimuovi
Servono Pillow, xfconf-query e XFCE 4.16 o successivo.
"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()
DATA = Path(os.environ.get('XDG_DATA_HOME') or HOME / '.local/share')
CONF = Path(os.environ.get('XDG_CONFIG_HOME') or HOME / '.config')
DIR = DATA / 'orion-tema'
ICONS = DATA / 'icons' / 'ORION-HUD'
CSS = CONF / 'gtk-3.0' / 'gtk.css'
STATE = DIR / 'precedente.json'
BEGIN, END = '/* === ORION tema (inizio) === */', '/* === ORION tema (fine) === */'
LANCZOS = getattr(Image, 'Resampling', Image).LANCZOS            # Pillow < 9.1 (Slackware 15)

# nome cercato da XFCE -> icona del progetto
MAPPA = {
    'places': {'folder': 'cartella', 'inode-directory': 'cartella', 'user-trash': 'cestino',
               'user-trash-full': 'cestino-pieno', 'user-home': 'home', 'user-desktop': 'm-scrivania'},
    'devices': {'drive-harddisk': 'disco'},
    'apps': {'org.xfce.terminalemulator': 'terminali', 'utilities-terminal': 'terminali', 'org.xfce.terminal': 'terminali',
             'org.xfce.filemanager': 'cartella', 'system-file-manager': 'cartella', 'org.xfce.thunar': 'cartella',
             'org.xfce.webbrowser': 'netskymonitor', 'org.xfce.appfinder': 'm-cerca', 'org.xfce.mailreader': 'm-mail',
             'org.xfce.about': 'm-info', 'org.xfce.panel.showdesktop': 'm-scrivania'},
    'categories': {'applications-accessories': 'm-accessori', 'applications-electronics': 'm-chip',
                   'applications-games': 'vendetta', 'applications-graphics': 'm-grafica',
                   'applications-multimedia': 'm-musica', 'applications-internet': 'netskymonitor',
                   'applications-network': 'netskymonitor', 'applications-office': 'm-ufficio',
                   'applications-system': 'm-sistema', 'applications-development': 'm-sviluppo',
                   'applications-science': 'm-scienza', 'applications-education': 'm-scienza',
                   'applications-other': 'm-altro', 'preferences-desktop': 'm-sistema', 'preferences-system': 'm-sistema'},
    'actions': {'xfsm-logout': 'm-esci', 'system-log-out': 'm-esci'},
}
CONTESTI = {'places': 'Places', 'devices': 'Devices', 'apps': 'Applications', 'categories': 'Categories', 'actions': 'Actions'}


# ------------------------------------------------------------------ disegni
def cornice():
    """riquadro a vetro come quelli dell'HUD, 256 x 256"""
    S, K = 256, 4
    W = S * K

    def pts(a, c):
        b = S - a
        return [(x * K, y * K) for x, y in ((a, a + c), (a + c, a), (b - c, a), (b, a + c), (b, b - c), (b - c, b), (a + c, b), (a, b - c))]
    outer, inner = pts(6, 30), pts(17, 25)
    mask = Image.new('L', (W, W), 0)
    ImageDraw.Draw(mask).polygon(outer, fill=255)
    grad = Image.new('RGBA', (1, S))
    for y in range(S):
        grad.putpixel((0, y), tuple(int(a + (b - a) * y / S) for a, b in zip((82, 94, 108), (22, 29, 40))) + (222,))
    img = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    img.paste(grad.resize((W, W)), (0, 0), mask)
    shine = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(shine).ellipse((-60 * K, -160 * K, 316 * K, 104 * K), fill=(255, 255, 255, 30))
    shine = shine.filter(ImageFilter.GaussianBlur(8 * K))
    shine.putalpha(ImageChops.multiply(shine.getchannel('A'), mask))
    img.alpha_composite(shine)
    glow = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(glow).line(outer + outer[:2], fill=(200, 225, 245, 170), width=10 * K)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4 * K)))
    d = ImageDraw.Draw(img)
    d.line(outer + outer[:2], fill=(240, 247, 252, 255), width=5 * K)
    d.line(inner + inner[:2], fill=(225, 238, 248, 125), width=2 * K)
    for line in ([(6, 74), (6, 36), (36, 6), (96, 6)], [(160, 250), (220, 250), (250, 220), (250, 182)]):
        d.line([(x * K, y * K) for x, y in line], fill=(255, 255, 255, 255), width=8 * K)
    return img.resize((S, S), LANCZOS)


def tagliato(w, h, c):
    return [(.5, c), (c, .5), (w - c, .5), (w - .5, c), (w - .5, h - c), (w - c, h - .5), (c, h - .5), (.5, h - c)]


def squadre(d, w, h, c, lx, ly, width, K, alto=True, basso=True):
    """linee bianche in alto a sinistra e in basso a destra"""
    e, f = w - .9, h - .9
    linee = []
    if alto:
        linee.append([(.9, ly), (.9, c + .2), (c + .2, .9), (lx, .9)])
    if basso:
        linee.append([(w - lx, f), (w - c - .2, f), (e, h - c - .2), (e, h - ly)])
    for line in linee:
        d.line([(x * K, y * K) for x, y in line], fill=(255, 255, 255, 255), width=int(width * K), joint='curve')


def pezzo(path, w, h, c, lx, ly, width, bordo=None, **kw):
    K = 8
    img = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if bordo:
        p = [(x * K, y * K) for x, y in tagliato(w, h, c)]
        d.line(p + p[:2], fill=bordo, width=int(1.1 * K), joint='curve')
    squadre(d, w, h, c, lx, ly, width, K, **kw)
    img.resize((w, h), LANCZOS).save(path)


def menu_angoli(path):
    K, S, C, R = 8, 160, 7, 12
    W = S * K
    oct_ = [(x * K, y * K) for x, y in tagliato(S, S, C)]
    inside = Image.new('L', (W, W), 0)
    ImageDraw.Draw(inside).polygon(oct_, fill=255)
    ImageDraw.Draw(inside).rounded_rectangle((0, 0, W - 1, W - 1), R * K, fill=0)   # lì c'è già lo sfondo del menu
    img = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    img.paste(Image.new('RGBA', (W, W), (88, 130, 170, 240)), (0, 0), inside)
    low = inside.copy()
    ImageDraw.Draw(low).rectangle((0, 0, W, W // 2), fill=0)
    img.paste(Image.new('RGBA', (W, W), (11, 25, 44, 247)), (0, 0), low)
    d = ImageDraw.Draw(img)
    d.line(oct_ + oct_[:2], fill=(138, 172, 202, 255), width=int(1.4 * K), joint='curve')
    squadre(d, S, S, C, 70, 46, 2.2, K)
    img.resize((S, S), LANCZOS).save(path)


# ------------------------------------------------------------------ XFCE
def run(*a):
    return subprocess.run(a, capture_output=True, text=True).stdout.strip()


def xf(channel, key, value=None, kind=None):
    base = ['xfconf-query', '-c', channel, '-p', key]
    if value is None:
        r = subprocess.run(base, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    extra = ['-n', '-t', kind] if kind else []
    subprocess.run(base + extra + ['-s', value], check=True)


def elenco(channel, key):
    """valori di una proprietà a lista"""
    return [x.strip() for x in (xf(channel, key) or '').splitlines() if x.strip().isdigit()]


def plugin():
    keys = run('xfconf-query', '-c', 'xfce4-panel', '-l').splitlines()
    return {k.rsplit('-', 1)[1]: xf('xfce4-panel', k) for k in keys if re.fullmatch(r'/plugins/plugin-\d+', k)}


def dock():
    """primo e ultimo pulsante di ogni barra che non occupa tutto lo schermo"""
    keys = run('xfconf-query', '-c', 'xfce4-panel', '-l').splitlines()
    tipi, result = plugin(), []
    for k in keys:
        m = re.fullmatch(r'/panels/(panel-\d+)/plugin-ids', k)
        if not m:
            continue
        length = (xf('xfce4-panel', f'/panels/{m[1]}/length') or '100').replace(',', '.')
        if float(length) >= 90:
            continue
        buttons = [f'#{tipi[i]}-{i} button' for i in elenco('xfce4-panel', k)
                   if tipi.get(i) in ('launcher', 'showdesktop', 'directorymenu', 'applicationsmenu', 'whiskermenu', 'actions')]
        if buttons:
            every = [f'#{tipi[i]}-{i} button' for i in elenco('xfce4-panel', k) if i in tipi]
            result.append((every, buttons[0], buttons[-1]))
    return result


def foglio_di_stile():
    base = DIR.as_uri()
    css = (ROOT / 'assets/theme/xfce.css').read_text(encoding='utf-8')
    for every, first, last in dock():
        css += f'''
{', '.join(every)} {{ border: 1px solid rgba(152, 192, 222, 0.58); border-radius: 5px; border-image: none; }}
{first} {{ margin: 0; border-color: transparent; border-radius: 6px; border-image: url("{base}/dock-alto.png") 20 / 20px stretch; }}
{last} {{ margin: 0; border-color: transparent; border-radius: 6px; border-image: url("{base}/dock-basso.png") 20 / 20px stretch; }}
'''
        if first == last:
            css += f'{first} {{ border-image: url("{base}/pulsante.png") 12 16 / 12px 16px stretch; }}\n'
    return css.replace('@D@', base)


def senza_blocco(text):
    return re.sub(r'\n?' + re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n?', '', text, flags=re.S)


def icone(framed):
    sources = ROOT / 'assets/icons/desktop'
    base = cornice() if framed else None
    previous = xf('xsettings', '/Net/IconThemeName') or 'Adwaita'
    if previous == 'ORION-HUD':
        previous = json.loads(STATE.read_text())['tema'] or 'Adwaita'
    shutil.rmtree(ICONS, ignore_errors=True)
    for group, names in MAPPA.items():
        (ICONS / group).mkdir(parents=True, exist_ok=True)
        for name, source in names.items():
            art = Image.open(sources / (source + '.png')).convert('RGBA')
            if framed:
                img = base.copy()
                img.alpha_composite(art.resize((188, 188), LANCZOS), (34, 34))
            else:
                img = art
            img.save(ICONS / group / (name + '.png'))
    index = (f'[Icon Theme]\nName=ORION HUD\nComment=Icone 3D di ORION\nInherits={previous},Adwaita,hicolor\n'
             f'Directories={",".join(MAPPA)}\n')
    for group in MAPPA:
        index += f'\n[{group}]\nSize=128\nMinSize=16\nMaxSize=512\nType=Scalable\nContext={CONTESTI[group]}\n'
    (ICONS / 'index.theme').write_text(index)
    if shutil.which('gtk-update-icon-cache'):
        run('gtk-update-icon-cache', '-f', str(ICONS))


def riavvia():
    if run('pgrep', '-x', 'xfce4-panel'):
        subprocess.Popen(['xfce4-panel', '--restart'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if run('pgrep', '-x', 'xfdesktop'):
        run('xfdesktop', '--reload')


def installa(framed=True):
    if xf('xsettings', '/Net/IconThemeName') is None:
        sys.exit('Impostazioni XFCE non raggiungibili: eseguire dentro la sessione grafica, come utente normale.')
    DIR.mkdir(parents=True, exist_ok=True)
    CSS.parent.mkdir(parents=True, exist_ok=True)
    old = CSS.read_text(encoding='utf-8') if CSS.exists() else None
    menu_plugins = {i: t for i, t in plugin().items() if t in ('applicationsmenu', 'whiskermenu')}
    if not STATE.exists():                                   # la prima volta si ricorda com'era
        if old is not None:
            (DIR / 'gtk.css.originale').write_text(old, encoding='utf-8')
        STATE.write_text(json.dumps({
            'tema': xf('xsettings', '/Net/IconThemeName'),
            'css_esisteva': old is not None,
            'pulsanti': {i: xf('xfce4-panel', f'/plugins/plugin-{i}/button-icon') for i in menu_plugins}}, indent=2))
    icone(framed)
    menu_angoli(DIR / 'menu-angoli.png')
    pezzo(DIR / 'pulsante.png', 48, 40, 4.5, 14, 10, 1.8, bordo=(152, 192, 222, 165))
    pezzo(DIR / 'voce.png', 64, 32, 4.5, 23, 11, 1.8, bordo=(164, 211, 240, 230))
    pezzo(DIR / 'dock-alto.png', 40, 40, 5, 20, 19, 2, basso=False)
    pezzo(DIR / 'dock-basso.png', 40, 40, 5, 20, 19, 2, alto=False)
    shutil.copyfile(ROOT / 'assets/icons/desktop/terminale-led.png', DIR / 'teschio.png')
    text = senza_blocco(old or '')
    CSS.write_text(text + f'\n{BEGIN}\n{foglio_di_stile()}\n{END}\n', encoding='utf-8')
    for i in menu_plugins:
        xf('xfce4-panel', f'/plugins/plugin-{i}/button-icon', str(DIR / 'teschio.png'), 'string')
    xf('xsettings', '/Net/IconThemeName', 'ORION-HUD')
    riavvia()
    print('Tema ORION HUD installato. Per tornare indietro: python3 scripts/tema.py rimuovi')


def rimuovi():
    if not STATE.exists():
        print('Il tema ORION non risulta installato.')
        return
    state = json.loads(STATE.read_text())
    if CSS.exists():
        text = senza_blocco(CSS.read_text(encoding='utf-8'))
        if text.strip() or state['css_esisteva']:
            CSS.write_text(text, encoding='utf-8')
        else:
            CSS.unlink()
    for i, value in state['pulsanti'].items():
        if value is None:
            run('xfconf-query', '-c', 'xfce4-panel', '-p', f'/plugins/plugin-{i}/button-icon', '-r')
        else:
            xf('xfce4-panel', f'/plugins/plugin-{i}/button-icon', value)
    if xf('xsettings', '/Net/IconThemeName') == 'ORION-HUD' and state['tema']:
        xf('xsettings', '/Net/IconThemeName', state['tema'])
    shutil.rmtree(ICONS, ignore_errors=True)
    shutil.rmtree(DIR, ignore_errors=True)
    riavvia()
    print('Tema ORION HUD rimosso: ripristinato quello di prima.')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['installa'] and set(args[1:]) <= {'--senza-cornice'}:
        installa('--senza-cornice' not in args)
    elif args == ['rimuovi']:
        rimuovi()
    else:
        sys.exit(__doc__)
