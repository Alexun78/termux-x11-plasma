#!/system/bin/sh
# Brightness, Android side (root): applies what Plasma's slider asks for, and answers when Plasma wants to know Android's value.
#   android-brightness.sh start | stop        ("w file": called by inotifyd)      Plasma side: brightness-bridge.
D=/data/local/arch/opt/plasma/opt/brightness; M="$(readlink -f "$0")"; get(){ v=$(cmd display get-brightness --unit percentage 2>/dev/null); v=$(echo "$v" | awk '{printf "%d", $1 + 0.5}'); case "$v" in ''|*[!0-9]*) v=;; esac; }
case "$1" in
w) case "$2" in
   */ask) get; [ -n "$v" ] && echo $v > $D/android;;
   */wanted) v=$(cat $D/wanted); case "$v" in ''|*[!0-9]*) exit 0;; esac; [ "$v" -ge 1 ] && [ "$v" -le 100 ] && [ "$v" != "$(cat $D/android)" ] && cmd display set-brightness $v --unit percentage > /dev/null 2>&1 && echo $v > $D/android;; esac; exit 0;;
stop) for p in $(pgrep -f "^inotifyd $M"); do kill $p; done; exit 0;;
start) sh "$M" stop; rm -rf $D; mkdir -p $D; get; echo ${v:-100} > $D/android; echo ${v:-100} > $D/wanted; echo 0 > $D/ask; chown -R 1001:1001 $D; chmod 755 $D; chmod 644 $D/*
   setsid inotifyd "$M" $D/wanted:w $D/ask:w > /dev/null 2>&1 < /dev/null & exit 0;;
esac
