#!/usr/bin/env python3
"""Plasma's menu: the applications of the main Arch, started through arch-run. Runs in the main Arch, as root."""
import os, re, shutil
N = '/opt/plasma'; B = N + '/usr/local/share/applications'
shutil.rmtree(B, ignore_errors=True); os.makedirs(B); kde = set(os.listdir(N + '/usr/share/applications')); n = []
for d in ('/usr/share/applications', '/home/user/.local/share/applications'):
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else ():
        if not f.endswith('.desktop') or f in kde or re.match(r'(xfce|thunar|panel-|kcm_|org\.kde|polkit|xdg-)', f):
            continue
        try: t = open(f'{d}/{f}', encoding='utf-8').read()
        except OSError: continue
        if re.search(r'^(NoDisplay|Hidden|Terminal)=true', t, re.M | re.I) or re.search(r'^OnlyShowIn=(?!.*KDE)', t, re.M): continue
        t = re.sub(r'^Exec=', 'Exec=/usr/local/bin/arch-run ', t, flags=re.M); t = re.sub(r'^(TryExec|DBusActivatable|Path)=.*\n', '', t, flags=re.M)
        open(f'{B}/{f}', 'w', encoding='utf-8').write(t); n.append(f[:-8])
print(len(n), 'apps:', ' '.join(n))
