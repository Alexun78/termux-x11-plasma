#!/usr/bin/env python3
"""Le menu de KDE : les applis de l'Arch principal, lancées par arch-lance. Dans l'Arch principal, en root."""
import os, re, shutil
N = '/opt/kde-essai'; B = N + '/usr/local/share/applications'
shutil.rmtree(B, ignore_errors=True); os.makedirs(B); kde = set(os.listdir(N + '/usr/share/applications')); n = []
for d in ('/usr/share/applications', '/home/alex/.local/share/applications'):
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else ():
        if not f.endswith('.desktop') or f in kde or re.match(r'(xfce|thunar|panel-|kcm_|org\.kde|polkit|xdg-)', f):
            continue
        try: t = open(f'{d}/{f}', encoding='utf-8').read()
        except OSError: continue
        if re.search(r'^(NoDisplay|Hidden|Terminal)=true', t, re.M | re.I) or re.search(r'^OnlyShowIn=(?!.*KDE)', t, re.M): continue
        if f == 'firefox.desktop': t = re.sub(r'^Exec=.*?\bfirefox(-kde)?\b', 'Exec=/home/alex/projets/kde-wayland/firefox-kde', t, flags=re.M)
        t = re.sub(r'^Exec=', 'Exec=/usr/local/bin/arch-lance ', t, flags=re.M); t = re.sub(r'^(TryExec|DBusActivatable|Path)=.*\n', '', t, flags=re.M)
        open(f'{B}/{f}', 'w', encoding='utf-8').write(t); n.append(f[:-8])
print(len(n), 'applis :', ' '.join(n))
