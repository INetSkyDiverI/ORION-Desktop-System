# NetSkyDiver · ORION Desktop System

HUD locale per **XFCE con X11, compositing e xfdesktop**, per Debian 12, Arch Linux e Slackware 15. GTK 3, Cairo, Python 3 e psutil. Include 14 sfondi panoramici, Calendario Terrestre, telemetria, logo NetSkyDiver, scheda astronomica sincronizzata, riquadri in vetro smerigliato e **NetSkyRadar**, il radar che avvisa di scansioni e attacchi. Nessun servizio cloud necessario.

## Installazione completa: HUD, sfondi, tema e icone (1.0.3)

Dopo ogni riavvio del computer la rotazione riparte dal Sole e prosegue nell'ordine del Sistema Solare, poi le galassie.

Serve XFCE su X11 (4.16 o successivo). Su Debian 12, Arch Linux o Slackware 15, come utente normale dentro la sessione grafica:

```sh
git clone https://github.com/INetSkyDiverI/ORION-Desktop-System.git
cd ORION-Desktop-System
sudo sh scripts/dipendenze.sh
bash scripts/installa-tutto.sh
```

Per togliere tutto e tornare al tema, alle icone e allo sfondo di prima:

```sh
bash scripts/rimuovi-tutto.sh
```

![Tema ORION: icone, menu e dock](docs/screenshots/tema.jpg)

Cosa installa:

- **HUD ORION** con avvio all'accesso.
- **14 sfondi** che cambiano ogni 5 minuti, composti sulla misura di ogni schermo.
- **Icone 3D** nella cornice dei riquadri (`--senza-cornice` per averle libere).
- **Menu e barre** in vetro, con angoli tagliati e linee bianche in alto a sinistra e in basso a destra; teschio 3D sul pulsante del menu.

Solo il tema, senza HUD: `python3 scripts/tema.py installa` e `python3 scripts/tema.py rimuovi`.

Il tema aggiunge un blocco in fondo a `~/.config/gtk-3.0/gtk.css` e lo toglie alla rimozione; il resto del file non viene modificato. Le linee del dock sono calcolate sul pannello trovato al momento dell'installazione: se cambi gli elementi del dock, ripeti `tema.py installa`.

Provato in contenitori con un desktop XFCE su schermo virtuale (Debian 12, Arch Linux, Slackware 15.0) a 1366×768, 1920×1080, 3840×2160 e 1080×1920: installazione e rimozione riuscite. Non ancora provato su un desktop Arch o Slackware reale, né con fattori di scala HiDPI.

## Icone del desktop (0.9.0)

Icone 3D in `assets/icons/desktop/`: cartelle a colori con lo stemma in rilievo, Cestino di metallo, Home, disco rigido, tachimetro, scudo radar, mappamondo, controller e altre. Sono oggetti renderizzati in Blender, senza cornice.

![Icone del desktop](docs/screenshots/icone.jpg)

Per rigenerarle servono Blender 5 e Pillow:

```sh
blender -b --factory-startup -P scripts/icone-3d.py -- /tmp/icone-render
python3 scripts/icone-3d-foglio.py /tmp/icone-render assets/icons/desktop docs/screenshots/icone.jpg
```

- **Programmi:** nel file `.desktop` scrivi il percorso del PNG in `Icon=`.
- **Cartelle sul desktop XFCE:** xfdesktop 4.18 ignora l'icona impostata da Thunar. Copia il PNG nella cartella come `folder.jpg` e attiva le anteprime del desktop (`/desktop-icons/show-thumbnails` in `xfce4-desktop`).
- **Cestino, Home, File system:** servono in un tema di icone con i nomi `user-trash`, `user-home`, `drive-harddisk`.

## Dal Sole a Nettuno

Schermate con dati dimostrativi, nell'ordine in cui ruotano gli sfondi.

