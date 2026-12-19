#!/usr/bin/python3
"""Relie le presse-papiers de KDE à celui d'Android (que Termux:X11 tient sur l'écran X :0). Texte seulement. Dans l'Arch principal ; finit avec KDE."""
import os, sys
os.environ['DISPLAY'] = ':0'; os.environ['GDK_BACKEND'] = 'x11'
for v in ('WAYLAND_DISPLAY', 'XAUTHORITY'): os.environ.pop(v, None)
import gi
gi.require_version('Gtk', '3.0'); gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, Gio, GLib, Gtk
bus = Gio.bus_get_sync(Gio.BusType.SESSION); x = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD); dernier = None
def klipper(m, args=None, suite=None):
    def fini(b, r):
        try: rep = b.call_finish(r)
        except GLib.Error: return # le bureau n'est pas encore là
        if suite: suite(rep.unpack()[0] if rep.n_children() else None)
    bus.call('org.kde.klipper', '/klipper', 'org.kde.klipper.klipper', m, args, None, Gio.DBusCallFlags.NO_AUTO_START, 5000, None, fini)
def vers_kde(c, t, *_):
    global dernier
    if t and t != dernier and len(t) < 2_000_000: dernier = t; klipper('setClipboardContents', GLib.Variant('(s)', (t,)))
def vers_android(t):
    global dernier
    if t and t != dernier: dernier = t; x.set_text(t, -1); x.set_can_store(None)
x.connect('owner-change', lambda c, e: c.request_text(vers_kde))
bus.signal_subscribe('org.kde.klipper', 'org.kde.klipper.klipper', 'clipboardHistoryUpdated', '/klipper', None, Gio.DBusSignalFlags.NONE, lambda *a: klipper('getClipboardContents', None, vers_android))
bus.connect('closed', lambda *a: Gtk.main_quit()); bus.set_exit_on_close(False)
print('presse-papiers: relie', file=sys.stderr, flush=True); Gtk.main()
