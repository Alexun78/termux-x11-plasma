#!/usr/bin/python3
"""Links Plasma's clipboard to Android's (which Termux:X11 keeps on X display :0). Text only. Runs in the main Arch; ends with Plasma."""
import os, sys
os.environ['DISPLAY'] = ':0'; os.environ['GDK_BACKEND'] = 'x11'
for v in ('WAYLAND_DISPLAY', 'XAUTHORITY'): os.environ.pop(v, None)
import gi
gi.require_version('Gtk', '3.0'); gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, Gio, GLib, Gtk
bus = Gio.bus_get_sync(Gio.BusType.SESSION); x = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD); last = None
def klipper(m, args=None, then=None):
    def done(b, r):
        try: reply = b.call_finish(r)
        except GLib.Error: return # the desktop is not there yet
        if then: then(reply.unpack()[0] if reply.n_children() else None)
    bus.call('org.kde.klipper', '/klipper', 'org.kde.klipper.klipper', m, args, None, Gio.DBusCallFlags.NO_AUTO_START, 5000, None, done)
def to_plasma(c, t, *_):
    global last
    if t and t != last and len(t) < 2_000_000: last = t; klipper('setClipboardContents', GLib.Variant('(s)', (t,)))
def to_android(t):
    global last
    if t and t != last: last = t; x.set_text(t, -1); x.set_can_store(None)
x.connect('owner-change', lambda c, e: c.request_text(to_plasma))
bus.signal_subscribe('org.kde.klipper', 'org.kde.klipper.klipper', 'clipboardHistoryUpdated', '/klipper', None, Gio.DBusSignalFlags.NONE, lambda *a: klipper('getClipboardContents', None, to_android))
bus.connect('closed', lambda *a: Gtk.main_quit()); bus.set_exit_on_close(False)
print('clipboard-bridge: linked', file=sys.stderr, flush=True); Gtk.main()
