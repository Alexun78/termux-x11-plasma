#!/system/bin/sh
# KDE Plasma (Wayland) plein écran sur Termux:X11, un écran KDE par moniteur. En root Android.
#   kde.sh marche | arret | etat | fermer-xfce   (fermer-xfce : ferme XFCE et ses applis, le serveur X reste)
Q=/data/local/arch; X=$(pgrep -f '^termux-x11 com.termux.x11' | head -1); [ -n "$X" ] || { echo "Termux:X11 ne tourne pas"; exit 1; }
# Après une déconnexion depuis KDE : tout nettoyer et rendre la main à Android, pour que « Démarrer KDE » marche toujours.
MOI="$(readlink -f "$0")"; veilleurs(){ pgrep -f "^sh $MOI veille"; }
if [ "$1" = veille ]; then
    F=/data/data/com.termux/files/usr/tmp/runtime-kde/veille; V=; for p in $(pgrep -x startplasma-way); do case "$(readlink /proc/$p/root)" in *kde-essai) V=$p;; esac; done
    [ -n "$V" ] || exit 1; rm -f $F; mkfifo $F; exec 3<>$F; K=; n=0
    la(){ l=; { read -r l < /proc/$1/stat; } 2>/dev/null; case "$l" in ''|*') Z '*) return 1;; esac; return 0; } # vivant, et pas zombie
    i=0; while [ -z "$K" ] && [ $i -lt 100 ] && la $V; do for p in $(pgrep -x ksmserver); do case "$(readlink /proc/$p/root)" in *kde-essai) K=$p;; esac; done; [ -n "$K" ] || read -t 0.2 x <&3; i=$((i+1)); done; : ${K:=$V} # le gestionnaire de session, repéré tout de suite
    while la $V; do read -t 2 x <&3 # (attend sans lancer de programme)
        la $K || { n=$((n+1)); [ $n -ge 2 ] && break; } # « Éteindre » et « Redémarrer » attendent un système qui ne répond pas
    done
    VEILLE=1 sh "$MOI" arret; dumpsys activity activities | grep topResumed | grep -q com.termux.x11 && am start -a android.intent.action.MAIN -c android.intent.category.HOME; exit 0