| | | |
|:-:|:-:|:-:|
| [![Sole con HUD](docs/screenshots/pianeti/01_sole.jpg)](docs/screenshots/pianeti/01_sole.jpg)<br>Sole | [![Mercurio con HUD](docs/screenshots/pianeti/02_mercurio.jpg)](docs/screenshots/pianeti/02_mercurio.jpg)<br>Mercurio | [![Venere con HUD](docs/screenshots/pianeti/03_venere.jpg)](docs/screenshots/pianeti/03_venere.jpg)<br>Venere |
| [![Terra con HUD](docs/screenshots/pianeti/04_terra.jpg)](docs/screenshots/pianeti/04_terra.jpg)<br>Terra | [![Marte con HUD](docs/screenshots/pianeti/05_marte.jpg)](docs/screenshots/pianeti/05_marte.jpg)<br>Marte | [![Giove con HUD](docs/screenshots/pianeti/06_giove.jpg)](docs/screenshots/pianeti/06_giove.jpg)<br>Giove |
| [![Saturno con HUD](docs/screenshots/pianeti/07_saturno.jpg)](docs/screenshots/pianeti/07_saturno.jpg)<br>Saturno | [![Urano con HUD](docs/screenshots/pianeti/08_urano.jpg)](docs/screenshots/pianeti/08_urano.jpg)<br>Urano | [![Nettuno con HUD](docs/screenshots/pianeti/09_nettuno.jpg)](docs/screenshots/pianeti/09_nettuno.jpg)<br>Nettuno |

## Schermate

[![ORION su desktop panoramico con la Galassia del Triangolo M33](docs/screenshots/panoramico.jpg)](docs/screenshots/panoramico.jpg)

**Panoramico · 3840 × 1080** — I pannelli laterali lasciano libera la galassia. La scheda astronomica collega la telemetria al Calendario Terrestre.

| Monitor singolo · 1920 × 1080 | Monitor verticale · 1080 × 1920 |
|:---:|:---:|
| [![Saturno con HUD su un monitor Full HD](docs/screenshots/singolo.jpg)](docs/screenshots/singolo.jpg) | [<img src="docs/screenshots/verticale.jpg" alt="La Terra con i pannelli disposti in verticale" width="180">](docs/screenshots/verticale.jpg) |

Apri le immagini per vederle alla risoluzione originale. Le schermate provengono dalla modalità di anteprima di ORION in sessioni X11 virtuali. Nome del computer e interfaccia di rete sono anonimizzati; gli eventi del radar sono dimostrativi, con indirizzi riservati alla documentazione.

## Orologio orbitale (0.6.0)

Il riquadro dell'ora ha un globo terrestre olografico che gira, un satellite con la scia che segna i secondi, le ore in cifre luminose e una cometa che mostra quanta parte della giornata è passata. L'animazione ridisegna solo il quadrante, 10 volte al secondo.

## Prestazioni (0.6.1)

Fondi dei riquadri, faccia dell'orologio e fotogrammi del globo sono preparati una volta e conservati nel server grafico; lo sfondo sfocato è tenuto a un quarto di risoluzione e la memoria liberata torna al sistema. Misurato su un desktop a due monitor Full HD con un processore a 6 core: processore dell'HUD da circa 8% a 3% di un core, carico di Xorg dimezzato, memoria residente da 190 a 105 MB. CPU, core, RAM, disco e rete si aggiornano ogni 2 secondi.

## Componenti 3D, Terra e notizie (0.7.0)

- **Ora locale:** la Terra che gira, con continenti dalle immagini NASA *Blue Marble* (pubblico dominio), nuvole e atmosfera.
- **CPU, RAM e disco:** processore, banco di memoria con luci RGB e hard disk aperto, modellati in 3D. L'animazione accelera sotto carico; su un Phenom II compare il chip AM3 vero.
- **Rete:** l'HUD riconosce il collegamento. Con il cavo mostra una porta Ethernet (con la velocità del collegamento), con il Wi-Fi un adattatore a due antenne che emette onde radio (con la qualità del segnale). LED, impulsi e onde accelerano con il traffico.
- **Stato del sistema:** due strumenti da cruscotto in 3D con la temperatura di CPU e GPU: ghiera cromata, scala da 20° a 100° verde, ambra e rossa, lancetta e valore in cifre.
- **Meteo:** nel riquadro Desktop System, con una finestra sul cielo animata: sole, luna con le stelle, nuvole che scorrono, pioggia, fulmini, neve e nebbia, di giorno e di notte (i cieli sono generati da `scripts/cieli.py`). I dati sono di [Open-Meteo](https://open-meteo.com/) (CC BY 4.0, uso non commerciale), riletti ogni 15 minuti; vengono inviate solo le coordinate della località. La località predefinita è Roma: per cambiarla creare `~/.config/orion-meteo.json`, per esempio `{"nome":"Milano","lat":45.46,"lon":9.19}`.
- **Notizie:** tra il riquadro della rete e il calendario, due titoli dell'ANSA, due di cronaca di Latina ([Latina Corriere](https://www.latinacorriere.it/)) e due su attacchi informatici (Cybersecurity360, securityinfo.it e gli avvisi dell'ACN/CSIRT Italia). Feed RSS pubblici, per uso personale, riletti ogni 10 minuti; un clic apre l'articolo nel browser. Con il meteo, sono gli unici collegamenti a Internet fatti dall'HUD.

