#!/bin/bash
# In the main Arch, as root: runs as the user what Plasma asks for through arch-run.
while read -r l <&3; do
    c=$(printf %s "$l" | base64 -d) || continue
    e='export PLASMA_SESSION=1 XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE LD_PRELOAD=/home/user/plasma/kde/kgsl-shim.so MESA_LOADER_DRIVER_OVERRIDE=kgsl TU_DEBUG=noconform FD_MESA_DEBUG=sysmem MOZ_ENABLE_WAYLAND=1 TMPDIR=/tmp LC_ALL=C.UTF-8; '
    echo "$(date +%T) ${c##*; }"; setsid /usr/bin/su - user -c "$e$c" < /dev/null 3<&- &
done 3<> /tmp/runtime-kde/arch
