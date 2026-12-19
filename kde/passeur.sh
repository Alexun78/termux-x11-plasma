#!/bin/bash
# Dans l'Arch principal, en root : exécute en alex ce que KDE demande par arch-lance.
while read -r l <&3; do
    c=$(printf %s "$l" | base64 -d) || continue
    e='export BUREAU_KDE=1 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE LD_PRELOAD=/home/alex/projets/kde-wayland/adapte-kgsl.so MESA_LOADER_DRIVER_OVERRIDE=kgsl TU_DEBUG=noconform FD_MESA_DEBUG=sysmem MOZ_ENABLE_WAYLAND=1 TMPDIR=/tmp LC_ALL=fr_FR.UTF-8; '
    echo "$(date +%T) ${c##*; }"; setsid /usr/bin/su - alex -c "$e$c" < /dev/null 3<&- &
done 3<> /tmp/runtime-kde/arch