I fotogrammi sono resi in anticipo con Blender (`scripts/modelli.py`): animarli costa solo una copia. I nomi dei prodotti appartengono ai rispettivi proprietari.

**Leggerezza (0.7.7):** le animazioni ridisegnano solo la loro piccola zona, si fermano sotto le finestre ingrandite o a schermo intero, e in memoria resta solo l'animazione del tempo in corso. Dalla 0.7.9 la posizione delle finestre viene ricordata invece di essere richiesta al server grafico a ogni fotogramma, e i cieli calmi si aggiornano la metà delle volte.

## Marchio, core e notizie (0.8.0)

- **Marchio:** NetSkyDiver olografico, con una linea di scansione che attraversa le lettere e un satellite con la scia che orbita attorno al nome, passando davanti e dietro.
- **Core logici:** un indicatore a LED a 20 segmenti per ogni core, verde, giallo o rosso secondo il carico.
- **Processore Phenom II:** il chip dondola mostrando sempre il coperchio, senza girare su se stesso né capovolgersi.
- **Notizie:** ora di pubblicazione in targhette colorate, legenda Italia/Latina/Hacker, cronaca di Latina e titolo in evidenza più leggibile.

- **Pianeti:** nella scheda astronomica Sole e pianeti ruotano in 3D con l'inclinazione vera dell'asse (Venere al contrario, Urano coricato). I periodi sono compressi per rendere visibile il movimento, mantenendo l'ordine: Giove il più veloce, Venere il più lento. Le galassie restano ferme. Mappe di [Solar System Scope](https://www.solarsystemscope.com/textures/) (CC BY 4.0), resi con `scripts/pianeti.py`.

- **Porte USB:** a sinistra della memoria, le prese del computer con quelle libere e occupate; con la versione (3.0 o 2.0) di ciascuna; a prese vuote una penna 3D mostra l'inserimento, inserendo una penna o un disco compare il suo modello con lo spazio libero. Il computer non sa quali porte del chip hanno una presa vera: si parte dalle USB 3.0 e da quelle occupate, e le altre si imparano la prima volta che ci si inserisce qualcosa (`~/.config/orion-usb.json`).

**Leggerezza (0.8.0):** le parti ferme della scheda astronomica, del marchio e delle porte USB sono conservate in memoria; il pianeta si ridisegna solo quando cambia fotogramma.

## NetSkyRadar

Sta in basso, tra la scheda astronomica e il calendario; su un monitor singolo sotto il riquadro di rete. Se non c'è spazio non compare. È verde (protetto), giallo (scansione) o rosso (attacco) e annuncia a voce la scansione, l'attacco e il ritorno al verde.

- **Clic su un indirizzo:** tipo di attacco, gravità, dettagli, soluzioni e il comando per bloccarlo. Il radar non blocca nulla da solo.
- **PULISCI** (con conferma) svuota l'elenco; i registri del sistema restano.
- **Altoparlante:** accende e spegne le voci.
- **PAUSA / AVVIA:** ferma e riprende il monitoraggio. Ciò che accade durante la pausa viene ignorato. Il sensore, se installato, resta attivo come servizio di sistema.

### Scansioni riconosciute

| Scansione | Equivalente nmap | Soglia o fonte | Allarme |
|---|---|---|---|
| TCP SYN e TCP connect | `-sS`, `-sT` | 12 porte in un minuto | giallo |
| FIN | `-sF` | 12 porte in un minuto | giallo |
| NULL | `-sN` | 12 porte in un minuto | giallo |
| Xmas | `-sX` | 12 porte in un minuto | giallo |
| UDP | `-sU` | 12 porte in un minuto | giallo |
| Porte bloccate dal firewall | | 12 porte in un minuto nel registro del kernel | giallo |
| Script Nmap sui siti web | `--script` | registri web | giallo |
| Scanner web: sqlmap, nikto, masscan, zgrab, gobuster, dirbuster, wpscan, nuclei | | registri web | giallo |
| Ricerca di cartelle nascoste | | 30 pagine inesistenti in un minuto | giallo |
| Ricerca di phpMyAdmin e pannelli di amministrazione | | registri web | giallo |
| Ricerca di file segreti (`.env`, `.git`, `wp-config`, `id_rsa`) | | registri web | giallo |

