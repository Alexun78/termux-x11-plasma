#!/usr/bin/env python3
"""Dispositions de fenêtres façon Windows 11, pour XFCE (X11).

- Glisser une fenêtre sur n'importe quel bord d'un écran : une barre de dispositions apparaît à côté du pointeur et un
  cadre montre la place prévue. Lâcher sur une case y place la fenêtre, lâcher ailleurs (bord, ou à côté des cases) la met
  en plein écran, sur l'écran du pointeur. Les autres fenêtres sont ensuite proposées pour remplir les cases vides.
- `dispositions.py choisir` (raccourci Super+Z) : la même barre, au clic, pour la fenêtre active.
- `dispositions.py stop` : arrête le programme.
Le réglage « tile_on_move » de xfwm4 doit être coupé (c'est ce programme qui s'occupe des bords).
"""
import os, signal, sys, fcntl, time
import gi
for n, v in (("Gtk", "3.0"), ("Gdk", "3.0"), ("GdkX11", "3.0"), ("Wnck", "3.0")):
    gi.require_version(n, v)
from gi.repository import Gdk, GdkX11, GLib, Gtk, Pango, Wnck

VERROU = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "dispositions.pid")
SEULEMENT = os.environ.get("DISPOSITIONS_SEULEMENT")  # essais : seulement les fenêtres dont le titre commence ainsi
T = 1 / 3
MODELES = [
    [(0, 0, 1, 1)],
    [(0, 0, .5, 1), (.5, 0, .5, 1)],
    [(0, 0, 2 * T, 1), (2 * T, 0, T, 1)],
    [(0, 0, T, 1), (T, 0, T, 1), (2 * T, 0, T, 1)],
    [(0, 0, .5, .5), (.5, 0, .5, .5), (0, .5, .5, .5), (.5, .5, .5, .5)],
]
LARGEUR, HAUTEUR, MARGE, ECART = 124, 76, 12, 4
BORD, RECUL, EPAIS = 30, 46, 7      # largeur de la zone d'un bord, distance de la barre au bord, trait du cadre
ATTENTE = .06                       # avant la barre
# Au bord commun à deux écrans, le pointeur ne bute pas : zone plus large, et un arrêt, pour traverser sans la barre.
BORD_MILIEU, RECUL_MILIEU, ATTENTE_MILIEU = 90, 104, .14
CSS = b"""
.dispo-fond { background-color: #202028; border: 1px solid #55555f; }
.dispo-case { background-color: #4a4a55; border-radius: 4px; }
.dispo-choisie, .dispo-cadre { background-color: #1793d1; }
.dispo-titre { color: #ffffff; font-weight: bold; }
.dispo-fond button { background-image: none; background-color: #33333d; color: #ffffff; border: none; padding: 8px; }
.dispo-fond button:hover { background-color: #1793d1; }
"""


def ecran_a(x, y):
    g = Gdk.Display.get_default().get_monitor_at_point(x, y).get_geometry()
    return g.x, g.y, g.width, g.height


