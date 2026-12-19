#!/bin/bash
# In the main Arch, as the user: builds kwin-brightness.so against the KWin installed in /opt/plasma. Usage: build-kwin-module.sh source output
I=/opt/plasma/usr/include; o=(); for d in $I/kwin $I/qt6 $I/qt6/Qt* $I/KF6/*; do [ -d "$d" ] && o+=(-isystem "$d"); done
exec g++ -std=c++23 -O2 -fPIC -shared -Wall "${o[@]}" -idirafter $I "$1" -o "$2" -ldl