fi
[ "$1" = arret ] && [ -z "$VEILLE" ] && for p in $(veilleurs); do kill $p; done
# Un client reste toujours connecté : sans client, Termux:X11 se remet à zéro et oublie le LG.
if [ "$1" != etat ] && ! pgrep -f '^python3 /home/alex/projets/kde-wayland/garde-x.py' > /dev/null; then nsenter -t $X -m -- chroot $Q /usr/bin/setsid /usr/bin/env -i PATH=/usr/bin python3 /home/alex/projets/kde-wayland/garde-x.py < /dev/null > /dev/null 2>&1 & sleep 0.5; fi
if [ "$1" = fermer-xfce ]; then
    arch(){ for p in /proc/[0-9]*; do [ "$(readlink $p/root 2>/dev/null)" = /data/local/arch ] && [ "$(stat -c %u $p 2>/dev/null)" = 1001 ] && echo ${p#/proc/}; done; }
    l=$(pidof xfce4-session); [ -n "$l" ] && kill -TERM $l; i=0; while [ $i -lt 16 ] && [ -n "$(pidof xfce4-session)" ]; do sleep 0.25; i=$((i+1)); done
    l=$(arch); [ -n "$l" ] && kill -TERM $l 2>/dev/null; i=0; while [ $i -lt 16 ] && [ -n "$(arch)" ]; do sleep 0.25; i=$((i+1)); done; l=$(arch); [ -n "$l" ] && kill -KILL $l 2>/dev/null; echo "XFCE ferme"; exit 0
fi
# Termux:X11 oublie parfois de déclarer le LG : un seul écran, large comme les deux. Éteindre et rallumer le bureau étendu le répare.
ecrans(){ nsenter -t $X -m -- chroot $Q /usr/bin/env DISPLAY=:0 /usr/bin/xrandr -q 2>/dev/null; }
etendu(){ T=/data/data/com.termux/files; su $(stat -c %u $T/home) -c "export HOME=$T/home PREFIX=$T/usr PATH=$T/usr/bin:/system/bin TMPDIR=$T/usr/tmp; $T/usr/bin/bash $T/home/.shortcuts/tasks/7-Bureau-Etendu $1" < /dev/null > /dev/null 2>&1; }
if [ "${1:-marche}" = marche ] || [ "$1" = repare ]; then
    l=$(ecrans | sed -n 's/^builtin connected.* \([0-9]*\)x\([0-9]*\)+.*/\1 \2/p'); set -- "${1:-marche}" $l
    if [ -n "$3" ] && [ $2 -gt $(($3*2)) ]; then etendu arret; etendu marche; i=0; while [ $i -lt 24 ] && ! ecrans | grep -q '^external connected'; do sleep 0.25; i=$((i+1)); done; echo "ecrans repares : $(ecrans | grep -c ' connected')"; fi
    [ "$1" = repare ] && exit 0
fi
case "${1:-marche}" in marche|arret) sh $Q/home/alex/projets/kde-wayland/lumiere.sh "${1:-marche}";; esac # la réglette de luminosité
nsenter -t $X -m -- chroot $Q /usr/bin/env -i HOME=/root PATH=/usr/local/bin:/usr/bin LANG=C TERM=dumb O="${1:-marche}" SANS_PW="$SANS_PW" HZ="${HZ-60000}" ATT="${ATT-1}" CPT="${CPT-0}" TZ="$(getprop persist.sys.timezone)" /bin/bash -c '
N=/opt/kde-essai; P=/home/alex/projets/kde-wayland; R=/tmp/runtime-kde
liste(){ for p in /proc/[0-9]*; do [ "$(readlink $p/root 2>/dev/null)" = "$N" ] && echo ${p#/proc/}; done; }
vivant(){ for p in $(pgrep -x "startplasma-way|kwin_wayland_wr"); do [ "$(readlink /proc/$p/root 2>/dev/null)" = "$N" ] && return 0; done; return 1; }
passeur(){ pgrep -f "^/bin/bash $P/passeur.sh"; }
nettoie(){ kill $(passeur) 2>/dev/null; l=$(liste); [ -n "$l" ] && kill -TERM $l 2>/dev/null; for i in $(seq 1 24); do [ -z "$(liste)" ] && break; sleep 0.25; done; l=$(liste); [ -n "$l" ] && kill -KILL $l 2>/dev/null
  for p in /proc/[0-9]*; do grep -qzx "BUREAU_KDE=1" $p/environ 2>/dev/null && kill ${p#/proc/} 2>/dev/null; done; }
case "$O" in
etat) vivant && echo marche || echo arret; exit 0;;
arret) nettoie; echo "KDE arrete"; exit 0;;
esac
vivant && { echo "KDE tourne deja"; exit 0; }
[ -z "$(liste)" ] || nettoie # des services d une session finie
m(){ mountpoint -q $N/$2 || mount $1 $N/$2; }
m "-t proc proc" proc; m "--bind /dev" dev; m "--bind /dev/pts" dev/pts; m "--bind /dev/shm" dev/shm; m "--bind /sys" sys; m "--bind /tmp" tmp; m "--rbind /home/alex" home/alex
mkdir -p $N/usr/local/share/icons $N/usr/share/pixmaps-arch $N/run/dbus; m "--bind /usr/share/icons" usr/local/share/icons
[ -e $N/usr/local/share/pixmaps ] || [ -L $N/usr/local/share/pixmaps ] || ln -s /usr/share/pixmaps-arch $N/usr/local/share/pixmaps; m "--bind /usr/share/pixmaps" usr/share/pixmaps-arch
rm -rf $R; mkdir -p $R; mkfifo $R/arch; [ "$SANS_PW" = 1 ] && touch $R/sans-pipewire; chown -R 1001:1001 $R; chmod 700 $R; chmod 600 $R/arch; rm -f $N/run/dbus/pid; chroot $N /usr/bin/dbus-daemon --system --fork 2>/dev/null
V=/usr/lib/kwin-vrai; mkdir -p $N$V; [ "$(head -c 2 $N/usr/bin/kwin_wayland)" = "#!" ] || { mv $N/usr/bin/kwin_wayland $N$V/kwin_wayland; setcap -r $N$V/kwin_wayland 2>/dev/null; }
cat > $N/usr/bin/kwin_wayland <<FIN
#!/bin/sh
/usr/local/bin/placer-ecrans &
[ -e \$XDG_RUNTIME_DIR/sans-pipewire ] || pgrep -x pipewire > /dev/null || pipewire > /dev/null 2>&1 &
[ -n "\$KWIN_RESTART_COUNT" ] || /usr/local/bin/garde-bureau &
[ -n "\$KWIN_RESTART_COUNT" ] || /usr/local/bin/garde-lumiere &
[ -n "\$KWIN_RESTART_COUNT" ] || /usr/local/bin/arch-lance /home/alex/projets/kde-wayland/presse-papiers.py &
[ -e /opt/adapte-kwin.so ] && export ADAPTE_SUITE="\$LD_PRELOAD" LD_PRELOAD="\$LD_PRELOAD:/opt/adapte-kwin.so"
exec $V/kwin_wayland --no-lockscreen --x11-display :0 --width 1696 --height 1200 --output-count 2 "\$@"
FIN
 chmod 755 $N/usr/bin/kwin_wayland
K=/home/alex/.config-kde; if [ ! -d $K ]; then mkdir -p $K; printf "[Layout]\nLayoutList=fr\nUse=true\n" > $K/kxkbrc; printf "[Daemon]\nAutolock=false\nLockOnResume=false\n" > $K/kscreenlockerrc; printf "[Basic Settings]\nIndexing-Enabled=false\n" > $K/baloofilerc
  printf "[General]\nBrowserApplication=firefox.desktop\n" > $K/kdeglobals; printf "[General]\nloginMode=emptySession\n" > $K/ksmserverrc; printf "[KSplash]\nEngine=none\nTheme=None\n" > $K/ksplashrc; chown -R 1001:1001 $K; fi
for x in share cache; do :; done; mkdir -p /home/alex/.local/share-kde /home/alex/.cache-kde; chown 1001:1001 /home/alex/.local/share-kde /home/alex/.cache-kde
rm -rf /home/alex/.local/share-kde/kwin/scripts/dispositions; mkdir -p /home/alex/.local/share-kde/kwin/scripts; cp -r $P/dispositions /home/alex/.local/share-kde/kwin/scripts/; chown -R 1001:1001 /home/alex/.local/share-kde/kwin
grep -q dispositionsEnabled $K/kwinrc 2>/dev/null || { printf "\n[Plugins]\ndispositionsEnabled=true\n\n[Windows]\nElectricBorderMaximize=false\nElectricBorderTiling=false\n" >> $K/kwinrc; chown 1001:1001 $K/kwinrc; }
python3 -I $P/applis.py; cp $P/arch-lance $P/placer-ecrans $P/garde-bureau $P/garde-lumiere $N/usr/local/bin/; chmod 755 $N/usr/local/bin/*; cp $P/adapte-kgsl.so $N/opt/
# le module de luminosité suit la version de KWin : recompilé si elle change, absent si ça échoue (KDE marche sans)
k=$(stat -c %s-%Y $N/usr/lib/libkwin.so.6); [ "$(cat $P/adapte-kwin.pour 2>/dev/null)" = "$k" ] || { rm -f $P/adapte-kwin.so; su - alex -c "bash $P/compile-kwin.sh $P/adapte-kwin.cpp $P/adapte-kwin.so" > $R/compile-kwin.log 2>&1 && echo "$k" > $P/adapte-kwin.pour; }
rm -f $N/opt/adapte-kwin.so; [ -s $P/adapte-kwin.so ] && cp $P/adapte-kwin.so $N/opt/
[ -e "/usr/share/zoneinfo/$TZ" ] && for r in "" $N; do ln -sfn "/usr/share/zoneinfo/$TZ" $r/etc/localtime; done # le fuseau d Android
setsid /bin/bash $P/passeur.sh > $R/passeur.log 2>&1 < /dev/null &
[ -x /home/alex/.local/bin/son-ecran-auto ] && ! pgrep -f "bin/son-ecran-auto" > /dev/null && setsid /usr/bin/su - alex -c "export BUREAU_KDE=1 DISPLAY=:0 TMPDIR=/tmp; exec ~/.local/bin/son-ecran-auto >> /tmp/son-ecran-auto.log 2>&1" < /dev/null > /dev/null 2>&1 &
setsid chroot --userspec=1001:1001 --groups=1001,983,992,995,1003,1004,1023,3003 $N /usr/bin/env -i HOME=/home/alex USER=alex LOGNAME=alex SHELL=/bin/bash PATH=/usr/local/bin:/usr/bin LANG=fr_FR.UTF-8 TZ="$TZ" XDG_RUNTIME_DIR=$R DISPLAY=:0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE XDG_CONFIG_HOME=$K XDG_CACHE_HOME=/home/alex/.cache-kde XDG_DATA_HOME=/home/alex/.local/share-kde XDG_DATA_DIRS=/usr/local/share:/usr/share \
  MESA_LOADER_DRIVER_OVERRIDE=kgsl TU_DEBUG=noconform FD_MESA_DEBUG=sysmem LD_PRELOAD=/opt/adapte-kgsl.so KWIN_RENDER_NODES=/dev/kgsl-3d0 KWIN_DISABLE_VULKAN=1 QT_FORCE_STDERR_LOGGING=1 KDE_DEBUG=1 ADAPTE_PLANTAGE=1 ADAPTE_LUMIERE=1 ADAPTE_HZ="$HZ" ADAPTE_ATTENTE="$ATT" ADAPTE_COMPTE="$CPT" dbus-run-session startplasma-wayland > $R/plasma.log 2>&1 < /dev/null &
for i in $(seq 1 120); do pgrep -x plasmashell > /dev/null && { echo "KDE demarre"; exit 0; }; grep -q "Shutting down" $R/plasma.log 2>/dev/null && break; sleep 0.25; done; echo "KDE ne demarre pas, journal : $R/plasma.log"; exit 1'
c=$?; [ "${1:-marche}" = marche ] && [ $c = 0 ] && [ -z "$(veilleurs)" ] && { setsid sh "$MOI" veille > /dev/null 2>&1 < /dev/null & }
case "${1:-marche}" in marche) setsid sh /data/local/arch/home/alex/projets/widget-arch/etat-widget.sh fini < /dev/null > /dev/null 2>&1 & ;; arret) sh /data/local/arch/home/alex/projets/widget-arch/etat-widget.sh;; esac # le widget
exit $c