def utile(m):
    """L'écran `m` sans les panneaux qui s'y trouvent."""
    x, y, l, h = m
    for f in Wnck.Screen.get_default().get_windows():
        if f.get_window_type() != Wnck.WindowType.DOCK:
            continue
        fx, fy, fl, fh = f.get_geometry()
        if not (m[0] <= fx + fl // 2 < m[0] + m[2] and m[1] <= fy + fh // 2 < m[1] + m[3]) or fl * fh > m[2] * m[3] // 4:
            continue
        if fl >= fh:
            if fy + fh // 2 > m[1] + m[3] // 2:
                h = min(h, fy - y)
            else:
                h -= fy + fh - y
                y = fy + fh
        elif fx + fl // 2 > m[0] + m[2] // 2:
            l = min(l, fx - x)
        else:
            l -= fx + fl - x
            x = fx + fl
    return x, y, l, h


def rectangle(m, case):
    x, y, l, h = utile(m)
    g, hz = x + round(case[0] * l), y + round(case[1] * h)
    return g, hz, x + round((case[0] + case[2]) * l) - g, y + round((case[1] + case[3]) * h) - hz


def dessin(vertical, ech):
    """Taille de la barre, et ses cases : (x, y, l, h), modèle, numéro."""
    a, b = round(LARGEUR * ech), round(HAUTEUR * ech)
    n, cases = len(MODELES), []
    for i, modele in enumerate(MODELES):
        ox, oy = (MARGE, MARGE + i * (b + MARGE)) if vertical else (MARGE + i * (a + MARGE), MARGE)
        for j, (cx, cy, cl, ch) in enumerate(modele):
            x, y = round(cx * a), round(cy * b)
            cases.append(((ox + x, oy + y, round((cx + cl) * a) - x, round((cy + ch) * b) - y), i, j))
    return (a + 2 * MARGE, MARGE + n * (b + MARGE)) if vertical else (MARGE + n * (a + MARGE), b + 2 * MARGE), cases


class Barre(Gtk.Window):
    def __init__(self, vertical, ech):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.survol, self.ecran, self.ou = None, None, (0, 0)
        fixe = Gtk.Fixed()
        self.add(fixe)
        self.get_style_context().add_class("dispo-fond")
        (self.l, self.h), cases = dessin(vertical, ech)
        self.set_default_size(self.l, self.h)
        self.cases = []
        for (x, y, l, h), i, j in cases:
            b = Gtk.EventBox()
            b.set_size_request(l - ECART, h - ECART)
            b.get_style_context().add_class("dispo-case")
            fixe.put(b, x, y)
            self.cases.append(((x, y, l, h), i, j, b))
        fixe.show_all()

    def montrer(self, m, bord, x, y, milieu=False):
        """Près du pointeur, en retrait du bord, entière sur l'écran."""
        ux, uy, ul, uh = utile(m)
        if bord in ("gauche", "droite"):
            recul = RECUL_MILIEU if milieu else RECUL
            px = ux + recul if bord == "gauche" else ux + ul - recul - self.l
            py = y - self.h // 2
        else:
            px = x - self.l // 2
            py = uy + RECUL if bord == "haut" else uy + uh - RECUL - self.h
        self.ou = (max(ux + 4, min(px, ux + ul - self.l - 4)), max(uy + 4, min(py, uy + uh - self.h - 4)))
        self.ecran = m
        self.move(*self.ou)
        self.show()
        self.get_window().raise_()
        if SEULEMENT:
            print("BARRE", bord, *self.ou, flush=True)

    def cacher(self):
        self.viser(None)
        self.ecran = None
        self.hide()

    def viser(self, case):
        if case is self.survol:
            return
        if self.survol:
            self.survol[3].get_style_context().remove_class("dispo-choisie")
        self.survol = case
        if case:
            case[3].get_style_context().add_class("dispo-choisie")

    def sous(self, x, y):
        x, y = x - self.ou[0], y - self.ou[1]
        return next((c for c in self.cases if c[0][0] <= x < c[0][0] + c[0][2] and c[0][1] <= y < c[0][1] + c[0][3]), None)

    def proche(self, x, y):
        return -60 <= x - self.ou[0] < self.l + 60 and -60 <= y - self.ou[1] < self.h + 60


class Cadre:
    """La place prévue, montrée par quatre traits (sans compositeur, une fenêtre ne peut pas être transparente)."""
    def __init__(self):
        self.traits, self.place = [], None
        for _ in range(4):
            w = Gtk.Window(type=Gtk.WindowType.POPUP)
            w.get_style_context().add_class("dispo-cadre")
            w.set_size_request(1, 1)
            self.traits.append(w)

    def montrer(self, place):
        if place == self.place:
            return
        self.place = place
        if place is None:
            for w in self.traits:
                w.hide()
            return
        x, y, l, h = place
        for w, (a, b, c, d) in zip(self.traits, ((x, y, l, EPAIS), (x, y + h - EPAIS, l, EPAIS), (x, y, EPAIS, h), (x + l - EPAIS, y, EPAIS, h))):
            w.move(a, b)
            w.resize(c, d)
            w.show()


class Complement(Gtk.Window):
    """Les autres fenêtres, proposées dans une case vide."""
    def __init__(self, appli, m, modele, vides, placees):
        super().__init__(type=Gtk.WindowType.POPUP)
        x, y, l, h = rectangle(m, MODELES[modele][vides[0]])
        pl, ph = min(l - 2 * MARGE, 460), min(h - 2 * MARGE, 130 + 52 * len(appli.autres(placees)))
        self.zone = (x + (l - pl) // 2, y + (h - ph) // 2, pl, ph)  # (au milieu de la case vide)
        self.get_style_context().add_class("dispo-fond")
        x, y, l, h = self.zone
        self.set_size_request(l, h)
        self.move(x, y)
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=14)
        titre = Gtk.Label(label="Que mettre ici ?")
        titre.get_style_context().add_class("dispo-titre")
        boite.pack_start(titre, False, False, 4)
        liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for f in appli.autres(placees):
            b = Gtk.Button()
            ligne = Gtk.Box(spacing=10)
            ligne.pack_start(Gtk.Image.new_from_pixbuf(f.get_icon()), False, False, 0)
            nom = Gtk.Label(label=f.get_name(), xalign=0, ellipsize=Pango.EllipsizeMode.END)
            ligne.pack_start(nom, True, True, 0)
            b.add(ligne)
            b.connect("clicked", lambda _b, f=f: appli.completer(m, modele, vides, placees, f))
            liste.pack_start(b, False, False, 0)
        defile = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        defile.add(liste)
        boite.pack_start(defile, True, True, 0)
        rien = Gtk.Button(label="Laisser vide")
        rien.connect("clicked", lambda _b: appli.completer(m, modele, vides, placees, None))
        boite.pack_start(rien, False, False, 0)
        self.add(boite)
        self.show_all()

    def contient(self, x, y):
        return self.zone[0] <= x < self.zone[0] + self.zone[2] and self.zone[1] <= y < self.zone[1] + self.zone[3]


class Appli:
    def __init__(self):
        style = Gtk.CssProvider()
        style.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.bureau = Wnck.Screen.get_default()
        self.bureau.force_update()
        self.racine = Gdk.get_default_root_window()
        self.souris = Gdk.Display.get_default().get_default_seat().get_pointer()
        self.barres, self.barre = {}, None  # la barre montrée, ou rien
        self.cadre = Cadre()
        self.zone = None  # le bord où se trouve le pointeur : (écran, nom, depuis quand)
        self.complement = None
        self.appuye = self.glisse = False
        self.fenetre = self.avant = None
        self.suites = 0
        self.au_clic = None  # la fenêtre, quand la barre est ouverte au clavier
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.choisir)
        GLib.timeout_add(150, self.suivre)

    # --- la souris
    def suivre(self):
        _w, x, y, masque = self.racine.get_device_position(self.souris)
        bouton = bool(masque & Gdk.ModifierType.BUTTON1_MASK)
        if bouton and not self.appuye:
            self.appui(x, y)
        elif bouton:
            self.mouvement(x, y)
        elif self.appuye:
            self.relache(x, y)
        elif self.au_clic and self.barre:
            self.viser(x, y, None)
        self.appuye = bouton
        GLib.timeout_add(35 if bouton or self.au_clic else 150, self.suivre)
        return False

    def appui(self, x, y):
        if self.au_clic:
            case, f, m = self.barre.sous(x, y), self.au_clic, self.barre.ecran
            self.au_clic = None
            self.cacher()
            if case:
                self.poser(f, m, case[1], case[2])
            self.fenetre = None
            return
        if self.complement:
            if not self.complement.contient(x, y):
                self.fermer_complement()
            self.fenetre = None
            return
        self.fenetre, self.avant, self.suites, self.glisse = None, None, 0, False
        self.chercher()

    def chercher(self):
        f = self.bureau.get_active_window()
        if f and self.ordinaire(f):
            self.fenetre, self.avant = f, f.get_geometry()

    def mouvement(self, x, y):
        f = self.bureau.get_active_window()
        if self.complement or not f or not self.ordinaire(f):
            return
        if f is not self.fenetre:  # (le clic vient de la rendre active)
            self.fenetre, self.avant, self.suites, self.glisse = f, f.get_geometry(), 0, False
            return
        g = f.get_geometry()
        if not self.glisse:  # un déplacement, pas un redimensionnement
            if g[2:] != self.avant[2:]:
                self.suites = 0
            elif g[:2] != self.avant[:2]:
                self.suites += 1
            self.glisse = self.suites >= 2
            self.avant = g
        if self.glisse:
            bord = self.bord(x, y)
            if bord is None:
                self.zone = None
                if self.barre and not self.barre.proche(x, y):
                    self.cacher()
            elif not self.zone or self.zone[:2] != bord[:2]:
                self.zone = (*bord[:2], time.monotonic())
            elif time.monotonic() - self.zone[2] >= (ATTENTE_MILIEU if bord[2] else ATTENTE) and \
                    (not self.barre or self.barre_de != self.zone[:2]):
                self.ouvrir(bord[0], bord[1], x, y, bord[2])
            if self.barre:
                self.viser(x, y, bord)

    def relache(self, x, y):
        f, glisse, self.glisse, self.fenetre = self.fenetre, self.glisse, False, None
        bord = self.bord(x, y) if glisse else None
        case, m = (self.barre.sous(x, y), self.barre.ecran) if self.barre else (None, None)
        self.cacher()
        self.zone = None
        if glisse and f:
            if case:
                self.poser(f, m, case[1], case[2])
            elif m or (bord and not bord[2]):  # au bord (au milieu des deux écrans : seulement si la barre est là), ou barre montrée sans case choisie : plein écran
                self.poser(f, bord[0] if bord else m, 0, 0)

    def bord(self, x, y):
        """Le bord de l'écran sous le pointeur : (écran, nom, commun avec un autre écran), ou rien."""
        m = ecran_a(x, y)
        ux, uy, ul, uh = utile(m)
        if y < uy + BORD:
            return m, "haut", False
        for nom, distance, dehors in (("gauche", x - ux, m[0] - 20), ("droite", ux + ul - 1 - x, m[0] + m[2] + 20)):
            if distance < BORD_MILIEU:
                milieu = ecran_a(dehors, y) != m
                if milieu or distance < BORD:
                    return m, nom, milieu
        if y >= uy + uh - BORD:
            return m, "bas", False
        return None

    def ouvrir(self, m, bord, x, y, milieu=False):
        self.cacher()
        d = Gdk.Display.get_default().get_monitor_at_point(m[0] + 1, m[1] + 1)
        ech = 1.3 if d.get_width_mm() and m[2] / d.get_width_mm() > 5 else 1  # (la tablette : plus de points au millimètre)
        cle = (bord in ("gauche", "droite"), ech)
        if cle not in self.barres:
            self.barres[cle] = Barre(*cle)
        self.barre, self.barre_de = self.barres[cle], (m, bord)
        self.barre.montrer(m, bord, x, y, milieu)

    def cacher(self):
        if self.barre:
            self.barre.cacher()
            self.barre = None
        self.cadre.montrer(None)

    def viser(self, x, y, bord):
        """La case sous le pointeur, et le cadre de la place prévue."""
        case, m = self.barre.sous(x, y), self.barre.ecran
        self.barre.viser(case)
        place = rectangle(m, MODELES[case[1]][case[2]]) if case else rectangle(bord[0] if bord else m, (0, 0, 1, 1)) if bord or self.glisse else None
        if place != self.cadre.place:
            self.cadre.montrer(place)
            self.barre.get_window().raise_()

    # --- les fenêtres
    def ordinaire(self, f):
        return f.get_window_type() in (Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG, Wnck.WindowType.UTILITY) and \
            not f.is_fullscreen() and (not SEULEMENT or (f.get_name() or "").startswith(SEULEMENT))

    def autres(self, placees):
        ici = self.bureau.get_active_workspace()
        l = [f for f in reversed(self.bureau.get_windows_stacked())
             if f.get_window_type() == Wnck.WindowType.NORMAL and not f.is_skip_tasklist() and f.get_xid() not in placees
             and (ici is None or f.is_visible_on_workspace(ici) or f.is_minimized()) and self.ordinaire(f)]
        return l[:20]

    def heure(self):
        return GdkX11.x11_get_server_time(self.racine)

    def placer(self, f, m, case):
        xid, but = f.get_xid(), rectangle(m, case)
        masque = Wnck.WindowMoveResizeMask.X | Wnck.WindowMoveResizeMask.Y | Wnck.WindowMoveResizeMask.WIDTH | Wnck.WindowMoveResizeMask.HEIGHT
        if f.is_minimized():
            f.unminimize(self.heure())
        f.unmaximize()
        f.activate(self.heure())

        def regler(x, y, l, h):
            w = Wnck.Window.get(xid)
            if w:
                w.set_geometry(Wnck.WindowGravity.STATIC, masque, x, y, l, h)
            return w

        def corriger():  # ce que le cadre a décalé
            w = Wnck.Window.get(xid)
            if w:
                g = w.get_geometry()
                d = [b - a for a, b in zip(g, but)]
                if any(d) and max(map(abs, d)) < 120:
                    regler(*[b + e for b, e in zip(self.demande, d)])
            return False

        def premier():
            self.demande = but
            w = regler(*but)
            if w and case == (0, 0, 1, 1):
                GLib.timeout_add(80, lambda: (w.maximize(), False)[1])
            else:
                GLib.timeout_add(160, corriger)
            return False
        GLib.timeout_add(80, premier)

    def poser(self, f, m, modele, numero):
        self.placer(f, m, MODELES[modele][numero])
        vides = [i for i in range(len(MODELES[modele])) if i != numero]
        GLib.timeout_add(320, lambda: (self.proposer(m, modele, vides, {f.get_xid()}), False)[1])

    def proposer(self, m, modele, vides, placees):
        self.fermer_complement()
        if vides and self.autres(placees):
            self.complement = Complement(self, m, modele, vides, placees)

    def completer(self, m, modele, vides, placees, f):
        self.fermer_complement()
        if f:
            self.placer(f, m, MODELES[modele][vides[0]])
            placees = placees | {f.get_xid()}
        GLib.timeout_add(320, lambda: (self.proposer(m, modele, vides[1:], placees), False)[1])

    def fermer_complement(self):
        if self.complement:
            self.complement.destroy()
            self.complement = None

    # --- le clavier
    def choisir(self):
        f = self.bureau.get_active_window()
        if self.au_clic or self.complement:
            self.au_clic = None
            self.cacher()
            self.fermer_complement()
        elif f and self.ordinaire(f):
            x, y, l, h = f.get_geometry()
            self.au_clic = f
            m = ecran_a(x + l // 2, y + h // 2)
            self.ouvrir(m, "haut", m[0] + m[2] // 2, m[1])
        return True


def main():
    ordre = sys.argv[1] if len(sys.argv) > 1 else ""
    f = open(VERROU, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        seul = True
    except OSError:
        seul = False
    if ordre in ("choisir", "stop"):
        if not seul:
            f.seek(0)
            os.kill(int(f.read()), signal.SIGUSR1 if ordre == "choisir" else signal.SIGTERM)
        return
    if not seul:
        print("déjà lancé")
        return
    f.truncate(0)
    f.write(str(os.getpid()))
    f.flush()
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    Appli()
    Gtk.main()


if __name__ == "__main__":
    main()