### Scansione o attacco?

Dalla 0.5.1 ciò che nmap provoca resta una **scansione** (giallo): le connessioni ripetute di `-sV`, `-sC` e `-A`, le richieste e gli errori 404 dei suoi script web, le firme di scansione e le «communication attempt» di `psad`. Password sbagliate, SQL injection, XSS e le altre richieste di attacco restano **attacchi** (rosso), anche dallo stesso indirizzo che sta scansionando.

### Attacchi riconosciuti

| Attacco | Soglia o fonte | Allarme |
|---|---|---|
| SYN flood (DoS) | 200 richieste in 10 secondi (sensore) | rosso |
| Ping flood | 100 ping in 10 secondi (sensore) | rosso |
| Forza bruta sui servizi: FTP, SSH, Telnet, SMTP, Samba, MySQL, PostgreSQL, RDP, VNC, porta 8443 | 60 connessioni in un minuto, 200 se lo stesso indirizzo sta scansionando (sensore) | rosso |
| Forza bruta SSH | 5 password sbagliate in 10 minuti | rosso |
| Intrusione SSH dopo molti errori | registri SSH | rosso |
| Accesso SSH riuscito da Internet | registri SSH | giallo |
| Singolo accesso SSH fallito | registri SSH | solo elenco |
| Forza bruta sulla posta | 5 autenticazioni fallite in 10 minuti | rosso |
| Forza bruta su pagine di login web | 10 invii in 5 minuti | rosso |
| Indirizzo bannato da fail2ban | registro di fail2ban | rosso |
| Firme di attacco note | psad | rosso |
| SQL injection | registri web | rosso |
| Cross-site scripting (XSS) | registri web | rosso |
| Web shell (c99, r57, vendor/phpunit) | registri web | rosso |
| Lettura di file di sistema (path traversal) | registri web | rosso |
| Esecuzione di comandi remoti (Log4Shell e simili) | registri web | rosso |
| SSRF verso le credenziali cloud | registri web | rosso |
| Botnet contro router e IoT (Mozi, GPON, boaform) | registri web | giallo |
| Uso del server come proxy | registri web | giallo |
| ARP spoofing (qualcuno si finge il router) | il router cambia scheda di rete | rosso |

**Verificati dal vivo:** scansione TCP nmap, forza bruta su Samba e XSS. Gli altri sono provati con pacchetti e registri simulati, salvo UDP, FIN, NULL e le firme psad, non provati. I rilevamenti dai registri dipendono dai programmi installati e dai permessi di lettura.

**Limiti:** non sostituisce un firewall o un IDS. Il sensore legge solo IPv4. Scansioni molto lente possono sfuggire e un programma che apre moltissime connessioni può sembrare un attacco. I registri non leggibili dall'utente vengono indicati nel radar come «PARZIALE».

