"""Finestra di dettaglio di un indirizzo segnalato dal radar: tipo di attacco e soluzioni."""
import ipaddress,os,re,shutil,subprocess,time,gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,Gdk,GLib

SEVERITY={1:('BASSA','#9fc0d8'),2:('MEDIA','#ffbe5a'),3:('ALTA','#ff585c')}

UPGRADE=('sudo apt update && sudo apt upgrade' if shutil.which('apt-get') else
         'sudo pacman -Syu' if shutil.which('pacman') else 'su -c "slackpkg update && slackpkg upgrade-all"')
WEBLOG='/var/log/apache2/*access.log' if os.path.isdir('/var/log/apache2') else '/var/log/httpd/*access*'
BLOCK='Se l’indirizzo non è tuo, bloccalo con il comando qui sotto.'
LOG='Guarda le richieste: grep {ip} '+WEBLOG
UPDATE='Tieni aggiornati sistema e applicazioni: '+UPGRADE
KNOWN=[                                                    # (parola chiave, titolo, spiegazione, soluzioni)
 ('sovraccarico di ping','Sovraccarico di ping (ICMP flood)','Raffica di ping per saturare rete o processore.',
  [BLOCK,'Sul router attiva la protezione DoS e non rispondere ai ping da Internet.']),
 ('sovraccarico','Sovraccarico di connessioni (SYN flood / DoS)','Centinaia di richieste in pochi secondi per rendere il servizio irraggiungibile.',
  ['Controlla che i cookie SYN siano attivi: sysctl net.ipv4.tcp_syncookies (deve valere 1).','Sul router attiva la protezione DoS.',BLOCK]),
 ('forza bruta sulla porta','Connessioni a raffica su un servizio con password','Tante connessioni nuove in un minuto: di solito qualcuno prova molte password.',
  ['Guarda quale programma usa la porta: sudo ss -ltnp','Usa password lunghe e diverse; spegni il servizio se non serve.',
   'Non rendere quella porta raggiungibile da Internet.',BLOCK]),
 ('forza bruta posta','Forza bruta sulla posta','Qualcuno prova password sul server di posta.',
  ['Cambia le password deboli delle caselle.','Se non invii posta da fuori, non esporre la porta 25.',BLOCK]),
 ('login web','Forza bruta su una pagina di accesso','Molti invii alla pagina di login in pochi minuti.',
  [LOG,'Usa password lunghe e un secondo fattore.','Attiva una regola fail2ban per la pagina di login.',BLOCK]),
 ('cartelle web','Ricerca di cartelle e file nascosti','Un programma prova tanti indirizzi a caso sul sito (gobuster, dirbuster).',
  [LOG,'Togli dal sito copie di backup, file di prova e cartelle di installazione.',BLOCK]),
 ('xss','Cross-site scripting (XSS)','Provano a inserire codice nelle pagine, per colpire chi le visita.',
  [LOG,'Il sito deve controllare e codificare ciò che gli utenti inviano.',UPDATE,BLOCK]),
 ('web shell','Ricerca di web shell','Cercano una porta di servizio PHP, o una falla per installarla.',
  [LOG,'Se la richiesta ha avuto risposta 200, controlla subito i file in /var/www.',UPDATE,BLOCK]),
 ('router e iot','Attacco automatico a router e dispositivi IoT','Botnet (tipo Mozi o Mirai) che provano falle di router e telecamere.',
  ['Su un server web di solito va a vuoto.','Aggiorna il firmware del router e cambia la password di fabbrica.',BLOCK]),
 ('ssrf','Richiesta interna forzata (SSRF)','Provano a far leggere al server indirizzi interni con credenziali.',[LOG,UPDATE,BLOCK]),
 ('proxy','Tentativo di usare il server come proxy','Vogliono far passare il loro traffico attraverso il tuo indirizzo.',
  ['Controlla che il proxy di Apache sia spento: apache2ctl -M | grep proxy',LOG,BLOCK]),
 ('pannelli','Ricerca di pannelli di amministrazione','Cercano phpMyAdmin e pannelli simili.',
  [LOG,'Limita i pannelli alla sola rete di casa.',BLOCK]),
 ('intrusione ssh','POSSIBILE INTRUSIONE VIA SSH','Dopo molti errori qualcuno è entrato. Se non sei stato tu, il server è compromesso.',
  ['Controlla chi è collegato: who ; last -a | head','Cambia subito la password da un PC sicuro: passwd',
   'Controlla le chiavi autorizzate: cat ~/.ssh/authorized_keys','Se non riconosci l’accesso, scollega il server dalla rete.']),
 ('riuscito da internet','Accesso SSH riuscito da Internet','Qualcuno è entrato da un indirizzo pubblico.',
  ['Se eri tu fuori casa, non fare nulla.','Altrimenti cambia password e controlla: last -a | head','Meglio le chiavi SSH e nessuna password.']),
 ('arp spoofing','Possibile ARP spoofing (attacco nel mezzo)',
  'Il router risponde con una scheda di rete diversa: un dispositivo di casa potrebbe fingersi il router per leggere il traffico. Succede anche se hai cambiato router.',
  ['Se hai appena sostituito il router, premi «Togli dal radar».','Confronta il MAC qui sopra con quello scritto sull’etichetta del router.',
   'Se è diverso, cerca il dispositivo con quel MAC nell’elenco del router e scollegalo.','Cambia la password del Wi-Fi.']),
]

