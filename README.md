# KDE Plasma (Wayland) on an Android tablet, through Termux:X11

Plasma 6.8 running in an Arch Linux ARM chroot on a rooted OnePlus Pad 4 (Adreno 840), drawn by the GPU, on the tablet screen and an external monitor. This repository holds the pieces we had to write because we found nothing ready-made.

**This is not an installer.** It works on one tablet. Paths, user name, group ids and screen sizes are those of that setup. The scripts here are an English translation of the ones in daily use: the C and C++ files compile to the same instructions as the originals, the other scripts were only checked for syntax after translation.

## The new pieces

| Problem | What worked | File |
|---|---|---|
| KWin finds no GPU: Android only has `/dev/kgsl-3d0` | an LD_PRELOAD library that shows it as a DRM render node | `kde/kgsl-shim.c` |
| plasmashell disappears without a message | without RealtimeKit its realtime limit is set to 0 and the kernel kills it; that call is ignored | `kde/kgsl-shim.c` |
| images shown before the GPU has finished them | wait for the GPU before presenting | `kde/kgsl-shim.c` |
| the wheel scrolls 120 times too far | correct the value KWin sends ([report](reports/kde-wheel.md)) | `kde/kgsl-shim.c` |
| one KWin window per output, to be placed on the right monitor | a small X11 program that places them and follows hotplug | `kde/place-outputs.c` |
| no brightness slider | declare the first output adjustable and relay the value to Android, both ways | `kde/kwin-brightness.cpp`, `kde/brightness-bridge`, `kde/android-brightness.sh` |
| no shared clipboard | a bridge between Klipper and the X server (text only) | `kde/clipboard-bridge.py` |
| external monitor forgotten by Termux:X11 | the X server resets when its last client leaves: keep one connected | `kde/keep-x-alive.py` |
| black screen after logging out | a watcher cleans up and goes back to the Android home screen | `kde/plasma.sh` |
| Windows 11 style snap layouts on XFCE | a separate program, two monitors supported | `xfce/snap-layouts.py` |

## Driver findings (Adreno 840, Mesa freedreno on kgsl)

| Problem | What worked | Where |
|---|---|---|
| shuffled blocks in menus | `FD_MESA_DEBUG=sysmem` | [report](reports/mesa-16482.md), `tests/tiles.c` |
| scrambled icons in Chromium/Electron, caused by `sysmem` | `--disable-gpu-rasterization` | [report](reports/mesa-16189.md), `kde/legcord-wrapper`, `tests/chromium_icons.py` |

## Glue

`kde/plasma.sh` starts and stops everything. `arch-run`, `arch-runner.sh` and `menu-apps.py` let Plasma, which lives in its own root (`/opt/plasma`), start the applications of the main Arch. `desktop-guard` and `panels.js` restart plasmashell and set up the panels.

For snap layouts in Plasma itself, good projects already exist, such as [KZones](https://github.com/gerritdevriese/kzones).

The second monitor relies on a patched Termux:X11 that is not included here.

Licence: MIT, except `kde/kwin-brightness.cpp`, which is built against KWin's headers and is GPL-2.0-or-later. Written with the help of Claude Code.
