#!/bin/bash
# Dans l'Arch principal, en alex : compile adapte-kwin.so contre le KWin installé dans /opt/kde-essai. Usage : compile-kwin.sh source sortie
I=/opt/kde-essai/usr/include; o=(); for d in $I/kwin $I/qt6 $I/qt6/Qt* $I/KF6/*; do [ -d "$d" ] && o+=(-isystem "$d"); done
exec g++ -std=c++23 -O2 -fPIC -shared -Wall "${o[@]}" -idirafter $I "$1" -o "$2" -ldl