def advice(kind):
    """(tipo di attacco, cosa sta succedendo, soluzioni)."""
    k=kind.lower()
    for key,title,what,fixes in KNOWN:
        if key in k:return title,what,list(fixes)
    if 'fin' in k.split() or 'null' in k or 'xmas' in k:
        return ('Scansione nascosta (FIN / NULL / XMAS)',
                'Qualcuno sonda le porte con pacchetti anomali, per aggirare i controlli. Non capita per errore.',
                ['Blocca l’indirizzo con il comando qui sotto.',
                 'Lascia aperte solo le porte che servono davvero.',
                 'Tieni aggiornato il sistema: '+UPGRADE])
    if 'udp' in k:
        return ('Scansione di porte UDP','Qualcuno cerca servizi UDP (DNS, SNMP, VPN, condivisioni).',
                ['Controlla i servizi UDP attivi: sudo ss -lunp','Spegni quelli che non usi.',
                 'Se l’indirizzo non è tuo, bloccalo con il comando qui sotto.'])
    if 'nmap' in k or 'porte' in k:
        return ('Scansione di porte (ricognizione)',
                'Qualcuno sta cercando quali porte e servizi sono aperti. È di solito il primo passo prima di un attacco: '
                'di per sé non entra nel computer.',
                ['Se è un tuo dispositivo o una tua prova, non serve fare nulla.',
                 'Se non lo riconosci, bloccalo con il comando qui sotto.',
                 'Chiudi i servizi che non usi: per ogni porta aperta chiediti se serve.',
                 'Sul router, non inoltrare da Internet porte come 22, 139, 445, 3306.'])
    if 'ssh' in k:
        return ('Tentativi di accesso SSH (forza bruta)' if 'forza' in k else 'Accesso SSH fallito',
                'Qualcuno prova nomi e password per entrare da remoto.' if 'forza' in k else
                'Un accesso con nome o password sbagliati. Uno solo può essere un errore di digitazione.',
                ['Controlla se qualcuno è riuscito a entrare: last -a | head',
                 'Usa le chiavi SSH e poi disattiva la password (PasswordAuthentication no).',
                 'Cambia la password se è corta o usata anche altrove: passwd',
                 'Banna l’indirizzo su SSH: sudo fail2ban-client set sshd banip {ip}'])
    if 'fail2ban' in k:
        return ('Indirizzo già bloccato da fail2ban','fail2ban ha visto troppi tentativi falliti e lo ha bannato.',
                ['La difesa ha già funzionato.','Stato dei ban: sudo fail2ban-client status sshd',
                 'Se è un tuo dispositivo: sudo fail2ban-client set sshd unbanip {ip}'])
    web={'sql':('SQL injection','Richieste costruite per leggere o alterare il database.',
                ['Aggiorna il sito e i suoi moduli.','Usa solo query con parametri.']),
         'file segreti':('Ricerca di file segreti','Cercano .env, .git, configurazioni o chiavi lasciate sul sito.',
                ['Controlla che quei file non siano raggiungibili dal web.','Se uno rispondeva, cambia password e chiavi.']),
         'sistema':('Lettura di file di sistema','Provano a uscire dalla cartella del sito per leggere file del server.',
                ['Aggiorna il server web: '+UPGRADE,'Controlla gli script che aprono file in base a parametri.']),
         'comando':('Tentativo di eseguire comandi','Cercano una falla nota per far eseguire comandi al server.',
                ['Aggiorna subito il sistema e le applicazioni web.','Controlla processi e file recenti in /var/www e /tmp.'])}
    for key,(name,what,fixes) in web.items():
        if key in k:return name,what,fixes+['Guarda le richieste: grep {ip} '+WEBLOG,'Blocca l’indirizzo con il comando qui sotto.']
    if 'web' in k:
        return ('Scanner di siti web','Un programma automatico cerca pagine e falle note sul server web.',
                ['Guarda le richieste: grep {ip} '+WEBLOG,'Aggiorna Apache e le applicazioni web.',
                 'Blocca l’indirizzo con il comando qui sotto.'])
    return (kind,'Il sistema di difesa ha riconosciuto una firma di attacco nota.',
            ['Blocca l’indirizzo con il comando qui sotto.','Aggiorna il sistema: '+UPGRADE,
             'Controlla il servizio preso di mira.'])

