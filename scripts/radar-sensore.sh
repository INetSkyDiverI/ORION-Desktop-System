#!/bin/sh
# Installa (o rimuove con "rimuovi") il sensore di rete di NetSkyRadar. Va eseguito come root.
set -e
[ "$(id -u)" = 0 ] || { echo "Eseguire con: sudo sh scripts/radar-sensore.sh"; exit 1; }
here=$(cd "$(dirname "$0")/.." && pwd)
dir=/usr/local/lib/orion-radar
sensor=$dir/orion-radar-sensor.py
rc=/etc/rc.d/rc.orion-radar
if [ -d /run/systemd/system ]; then
    unit=/etc/systemd/system/orion-radar.service
    if [ "$1" = rimuovi ]; then
        systemctl disable --now orion-radar; rm -f "$unit" "$sensor"; systemctl daemon-reload; exit 0
    fi
    install -d -m 755 $dir
    install -m 755 "$here/src/radar_sensor.py" $sensor
    cat > $unit <<UNIT
[Unit]
Description=Sensore scansioni per il radar ORION
After=network-online.target

[Service]
ExecStart=/usr/bin/python3 -I $sensor
SyslogIdentifier=orion-radar
DynamicUser=yes
AmbientCapabilities=CAP_NET_RAW
CapabilityBoundingSet=CAP_NET_RAW
RestrictAddressFamilies=AF_PACKET AF_UNIX AF_INET AF_NETLINK
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
    systemctl daemon-reload
    systemctl enable orion-radar
    systemctl restart orion-radar
else
    # Slackware: script rc.d, avviato da rc.local. Il sensore gira come root.
    if [ "$1" = rimuovi ]; then
        [ -x $rc ] && $rc stop; rm -f $rc "$sensor"
        sed -i '/rc.orion-radar/d' /etc/rc.d/rc.local; exit 0
    fi
    install -d -m 755 $dir
    install -m 755 "$here/src/radar_sensor.py" $sensor
    cat > $rc <<'RC'
#!/bin/sh
pid=/var/run/orion-radar.pid
stop() { [ -f $pid ] && grep -aq orion-radar-sensor /proc/$(cat $pid)/cmdline 2>/dev/null && kill $(cat $pid); rm -f $pid; }
start() {
    stop
    nohup /usr/bin/python3 -I /usr/local/lib/orion-radar/orion-radar-sensor.py --log /var/log/orion-radar.log >/dev/null 2>&1 &
    echo $! > $pid
}
case "$1" in stop) stop ;; *) start ;; esac
RC
    chmod 755 $rc
    grep -q rc.orion-radar /etc/rc.d/rc.local 2>/dev/null || echo "[ -x $rc ] && $rc start" >> /etc/rc.d/rc.local
    $rc start
fi
echo "Sensore NetSkyRadar attivo."
