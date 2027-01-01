#!/bin/sh
# Installa le dipendenze di sistema di ORION su Debian 12, Arch Linux o Slackware 15. Va eseguito come root.
set -e
[ "$(id -u)" = 0 ] || { echo "Eseguire con: sudo sh scripts/dipendenze.sh"; exit 1; }
. /etc/os-release
case "$ID ${ID_LIKE:-}" in
*debian*)
    apt-get update
    apt-get install -y python3 python3-gi python3-gi-cairo python3-cairo python3-pil python3-psutil gir1.2-gtk-3.0 gir1.2-pango-1.0 \
        xfconf xfdesktop4 libglib2.0-bin gtk-update-icon-cache x11-xserver-utils x11-utils xdg-user-dirs fonts-noto-core fonts-jetbrains-mono fonts-dejavu-core iproute2 ;;
*arch*)
    pacman -Syu --needed --noconfirm python python-gobject python-cairo python-pillow python-psutil gtk3 pango \
        xfconf xfdesktop xorg-xrandr xorg-xprop xdg-user-dirs noto-fonts ttf-jetbrains-mono ttf-dejavu iproute2 ;;
*slackware*)
    # Slackware 15.0 completa ha già GTK 3, XFCE, PyGObject, pycairo, Pillow e i font; manca di solito psutil
    missing=""
    for module in gi cairo PIL psutil; do
        python3 -c "import $module" 2>/dev/null || missing="$missing $module"
    done
    case "$missing" in
    *psutil*) python3 -m pip install psutil ;;
    esac
    for module in gi cairo PIL psutil; do
        python3 -c "import $module" || { echo "Manca il modulo Python $module: installarlo con slackpkg o SlackBuilds"; exit 1; }
    done ;;
*) echo "Distribuzione non riconosciuta: $ID"; exit 1 ;;
esac
echo "Dipendenze pronte."