def output(*cmd):
    try:return subprocess.run(cmd,capture_output=True,text=True,timeout=2).stdout
    except Exception:return ''

def about(ip):
    private=ipaddress.ip_address(ip).is_private
    rows=[('Provenienza','Rete di casa (dispositivo locale)' if private else 'Internet')]
    name=output('getent','hosts',ip).split()
    if len(name)>1 and name[1]!=ip:rows.append(('Nome',name[1]))
    mac=re.search(r'lladdr (\S+)',output('ip','neigh','show',ip))
    if mac:rows.append(('Scheda di rete (MAC)',mac[1]))
    connected=f'{ip}:' in output('ss','-Htn','state','established','( sport = :22 )')
    if connected:rows.append(('Attenzione','in questo momento è collegato a questo server via SSH'))
    return rows,private,connected

def exposed():
    ports=set()
    for line in output('ss','-Hltn').splitlines():
        local=line.split()[3]
        host,port=local.rsplit(':',1)
        if not host.startswith(('127.','[::1]')):ports.add(int(port))
    return ', '.join(map(str,sorted(ports))) or 'nessuna'

def block_command(ip):
    return ("sudo nft add table inet orion_blocco && "
            "sudo nft 'add chain inet orion_blocco input { type filter hook input priority -10; }' && "
            f"sudo nft add rule inet orion_blocco input {'ip6' if ':' in ip else 'ip'} saddr {ip} drop")

opened={}

