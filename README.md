# NetSkyDiver · ORION Desktop System

HUD locale per **XFCE con X11, compositing e xfdesktop**, sviluppato su Debian 12. GTK 3, Cairo, Python 3 e psutil. Include 14 sfondi panoramici, Calendario Terrestre, telemetria, logo NetSkyDiver e scheda astronomica sincronizzata. Nessun servizio cloud necessario.

## Schermate

[![ORION su desktop panoramico con la Galassia del Triangolo M33](docs/screenshots/panoramico.jpg)](docs/screenshots/panoramico.jpg)

**Panoramico · 3840 × 1080** — I pannelli laterali lasciano libera la galassia. La scheda astronomica collega la telemetria al Calendario Terrestre.

| Monitor singolo · 1920 × 1080 | Monitor verticale · 1080 × 1920 |
|:---:|:---:|
| [![Saturno con HUD su un monitor Full HD](docs/screenshots/singolo.jpg)](docs/screenshots/singolo.jpg) | [<img src="docs/screenshots/verticale.jpg" alt="La Terra con i pannelli disposti in verticale" width="180">](docs/screenshots/verticale.jpg) |

Apri le immagini per vederle alla risoluzione originale. Le schermate provengono dalla modalità di anteprima di ORION in sessioni X11 virtuali. Nome del computer e interfaccia di rete sono anonimizzati.

## Installazione per utente

Su Debian 12 installare le dipendenze di sistema con APT.

    sudo apt install python3-gi python3-gi-cairo python3-cairo python3-pil python3-psutil gir1.2-gtk-3.0 gir1.2-pango-1.0 xfconf xfdesktop4 x11-xserver-utils xdg-user-dirs fonts-noto-core fonts-jetbrains-mono

Clonare in una cartella scrivibile, conservando il percorso durante l'uso.

    git clone https://github.com/INetSkyDiverI/ORION-Desktop-System.git
    cd ORION-Desktop-System
    bash scripts/install.sh

Aprire **NetSkyDiver ORION** sulla Scrivania. L'installazione non attiva la rotazione né l'avvio automatico. Il primo avvio salva le impostazioni dello sfondo XFCE della scrivania 0. Se XFCE non ha ancora creato la chiave last-image assegnare prima uno sfondo con le impostazioni della Scrivania. Se serve, abilitare l'esecuzione del collegamento in Thunar.

- **Attiva ORION** mostra i pannelli e attiva la rotazione ogni 300 secondi per impostazione iniziale.
- **Disattiva HUD** nasconde i pannelli e mantiene lo sfondo ORION e il calendario.
- **Ripristina tema precedente** arresta ORION e ripristina lo sfondo, lo stile e la rotazione XFCE registrati su questo computer. Sospende l'avvio automatico di ORION fino alla riattivazione. I temi GTK e le icone di sistema sono indipendenti.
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
    xvfb-run -a -s '-screen 0 1920x1080x24' /usr/bin/python3 src/main.py --preview

L'anteprima produce Anteprima.png con dati del computer locale. Xvfb richiede i pacchetti xvfb e xauth. Verificare le licenze delle risorse prima di una redistribuzione pubblica.