Le voci sono state generate con [Kokoro](https://github.com/hexgrad/kokoro) (Apache 2.0).

## Installazione per utente

Serve XFCE su X11. Dopo aver clonato il repository:

    sudo sh scripts/dipendenze.sh

Lo script riconosce la distribuzione.

| Distribuzione | Stato |
|---|---|
| Debian 12 | in uso su un computer reale |
| Arch Linux | prove, anteprima e sensore verificati in un contenitore, non su un desktop reale |
| Slackware 15.0 | provato in un contenitore: dipendenze, prove automatiche, anteprima e sensore; non ancora su un desktop vero |

Clonare in una cartella scrivibile, conservando il percorso durante l'uso.

    git clone https://github.com/INetSkyDiverI/ORION-Desktop-System.git
    cd ORION-Desktop-System
    bash scripts/install.sh

### Sensore del radar (facoltativo, serve root)

Senza sensore il radar legge solo i registri e non vede le scansioni di porte.

    sudo sh scripts/radar-sensore.sh
    sudo sh scripts/radar-sensore.sh rimuovi

Il sensore legge le intestazioni dei pacchetti in arrivo, non salva il traffico e non blocca nulla. Con systemd gira con un utente temporaneo e il solo permesso di leggere i pacchetti; su Slackware è avviato da rc.local come root. Per i registri del journal l'utente deve appartenere al gruppo systemd-journal o adm. Su Slackware deve poter leggere /var/log/messages.

Aprire **NetSkyDiver ORION** sulla Scrivania. L'installazione non attiva la rotazione né l'avvio automatico. Il primo avvio salva le impostazioni dello sfondo XFCE della scrivania 0. Se XFCE non ha ancora creato la chiave last-image assegnare prima uno sfondo con le impostazioni della Scrivania. Se serve, abilitare l'esecuzione del collegamento in Thunar.

- **Attiva ORION** mostra i pannelli e attiva la rotazione ogni 300 secondi per impostazione iniziale.
- **Disattiva HUD** nasconde i pannelli e mantiene lo sfondo ORION e il calendario.
- **Ripristina tema precedente** arresta ORION e ripristina lo sfondo, lo stile e la rotazione XFCE registrati su questo computer. Sospende l'avvio automatico di ORION fino alla riattivazione. Il tema e le icone si tolgono a parte con `python3 scripts/tema.py rimuovi`.
- **Control Center** gestisce HUD, anteprime, rotazione, visibilità del calendario, luminosità, scala, posizione e avvio all'accesso.

## Monitor

La geometria GDK viene riletta ogni secondo. Due monitor affiancati con almeno il 72% di altezza comune rispetto al più alto usano una fascia condivisa. Su monitor verticali affiancati a orizzontali con poco spazio comune, sovrapposti, in modalità clone o in configurazioni più complesse l'HUD usa il principale. Il calendario è un unico pannello trasparente. Il layout compatto colloca la scheda astronomica sotto l’orologio. Gli offset manuali possono causare sovrapposizioni. La larghezza riservata alle icone è proporzionale con un massimo di 355 pixel.

XRandR individua i connettori attivi. Se XFCE è già in modalità estesa su tutte le uscite, ORION compone un panorama unico. Altrimenti ciascun monitor mostra lo stesso soggetto nelle proprie proporzioni. Sui formati stretti una copia sfocata riempie i margini. Cambiando schermo il gestore ricompone lo sfondo. Il profilo richiede XFCE X11. Wayland, driver e fattori di scala misti non sono certificati. La verifica fisica è avvenuta su due monitor Full HD affiancati. Le altre geometrie sono prove software.

## Gestione

scripts/start.sh avvia il monitor, scripts/stop.sh lo ferma e ripristina lo sfondo, scripts/restart.sh lo riavvia. scripts/uninstall.sh rimuove i collegamenti creati mantenendo le copie di sicurezza. Configurazione personale in config/config.json, copie locali in backups, immagini generate in assets/graphics. Gli originali in assets/wallpapers restano invariati. Avviare il programma come utente della sessione grafica.

CPU, RAM, spazio su /, temperature e traffico di rete sono campionati ogni secondo. Le soglie warning e critical in config/config.json corrispondono a CPU %, RAM %, disco %, temperatura CPU °C. Il sensore GPU richiede nvidia-smi. N/D indica lettura assente. I dati astronomici derivano dagli elementi orbitali JPL per il giorno UTC e dalle stime del catalogo Messier NASA/Hubble. Il calendario usa il modulo locale calendar/aggiorna.py del progetto sfondi di NetSkyDiver.

## Test

    bash tests/session.sh
    /usr/bin/python3 tests/telemetry.py
    /usr/bin/python3 tests/radar.py
    /usr/bin/python3 tests/radar_sensor.py
    xvfb-run -a -s '-screen 0 1920x1080x24' /usr/bin/python3 src/main.py --preview

L'anteprima produce Anteprima.png con dati del computer locale. Xvfb richiede i pacchetti xvfb e xauth. Verificare le licenze delle risorse prima di una redistribuzione pubblica.

## Licenza

Il codice è distribuito con licenza [MIT](LICENSE). Le risorse di terzi restano soggette alle loro licenze: mappe dei pianeti di Solar System Scope (CC BY 4.0), dati meteo di Open-Meteo (CC BY 4.0), immagini NASA e catalogo astronomico secondo le rispettive condizioni.
