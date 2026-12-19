# KDE Plasma (Wayland) on an Android tablet, through Termux:X11

Notes and scripts from getting Plasma 6.8 to run in an Arch Linux ARM chroot on a rooted OnePlus Pad 4 (Adreno 840), on the tablet screen and an external monitor. **This is not an installer**: paths, user name and screen sizes are those of one tablet, and the comments are in French. It is shared so that others can reuse the pieces.

| Problem | What worked | File |
|---|---|---|
| KWin finds no GPU: Android only has `/dev/kgsl-3d0` | an LD_PRELOAD library that shows it as a DRM render node | `kde/adapte-kgsl.c` |
| plasmashell disappears without a message | without RealtimeKit its realtime limit is set to 0 and the kernel kills it; that call is ignored | `kde/adapte-kgsl.c` |
| images shown before the GPU has finished them | wait for the GPU before presenting | `kde/adapte-kgsl.c` |
| shuffled blocks in menus | `FD_MESA_DEBUG=sysmem` ([report](reports/mesa-16482.md)) | `tests/tiles.c` |
| scrambled icons in Chromium/Electron, caused by `sysmem` | `--disable-gpu-rasterization` ([report](reports/mesa-16189.md)) | `kde/legcord-net` |
| the wheel scrolls 120 times too far | correct the value KWin sends ([report](reports/kde-wheel.md)) | `kde/adapte-kgsl.c` |
| no brightness slider | declare the first output adjustable and relay the value to Android | `kde/adapte-kwin.cpp`, `kde/garde-lumiere`, `kde/lumiere.sh` |
| no shared clipboard | a bridge between Klipper and the X server (text only) | `kde/presse-papiers.py` |
| external monitor forgotten by Termux:X11 | the X server resets when its last client leaves: keep one connected | `kde/garde-x.py` |
| black screen after logging out | a watcher cleans up and goes back to the Android home screen | `kde/kde.sh` |
| Windows 11 style snap layouts on both screens | a KWin script, and a separate program for XFCE | `kde/dispositions`, `xfce/dispositions.py` |

The second monitor relies on a patched Termux:X11 that is not included here.

Licence: MIT, except `kde/adapte-kwin.cpp`, which is built against KWin's headers and is GPL-2.0-or-later. Written with the help of Claude Code.
