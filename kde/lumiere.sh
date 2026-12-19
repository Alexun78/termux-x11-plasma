#!/system/bin/sh
# Luminosité, côté Android (root) : applique ce que demande la réglette de KDE, et répond quand KDE veut connaître celle d'Android.
#   lumiere.sh marche | arret        (« w fichier » : appel d'inotifyd)      Côté KDE : garde-lumiere.
D=/data/local/arch/opt/kde-essai/opt/lumiere; M="$(readlink -f "$0")"; lit(){ v=$(cmd display get-brightness --unit percentage 2>/dev/null); v=$(echo "$v" | awk '{printf "%d", $1 + 0.5}'); case "$v" in ''|*[!0-9]*) v=;; esac; }
case "$1" in
w) case "$2" in
   */demande) lit; [ -n "$v" ] && echo $v > $D/android;;
   */voulu) v=$(cat $D/voulu); case "$v" in ''|*[!0-9]*) exit 0;; esac; [ "$v" -ge 1 ] && [ "$v" -le 100 ] && [ "$v" != "$(cat $D/android)" ] && cmd display set-brightness $v --unit percentage > /dev/null 2>&1 && echo $v > $D/android;; esac; exit 0;;
arret) for p in $(pgrep -f "^inotifyd $M"); do kill $p; done; exit 0;;
marche) sh "$M" arret; rm -rf $D; mkdir -p $D; lit; echo ${v:-100} > $D/android; echo ${v:-100} > $D/voulu; echo 0 > $D/demande; chown -R 1001:1001 $D; chmod 755 $D; chmod 644 $D/*
   setsid inotifyd "$M" $D/voulu:w $D/demande:w > /dev/null 2>&1 < /dev/null & exit 0;;
esac
