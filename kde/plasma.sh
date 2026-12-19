#!/system/bin/sh
# KDE Plasma (Wayland) full screen on Termux:X11, one KWin output per monitor. Runs as root, on the Android side.
#   plasma.sh start | stop | status | close-xfce   (close-xfce: closes XFCE and its applications, the X server stays)
Q=/data/local/arch; X=$(pgrep -f '^termux-x11 com.termux.x11' | head -1); [ -n "$X" ] || { echo "Termux:X11 is not running"; exit 1; }
# After logging out of Plasma: clean everything up and go back to Android, so that starting it again always works.
SELF="$(readlink -f "$0")"; watchers(){ pgrep -f "^sh $SELF watch"; }
if [ "$1" = watch ]; then
    F=/data/data/com.termux/files/usr/tmp/runtime-kde/watch; V=; for p in $(pgrep -x startplasma-way); do case "$(readlink /proc/$p/root)" in */opt/plasma) V=$p;; esac; done
    [ -n "$V" ] || exit 1; rm -f $F; mkfifo $F; exec 3<>$F; K=; n=0
    alive(){ l=; { read -r l < /proc/$1/stat; } 2>/dev/null; case "$l" in ''|*') Z '*) return 1;; esac; return 0; } # alive, and not a zombie
    i=0; while [ -z "$K" ] && [ $i -lt 100 ] && alive $V; do for p in $(pgrep -x ksmserver); do case "$(readlink /proc/$p/root)" in */opt/plasma) K=$p;; esac; done; [ -n "$K" ] || read -t 0.2 x <&3; i=$((i+1)); done; : ${K:=$V} # the session manager, found right away
    while alive $V; do read -t 2 x <&3 # (waits without starting a program)
        alive $K || { n=$((n+1)); [ $n -ge 2 ] && break; } # "Shut down" and "Restart" wait for a system that never answers
    done
    FROM_WATCH=1 sh "$SELF" stop; dumpsys activity activities | grep topResumed | grep -q com.termux.x11 && am start -a android.intent.action.MAIN -c android.intent.category.HOME; exit 0