def open_window(ip,state,clear=None):
    ipaddress.ip_address(ip)                       # solo indirizzi veri finiscono nei comandi
    if ip in opened:opened[ip].destroy()
    events=[e for e in state['events'] if e[3]==ip]
    if not events:return
    worst=max(events,key=lambda e:(e[4],e[1]))
    name,what,fixes=advice(worst[2])
    level,tone=SEVERITY[worst[4]]
    rows,private,connected=about(ip)
    win=Gtk.Window(title=f'NetSkyRadar · {ip}')
    opened[ip]=win
    win.connect('destroy',lambda *_:opened.pop(ip,None))
    win.set_default_size(660,760)
    win.set_position(Gtk.WindowPosition.CENTER)
    css=Gtk.CssProvider()
    css.load_from_data(b"""
    #radar {background:#081420;color:#e8f6ff;}
    #radar label {color:#e8f6ff;}
    #radar button {background:#11283a;color:#d4efff;border:1px solid #39617a;border-radius:7px;padding:8px 14px;}
    """)
    win.set_name('radar')
    Gtk.StyleContext.add_provider_for_screen(win.get_screen(),css,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    scroll=Gtk.ScrolledWindow();win.add(scroll)
    box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8,margin=22);scroll.add(box)
    def say(markup,selectable=False):
        label=Gtk.Label(xalign=0)
        label.set_markup(markup)
        label.set_line_wrap(True)
        label.set_max_width_chars(68)
        label.set_selectable(selectable)
        box.pack_start(label,False,False,0)
    esc=GLib.markup_escape_text
    say(f'<span size="xx-large" weight="bold">{esc(ip)}</span>')
    say(f'<span size="large" weight="bold" foreground="{tone}">{esc(name)}  ·  gravità {level}</span>')
    say(esc(what))
    say('<span weight="bold" foreground="#76edff">DETTAGLI</span>')
    for key,value in rows:say(f'{esc(key)}: <b>{esc(value)}</b>',True)
    for first,last,kind,_,lv,count in events[:6]:
        stamp=lambda t:time.strftime('%d/%m %H:%M',time.localtime(t))
        say(f'• {esc(kind)} — dalle {stamp(first)} alle {stamp(last)}'+(f', {count} volte' if count>1 else ''))
    say(f'Porte di questo server raggiungibili dalla rete: <b>{esc(exposed())}</b>')
    say('<span weight="bold" foreground="#7affd1">COSA FARE</span>')
    for i,fix in enumerate(fixes,1):say(f'{i}. {esc(fix.format(ip=ip))}',True)
    spoof='spoofing' in worst[2].lower()                  # bloccare il router taglierebbe la rete
    if not spoof:say('<span weight="bold" foreground="#ffbe5a">BLOCCO DELL’INDIRIZZO</span>')
    if private and not spoof:
        say('È un dispositivo della tua rete: prima di bloccarlo controlla quale sia. '
            'Se è il PC da cui lavori, perderesti l’accesso al server.')
    command=block_command(ip)
    if not spoof:
        say(f'<tt>{esc(command)}</tt>',True)
        say('<small>Per togliere tutti i blocchi: sudo nft delete table inet orion_blocco. Il blocco sparisce anche al riavvio.</small>',True)
    buttons=Gtk.Box(spacing=10);box.pack_start(buttons,False,False,6)
    copy=Gtk.Button(label='Copia il comando di blocco')
    def clip(button):
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(command,-1)
        button.set_label('Copiato: incollalo in un terminale')
    copy.connect('clicked',clip)
    copy.set_no_show_all(spoof)
    if clear:
        forget=Gtk.Button(label='Togli dal radar')
        def remove(*_):
            clear(ip)
            win.destroy()
        forget.connect('clicked',remove)
        buttons.pack_start(forget,False,False,0)
    close=Gtk.Button(label='Chiudi')
    close.connect('clicked',lambda *_:win.destroy())
    buttons.pack_start(copy,False,False,0);buttons.pack_end(close,False,False,0)
    win.show_all()
    win.present()
    def top():                                     # si apre dall'inizio, senza testo selezionato
        win.set_focus(None)
        for child in box.get_children():
            if isinstance(child,Gtk.Label) and child.get_selectable():child.select_region(0,0)
        scroll.get_vadjustment().set_value(0)
        return False
    GLib.timeout_add(150,top)
