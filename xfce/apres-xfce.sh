#!/system/bin/sh
# Root Android, lancé par start-arch.sh : relais de luminosité, puis retour à l'accueil quand on se déconnecte de XFCE (au lieu d'un écran noir).
K=/data/local/arch/home/alex/projets/kde-wayland; sh $K/lumiere.sh marche
F=/data/local/tmp/apres-xfce.$$; mkfifo $F; exec 3<>$F; rm -f $F; V=; i=0
while [ -z "$V" ] && [ $i -lt 60 ]; do V=$(pgrep -f '^dbus-run-session xfce4-session' | head -1); [ -n "$V" ] || read -t 0.5 x <&3; i=$((i+1)); done; sh /data/local/arch/home/alex/projets/widget-arch/etat-widget.sh fini; [ -n "$V" ] || exit 1
while [ -d /proc/$V ]; do read -t 2 x <&3; done
pgrep -f 'kde-wayland/kde.sh' > /dev/null && exit 0 # on passe à KDE
sh $K/lumiere.sh arret; sh /data/local/arch/home/alex/projets/widget-arch/etat-widget.sh; dumpsys activity activities | grep topResumed | grep -q com.termux.x11 && am start -a android.intent.action.MAIN -c android.intent.category.HOME > /dev/null 2>&1