fi
[ "$1" = stop ] && [ -z "$FROM_WATCH" ] && for p in $(watchers); do kill $p; done
# One client always stays connected: without any, Termux:X11 resets and forgets the external monitor.
if [ "$1" != status ] && ! pgrep -f '^python3 /home/user/plasma/kde/keep-x-alive.py' > /dev/null; then nsenter -t $X -m -- chroot $Q /usr/bin/setsid /usr/bin/env -i PATH=/usr/bin python3 /home/user/plasma/kde/keep-x-alive.py < /dev/null > /dev/null 2>&1 & sleep 0.5; fi
if [ "$1" = close-xfce ]; then
    arch(){ for p in /proc/[0-9]*; do [ "$(readlink $p/root 2>/dev/null)" = /data/local/arch ] && [ "$(stat -c %u $p 2>/dev/null)" = 1001 ] && echo ${p#/proc/}; done; }
    l=$(pidof xfce4-session); [ -n "$l" ] && kill -TERM $l; i=0; while [ $i -lt 16 ] && [ -n "$(pidof xfce4-session)" ]; do sleep 0.25; i=$((i+1)); done
    l=$(arch); [ -n "$l" ] && kill -TERM $l 2>/dev/null; i=0; while [ $i -lt 16 ] && [ -n "$(arch)" ]; do sleep 0.25; i=$((i+1)); done; l=$(arch); [ -n "$l" ] && kill -KILL $l 2>/dev/null; echo "XFCE closed"; exit 0
fi
# Termux:X11 sometimes forgets to declare the external monitor: a single output, as wide as both. Turning the extended desktop off and on repairs it.
# (EXTENDED_CMD: your own command taking start or stop; extended mode needs a patched Termux:X11, not included here)
outputs(){ nsenter -t $X -m -- chroot $Q /usr/bin/env DISPLAY=:0 /usr/bin/xrandr -q 2>/dev/null; }
extended(){ T=/data/data/com.termux/files; su $(stat -c %u $T/home) -c "export HOME=$T/home PREFIX=$T/usr PATH=$T/usr/bin:/system/bin TMPDIR=$T/usr/tmp; ${EXTENDED_CMD:-true} $1" < /dev/null > /dev/null 2>&1; }
if [ "${1:-start}" = start ] || [ "$1" = repair ]; then
    l=$(outputs | sed -n 's/^builtin connected.* \([0-9]*\)x\([0-9]*\)+.*/\1 \2/p'); set -- "${1:-start}" $l
    if [ -n "$3" ] && [ $2 -gt $(($3*2)) ]; then extended stop; extended start; i=0; while [ $i -lt 24 ] && ! outputs | grep -q '^external connected'; do sleep 0.25; i=$((i+1)); done; echo "outputs repaired: $(outputs | grep -c ' connected')"; fi
    [ "$1" = repair ] && exit 0
fi
case "${1:-start}" in start|stop) sh $Q/home/user/plasma/kde/android-brightness.sh "${1:-start}";; esac # the brightness slider
nsenter -t $X -m -- chroot $Q /usr/bin/env -i HOME=/root PATH=/usr/local/bin:/usr/bin LANG=C TERM=dumb O="${1:-start}" NO_PIPEWIRE="$NO_PIPEWIRE" HZ="${HZ-60000}" WAIT="${WAIT-1}" COUNT="${COUNT-0}" TZ="$(getprop persist.sys.timezone)" /bin/bash -c '
N=/opt/plasma; P=/home/user/plasma/kde; R=/tmp/runtime-kde
procs(){ for p in /proc/[0-9]*; do [ "$(readlink $p/root 2>/dev/null)" = "$N" ] && echo ${p#/proc/}; done; }
running(){ for p in $(pgrep -x "startplasma-way|kwin_wayland_wr"); do [ "$(readlink /proc/$p/root 2>/dev/null)" = "$N" ] && return 0; done; return 1; }
runner(){ pgrep -f "^/bin/bash $P/arch-runner.sh"; }
cleanup(){ kill $(runner) 2>/dev/null; l=$(procs); [ -n "$l" ] && kill -TERM $l 2>/dev/null; for i in $(seq 1 24); do [ -z "$(procs)" ] && break; sleep 0.25; done; l=$(procs); [ -n "$l" ] && kill -KILL $l 2>/dev/null
  for p in /proc/[0-9]*; do grep -qzx "PLASMA_SESSION=1" $p/environ 2>/dev/null && kill ${p#/proc/} 2>/dev/null; done; }
case "$O" in
status) running && echo running || echo stopped; exit 0;;
stop) cleanup; echo "Plasma stopped"; exit 0;;
esac
running && { echo "Plasma is already running"; exit 0; }
[ -z "$(procs)" ] || cleanup # services left by a finished session
m(){ mountpoint -q $N/$2 || mount $1 $N/$2; }
m "-t proc proc" proc; m "--bind /dev" dev; m "--bind /dev/pts" dev/pts; m "--bind /dev/shm" dev/shm; m "--bind /sys" sys; m "--bind /tmp" tmp; m "--rbind /home/user" home/user
mkdir -p $N/usr/local/share/icons $N/usr/share/pixmaps-arch $N/run/dbus; m "--bind /usr/share/icons" usr/local/share/icons
[ -e $N/usr/local/share/pixmaps ] || [ -L $N/usr/local/share/pixmaps ] || ln -s /usr/share/pixmaps-arch $N/usr/local/share/pixmaps; m "--bind /usr/share/pixmaps" usr/share/pixmaps-arch
rm -rf $R; mkdir -p $R; mkfifo $R/arch; [ "$NO_PIPEWIRE" = 1 ] && touch $R/no-pipewire; chown -R 1001:1001 $R; chmod 700 $R; chmod 600 $R/arch; rm -f $N/run/dbus/pid; chroot $N /usr/bin/dbus-daemon --system --fork 2>/dev/null
V=/usr/lib/kwin-real; mkdir -p $N$V; [ "$(head -c 2 $N/usr/bin/kwin_wayland)" = "#!" ] || { mv $N/usr/bin/kwin_wayland $N$V/kwin_wayland; setcap -r $N$V/kwin_wayland 2>/dev/null; }
cat > $N/usr/bin/kwin_wayland <<EOF
#!/bin/sh
/usr/local/bin/place-outputs &
[ -e \$XDG_RUNTIME_DIR/no-pipewire ] || pgrep -x pipewire > /dev/null || pipewire > /dev/null 2>&1 &
[ -n "\$KWIN_RESTART_COUNT" ] || /usr/local/bin/desktop-guard &
[ -n "\$KWIN_RESTART_COUNT" ] || /usr/local/bin/brightness-bridge &
[ -n "\$KWIN_RESTART_COUNT" ] || /usr/local/bin/arch-run /home/user/plasma/kde/clipboard-bridge.py &
[ -e /opt/kwin-brightness.so ] && export SHIM_NEXT_PRELOAD="\$LD_PRELOAD" LD_PRELOAD="\$LD_PRELOAD:/opt/kwin-brightness.so"
exec $V/kwin_wayland --no-lockscreen --x11-display :0 --width 1696 --height 1200 --output-count 2 "\$@"
EOF
 chmod 755 $N/usr/bin/kwin_wayland
K=/home/user/.config-kde; if [ ! -d $K ]; then mkdir -p $K; printf "[Layout]\nLayoutList=us\nUse=true\n" > $K/kxkbrc; printf "[Daemon]\nAutolock=false\nLockOnResume=false\n" > $K/kscreenlockerrc; printf "[Basic Settings]\nIndexing-Enabled=false\n" > $K/baloofilerc
  printf "[General]\nBrowserApplication=firefox.desktop\n" > $K/kdeglobals; printf "[General]\nloginMode=emptySession\n" > $K/ksmserverrc; printf "[KSplash]\nEngine=none\nTheme=None\n" > $K/ksplashrc; chown -R 1001:1001 $K; fi
mkdir -p /home/user/.local/share-kde /home/user/.cache-kde; chown 1001:1001 /home/user/.local/share-kde /home/user/.cache-kde
python3 -I $P/menu-apps.py; cp $P/arch-run $P/place-outputs $P/desktop-guard $P/brightness-bridge $N/usr/local/bin/; chmod 755 $N/usr/local/bin/*; cp $P/kgsl-shim.so $N/opt/
# the brightness module follows the KWin version: rebuilt when it changes, absent if that fails (Plasma works without it)
k=$(stat -c %s-%Y $N/usr/lib/libkwin.so.6); [ "$(cat $P/kwin-brightness.built-for 2>/dev/null)" = "$k" ] || { rm -f $P/kwin-brightness.so; su - user -c "bash $P/build-kwin-module.sh $P/kwin-brightness.cpp $P/kwin-brightness.so" > $R/build-kwin-module.log 2>&1 && echo "$k" > $P/kwin-brightness.built-for; }
rm -f $N/opt/kwin-brightness.so; [ -s $P/kwin-brightness.so ] && cp $P/kwin-brightness.so $N/opt/
[ -e "/usr/share/zoneinfo/$TZ" ] && for r in "" $N; do ln -sfn "/usr/share/zoneinfo/$TZ" $r/etc/localtime; done # the time zone of Android
setsid /bin/bash $P/arch-runner.sh > $R/arch-runner.log 2>&1 < /dev/null &
setsid chroot --userspec=1001:1001 --groups=1001,983,992,995,1003,1004,1023,3003 $N /usr/bin/env -i HOME=/home/user USER=user LOGNAME=user SHELL=/bin/bash PATH=/usr/local/bin:/usr/bin LANG=C.UTF-8 TZ="$TZ" XDG_RUNTIME_DIR=$R DISPLAY=:0 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE XDG_CONFIG_HOME=$K XDG_CACHE_HOME=/home/user/.cache-kde XDG_DATA_HOME=/home/user/.local/share-kde XDG_DATA_DIRS=/usr/local/share:/usr/share \
  MESA_LOADER_DRIVER_OVERRIDE=kgsl TU_DEBUG=noconform FD_MESA_DEBUG=sysmem LD_PRELOAD=/opt/kgsl-shim.so KWIN_RENDER_NODES=/dev/kgsl-3d0 KWIN_DISABLE_VULKAN=1 QT_FORCE_STDERR_LOGGING=1 KDE_DEBUG=1 SHIM_BACKTRACE=1 SHIM_BRIGHTNESS=1 SHIM_HZ="$HZ" SHIM_WAIT="$WAIT" SHIM_COUNT="$COUNT" dbus-run-session startplasma-wayland > $R/plasma.log 2>&1 < /dev/null &
for i in $(seq 1 120); do pgrep -x plasmashell > /dev/null && { echo "Plasma started"; exit 0; }; grep -q "Shutting down" $R/plasma.log 2>/dev/null && break; sleep 0.25; done; echo "Plasma did not start, log: $R/plasma.log"; exit 1'
c=$?; [ "${1:-start}" = start ] && [ $c = 0 ] && [ -z "$(watchers)" ] && { setsid sh "$SELF" watch > /dev/null 2>&1 < /dev/null & }
exit $c
