#!/usr/bin/python3
"""Réglette de luminosité pour XFCE : même relais que KDE (projets/kde-wayland/lumiere.sh, lancé par start-arch.sh). Se ferme quand on clique ailleurs."""
import os, sys, time, gi
gi.require_version('Gtk', '3.0'); gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, GLib, Gtk
D = os.environ.get('LUM_D', '/opt/kde-essai/opt/lumiere')
def lit(f, d=100):
    try: return max(1, min(100, int(open(f'{D}/{f}').read())))
    except (OSError, ValueError): return d
def ecrit(f, v): open(f'{D}/{f}', 'w').write(f'{v}\n')
class Reglette(Gtk.Window):
    def __init__(s):
        super().__init__(title='Luminosité', decorated=False, resizable=False, skip_taskbar_hint=True, type_hint=Gdk.WindowTypeHint.UTILITY, window_position=Gtk.WindowPosition.MOUSE)
        s.envoi = 0; s.touche = s.finie = False; s.nee = time.monotonic(); b = Gtk.Box(spacing=8, margin=12); b.add(Gtk.Image.new_from_icon_name('display-brightness-symbolic', Gtk.IconSize.LARGE_TOOLBAR))
        s.r = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 100, 1); s.r.set_size_request(280, -1); s.r.set_value_pos(Gtk.PositionType.RIGHT); s.r.set_value(lit('android')); b.add(s.r); s.add(b)
        s.r.connect('value-changed', s.change); s.connect('focus-out-event', s.ailleurs); s.connect('key-press-event', lambda w, e: e.keyval == Gdk.KEY_Escape and s.destroy()); s.connect('destroy', s.fin)
        ecrit('demande', 1); GLib.timeout_add(500, s.relit)
    def fin(s, *a):
        s.finie = True
        if Gtk.main_level(): Gtk.main_quit()
    def ailleurs(s, *a): # cliquer ailleurs ferme, mais pas une fenêtre qui prend la main pendant l'ouverture
        if time.monotonic() - s.nee < 0.8: GLib.timeout_add(150, lambda: s.finie or s.present())
        elif not s.finie: s.destroy()
        return False
    def relit(s): # la valeur d'Android, si on n'a encore rien touché
        if not s.touche and not s.finie: s.r.handler_block_by_func(s.change); s.r.set_value(lit('android')); s.r.handler_unblock_by_func(s.change)
    def change(s, r):
        s.touche = True
        if not s.envoi: s.envoi = GLib.timeout_add(80, s.envoie)
    def envoie(s):
        s.envoi = 0
        if not s.finie: ecrit('voulu', int(s.r.get_value()))
if __name__ == '__main__':
    if not os.path.isdir(D): sys.exit('relais de luminosité absent : relancer Arch')
    Reglette().show_all(); Gtk.main()
