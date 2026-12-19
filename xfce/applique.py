#!/usr/bin/python3
"""Applique à une configuration XFCE (dossier .config) le travail fait pour KDE. Usage : applique.py dossier. Sans effet si déjà fait. XFCE doit être arrêté."""
import os, re, sys
C = sys.argv[1]; X = C + '/xfce4/xfconf/xfce-perchannel-xml/'
def ecrit(p, t): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(t)
# la réglette de luminosité, juste avant le bouton du son de la barre principale
p = X + 'xfce4-panel.xml'; t = open(p, encoding='utf-8').read()
if 'plugin-40"' not in t:
    i = t.index('<property name="panel-1"'); j = t.index('<property name="panel-2"', i); s = '        <value type="int" value="1"/>\n'
    assert t[i:j].count(s) == 1; t = t[:i] + t[i:j].replace(s, '        <value type="int" value="40"/>\n' + s) + t[j:]
    a = '  <property name="plugins" type="empty">\n'; assert t.count(a) == 1
    t = t.replace(a, a + '    <property name="plugin-40" type="string" value="launcher">\n      <property name="items" type="array">\n        <value type="string" value="luminosite.desktop"/>\n      </property>\n    </property>\n'); ecrit(p, t)
ecrit(C + '/xfce4/panel/launcher-40/luminosite.desktop', '[Desktop Entry]\nType=Application\nName=Luminosité\nIcon=display-brightness-symbolic\nExec=/home/alex/projets/xfce-comme-kde/luminosite.py\nStartupNotify=false\nTerminal=false\n')
# aucun verrouillage : ni automatique, ni par Ctrl+Alt+L
canal = lambda n, c: f'<?xml version="1.1" encoding="UTF-8"?>\n\n<channel name="{n}" version="1.0">\n{c}</channel>\n'
p = X + 'xfce4-session.xml'; cmd = '<property name="LockCommand" type="string" value="/usr/bin/true"/>'; g = '  <property name="general" type="empty">\n'
if not os.path.exists(p): ecrit(p, canal('xfce4-session', f'{g}    {cmd}\n  </property>\n'))
elif 'LockCommand' not in (t := open(p, encoding='utf-8').read()): ecrit(p, t.replace(g, f'{g}    {cmd}\n', 1) if g in t else t.replace('</channel>', f'{g}    {cmd}\n  </property>\n</channel>'))
p = X + 'xfce4-screensaver.xml'
if not os.path.exists(p): ecrit(p, canal('xfce4-screensaver', '  <property name="saver" type="empty">\n    <property name="enabled" type="bool" value="false"/>\n  </property>\n  <property name="lock" type="empty">\n    <property name="enabled" type="bool" value="false"/>\n  </property>\n'))
ecrit(C + '/autostart/xfce4-screensaver.desktop', '[Desktop Entry]\nType=Application\nName=Screensaver\nHidden=true\n')
# Legcord sans le glitch du pilote
p = C + '/autostart/legcord.desktop'
if os.path.exists(p) and 'sysmem' not in (t := open(p, encoding='utf-8').read()): ecrit(p, re.sub(r'^Exec=(/home/alex/Legcord/)', r'Exec=env FD_MESA_DEBUG=sysmem \1', t, flags=re.M))
import xml.dom.minidom as d
for f in ('xfce4-panel', 'xfce4-session', 'xfce4-screensaver'): d.parse(X + f + '.xml')
print('configuration XFCE ok')
