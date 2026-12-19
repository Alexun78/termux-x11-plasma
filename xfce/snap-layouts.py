#!/usr/bin/env python3
"""Windows 11 style snap layouts for XFCE (X11).

- Drag a window to any edge of a screen: a bar of layouts appears next to the pointer and a frame shows where the window
  will go. Dropping it on a cell puts it there, dropping it elsewhere (edge, or beside the cells) makes it full screen on
  the pointer's screen. The other windows are then offered to fill the empty cells.
- `snap-layouts.py choose` (shortcut Super+Z): the same bar, with clicks, for the active window.
- `snap-layouts.py stop`: stops the program.
The xfwm4 setting "tile_on_move" must be off (this program takes care of the edges).
"""
import os, signal, sys, fcntl, time
import gi
for n, v in (("Gtk", "3.0"), ("Gdk", "3.0"), ("GdkX11", "3.0"), ("Wnck", "3.0")):
    gi.require_version(n, v)
from gi.repository import Gdk, GdkX11, GLib, Gtk, Pango, Wnck

LOCK = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "snap-layouts.pid")
ONLY = os.environ.get("SNAP_LAYOUTS_ONLY")  # tests: only windows whose title starts like this
T = 1 / 3
LAYOUTS = [
    [(0, 0, 1, 1)],
    [(0, 0, .5, 1), (.5, 0, .5, 1)],
    [(0, 0, 2 * T, 1), (2 * T, 0, T, 1)],
    [(0, 0, T, 1), (T, 0, T, 1), (2 * T, 0, T, 1)],
    [(0, 0, .5, .5), (.5, 0, .5, .5), (0, .5, .5, .5), (.5, .5, .5, .5)],
]
WIDTH, HEIGHT, MARGIN, GAP = 124, 76, 12, 4
EDGE, INSET, THICK = 30, 46, 7      # width of an edge's area, distance from the bar to the edge, thickness of the frame
DWELL = .06                       # before the bar
# At the edge shared by two screens the pointer does not stop: a wider area, and a pause, so one can cross without the bar.
SHARED_EDGE, SHARED_INSET, SHARED_DWELL = 90, 104, .14
CSS = b"""
.snap-bg { background-color: #202028; border: 1px solid #55555f; }
.snap-cell { background-color: #4a4a55; border-radius: 4px; }
.snap-hover, .snap-frame { background-color: #1793d1; }
.snap-title { color: #ffffff; font-weight: bold; }
.snap-bg button { background-image: none; background-color: #33333d; color: #ffffff; border: none; padding: 8px; }
.snap-bg button:hover { background-color: #1793d1; }
"""


def monitor_at(x, y):
    g = Gdk.Display.get_default().get_monitor_at_point(x, y).get_geometry()
    return g.x, g.y, g.width, g.height


def usable(m):
    """Monitor `m` without the panels on it."""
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


def cell_rect(m, cell):
    x, y, l, h = usable(m)
    g, hz = x + round(cell[0] * l), y + round(cell[1] * h)
    return g, hz, x + round((cell[0] + cell[2]) * l) - g, y + round((cell[1] + cell[3]) * h) - hz


def bar_shape(vertical, scale):
    """Size of the bar, and its cells: (x, y, w, h), layout, number."""
    a, b = round(WIDTH * scale), round(HEIGHT * scale)
    n, cells = len(LAYOUTS), []
    for i, layout in enumerate(LAYOUTS):
        ox, oy = (MARGIN, MARGIN + i * (b + MARGIN)) if vertical else (MARGIN + i * (a + MARGIN), MARGIN)
        for j, (cx, cy, cl, ch) in enumerate(layout):
            x, y = round(cx * a), round(cy * b)
            cells.append(((ox + x, oy + y, round((cx + cl) * a) - x, round((cy + ch) * b) - y), i, j))
    return (a + 2 * MARGIN, MARGIN + n * (b + MARGIN)) if vertical else (MARGIN + n * (a + MARGIN), b + 2 * MARGIN), cells


class Bar(Gtk.Window):
    def __init__(self, vertical, scale):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.hover, self.monitor, self.pos = None, None, (0, 0)
        fixed = Gtk.Fixed()
        self.add(fixed)
        self.get_style_context().add_class("snap-bg")
        (self.l, self.h), cells = bar_shape(vertical, scale)
        self.set_default_size(self.l, self.h)
        self.cells = []
        for (x, y, l, h), i, j in cells:
            b = Gtk.EventBox()
            b.set_size_request(l - GAP, h - GAP)
            b.get_style_context().add_class("snap-cell")
            fixed.put(b, x, y)
            self.cells.append(((x, y, l, h), i, j, b))
        fixed.show_all()

    def reveal(self, m, edge, x, y, shared=False):
        """Near the pointer, away from the edge, entirely on the screen."""
        ux, uy, ul, uh = usable(m)
        if edge in ("left", "right"):
            inset = SHARED_INSET if shared else INSET
            px = ux + inset if edge == "left" else ux + ul - inset - self.l
            py = y - self.h // 2
        else:
            px = x - self.l // 2
            py = uy + INSET if edge == "top" else uy + uh - INSET - self.h
        self.pos = (max(ux + 4, min(px, ux + ul - self.l - 4)), max(uy + 4, min(py, uy + uh - self.h - 4)))
        self.monitor = m
        self.move(*self.pos)
        self.show()
        self.get_window().raise_()
        if ONLY:
            print("BAR", edge, *self.pos, flush=True)

    def conceal(self):
        self.aim(None)
        self.monitor = None
        self.hide()

    def aim(self, cell):
        if cell is self.hover:
            return
        if self.hover:
            self.hover[3].get_style_context().remove_class("snap-hover")
        self.hover = cell
        if cell:
            cell[3].get_style_context().add_class("snap-hover")

    def under(self, x, y):
        x, y = x - self.pos[0], y - self.pos[1]
        return next((c for c in self.cells if c[0][0] <= x < c[0][0] + c[0][2] and c[0][1] <= y < c[0][1] + c[0][3]), None)

    def near(self, x, y):
        return -60 <= x - self.pos[0] < self.l + 60 and -60 <= y - self.pos[1] < self.h + 60


class Frame:
    """Where the window will go, shown by four lines (without a compositor, a window cannot be transparent)."""
    def __init__(self):
        self.lines, self.spot = [], None
        for _ in range(4):
            w = Gtk.Window(type=Gtk.WindowType.POPUP)
            w.get_style_context().add_class("snap-frame")
            w.set_size_request(1, 1)
            self.lines.append(w)

    def reveal(self, spot):
        if spot == self.spot:
            return
        self.spot = spot
        if spot is None:
            for w in self.lines:
                w.hide()
            return
        x, y, l, h = spot
        for w, (a, b, c, d) in zip(self.lines, ((x, y, l, THICK), (x, y + h - THICK, l, THICK), (x, y, THICK, h), (x + l - THICK, y, THICK, h))):
            w.move(a, b)
            w.resize(c, d)
            w.show()


class Assist(Gtk.Window):
    """The other windows, offered in an empty cell."""
    def __init__(self, app, m, layout, empty, placed):
        super().__init__(type=Gtk.WindowType.POPUP)
        x, y, l, h = cell_rect(m, LAYOUTS[layout][empty[0]])
        pl, ph = min(l - 2 * MARGIN, 460), min(h - 2 * MARGIN, 130 + 52 * len(app.others(placed)))
        self.area = (x + (l - pl) // 2, y + (h - ph) // 2, pl, ph)  # (in the middle of the empty cell)
        self.get_style_context().add_class("snap-bg")
        x, y, l, h = self.area
        self.set_size_request(l, h)
        self.move(x, y)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=14)
        title = Gtk.Label(label="What goes here?")
        title.get_style_context().add_class("snap-title")
        box.pack_start(title, False, False, 4)
        items = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for f in app.others(placed):
            b = Gtk.Button()
            row = Gtk.Box(spacing=10)
            row.pack_start(Gtk.Image.new_from_pixbuf(f.get_icon()), False, False, 0)
            name = Gtk.Label(label=f.get_name(), xalign=0, ellipsize=Pango.EllipsizeMode.END)
            row.pack_start(name, True, True, 0)
            b.add(row)
            b.connect("clicked", lambda _b, f=f: app.fill(m, layout, empty, placed, f))
            items.pack_start(b, False, False, 0)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        scroll.add(items)
        box.pack_start(scroll, True, True, 0)
        leave = Gtk.Button(label="Leave empty")
        leave.connect("clicked", lambda _b: app.fill(m, layout, empty, placed, None))
        box.pack_start(leave, False, False, 0)
        self.add(box)
        self.show_all()

    def contains(self, x, y):
        return self.area[0] <= x < self.area[0] + self.area[2] and self.area[1] <= y < self.area[1] + self.area[3]


class App:
    def __init__(self):
        style = Gtk.CssProvider()
        style.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), style, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.desktop = Wnck.Screen.get_default()
        self.desktop.force_update()
        self.root = Gdk.get_default_root_window()
        self.pointer = Gdk.Display.get_default().get_default_seat().get_pointer()
        self.bars, self.bar = {}, None  # the visible bar, or nothing
        self.frame = Frame()
        self.area = None  # the edge where the pointer is: (monitor, name, since when)
        self.assist = None
        self.pressed = self.dragging = False
        self.window = self.before = None
        self.moves = 0
        self.click_window = None  # the window, when the bar was opened from the keyboard
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.choose)
        GLib.timeout_add(150, self.poll)

    # --- the mouse
    def poll(self):
        _w, x, y, mask = self.root.get_device_position(self.pointer)
        button = bool(mask & Gdk.ModifierType.BUTTON1_MASK)
        if button and not self.pressed:
            self.press(x, y)
        elif button:
            self.motion(x, y)
        elif self.pressed:
            self.release(x, y)
        elif self.click_window and self.bar:
            self.aim(x, y, None)
        self.pressed = button
        GLib.timeout_add(35 if button or self.click_window else 150, self.poll)
        return False

    def press(self, x, y):
        if self.click_window:
            cell, f, m = self.bar.under(x, y), self.click_window, self.bar.monitor
            self.click_window = None
            self.conceal()
            if cell:
                self.snap(f, m, cell[1], cell[2])
            self.window = None
            return
        if self.assist:
            if not self.assist.contains(x, y):
                self.close_assist()
            self.window = None
            return
        self.window, self.before, self.moves, self.dragging = None, None, 0, False
        self.find()

    def find(self):
        f = self.desktop.get_active_window()
        if f and self.ordinary(f):
            self.window, self.before = f, f.get_geometry()

    def motion(self, x, y):
        f = self.desktop.get_active_window()
        if self.assist or not f or not self.ordinary(f):
            return
        if f is not self.window:  # (the click just made it active)
            self.window, self.before, self.moves, self.dragging = f, f.get_geometry(), 0, False
            return
        g = f.get_geometry()
        if not self.dragging:  # a move, not a resize
            if g[2:] != self.before[2:]:
                self.moves = 0
            elif g[:2] != self.before[:2]:
                self.moves += 1
            self.dragging = self.moves >= 2
            self.before = g
        if self.dragging:
            edge = self.edge(x, y)
            if edge is None:
                self.area = None
                if self.bar and not self.bar.near(x, y):
                    self.conceal()
            elif not self.area or self.area[:2] != edge[:2]:
                self.area = (*edge[:2], time.monotonic())
            elif time.monotonic() - self.area[2] >= (SHARED_DWELL if edge[2] else DWELL) and \
                    (not self.bar or self.bar_for != self.area[:2]):
                self.open_bar(edge[0], edge[1], x, y, edge[2])
            if self.bar:
                self.aim(x, y, edge)

    def release(self, x, y):
        f, dragging, self.dragging, self.window = self.window, self.dragging, False, None
        edge = self.edge(x, y) if dragging else None
        cell, m = (self.bar.under(x, y), self.bar.monitor) if self.bar else (None, None)
        self.conceal()
        self.area = None
        if dragging and f:
            if cell:
                self.snap(f, m, cell[1], cell[2])
            elif m or (edge and not edge[2]):  # at an edge (between the two screens: only if the bar is there), or bar visible without a chosen cell: full screen
                self.snap(f, edge[0] if edge else m, 0, 0)

    def edge(self, x, y):
        """The screen edge under the pointer: (monitor, name, shared with another monitor), or nothing."""
        m = monitor_at(x, y)
        ux, uy, ul, uh = usable(m)
        if y < uy + EDGE:
            return m, "top", False
        for name, distance, outside in (("left", x - ux, m[0] - 20), ("right", ux + ul - 1 - x, m[0] + m[2] + 20)):
            if distance < SHARED_EDGE:
                shared = monitor_at(outside, y) != m
                if shared or distance < EDGE:
                    return m, name, shared
        if y >= uy + uh - EDGE:
            return m, "bottom", False
        return None

    def open_bar(self, m, edge, x, y, shared=False):
        self.conceal()
        d = Gdk.Display.get_default().get_monitor_at_point(m[0] + 1, m[1] + 1)
        scale = 1.3 if d.get_width_mm() and m[2] / d.get_width_mm() > 5 else 1  # (the tablet: more pixels per millimetre)
        key = (edge in ("left", "right"), scale)
        if key not in self.bars:
            self.bars[key] = Bar(*key)
        self.bar, self.bar_for = self.bars[key], (m, edge)
        self.bar.reveal(m, edge, x, y, shared)

    def conceal(self):
        if self.bar:
            self.bar.conceal()
            self.bar = None
        self.frame.reveal(None)

    def aim(self, x, y, edge):
        """The cell under the pointer, and the frame showing the target."""
        cell, m = self.bar.under(x, y), self.bar.monitor
        self.bar.aim(cell)
        spot = cell_rect(m, LAYOUTS[cell[1]][cell[2]]) if cell else cell_rect(edge[0] if edge else m, (0, 0, 1, 1)) if edge or self.dragging else None
        if spot != self.frame.spot:
            self.frame.reveal(spot)
            self.bar.get_window().raise_()

    # --- the windows
    def ordinary(self, f):
        return f.get_window_type() in (Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG, Wnck.WindowType.UTILITY) and \
            not f.is_fullscreen() and (not ONLY or (f.get_name() or "").startswith(ONLY))

    def others(self, placed):
        here = self.desktop.get_active_workspace()
        l = [f for f in reversed(self.desktop.get_windows_stacked())
             if f.get_window_type() == Wnck.WindowType.NORMAL and not f.is_skip_tasklist() and f.get_xid() not in placed
             and (here is None or f.is_visible_on_workspace(here) or f.is_minimized()) and self.ordinary(f)]
        return l[:20]

    def now(self):
        return GdkX11.x11_get_server_time(self.root)

    def place(self, f, m, cell):
        xid, goal = f.get_xid(), cell_rect(m, cell)
        mask = Wnck.WindowMoveResizeMask.X | Wnck.WindowMoveResizeMask.Y | Wnck.WindowMoveResizeMask.WIDTH | Wnck.WindowMoveResizeMask.HEIGHT
        if f.is_minimized():
            f.unminimize(self.now())
        f.unmaximize()
        f.activate(self.now())

        def resize_to(x, y, l, h):
            w = Wnck.Window.get(xid)
            if w:
                w.set_geometry(Wnck.WindowGravity.STATIC, mask, x, y, l, h)
            return w

        def correct():  # what the window frame shifted
            w = Wnck.Window.get(xid)
            if w:
                g = w.get_geometry()
                d = [b - a for a, b in zip(g, goal)]
                if any(d) and max(map(abs, d)) < 120:
                    resize_to(*[b + e for b, e in zip(self.asked, d)])
            return False

        def first():
            self.asked = goal
            w = resize_to(*goal)
            if w and cell == (0, 0, 1, 1):
                GLib.timeout_add(80, lambda: (w.maximize(), False)[1])
            else:
                GLib.timeout_add(160, correct)
            return False
        GLib.timeout_add(80, first)

    def snap(self, f, m, layout, number):
        self.place(f, m, LAYOUTS[layout][number])
        empty = [i for i in range(len(LAYOUTS[layout])) if i != number]
        GLib.timeout_add(320, lambda: (self.offer(m, layout, empty, {f.get_xid()}), False)[1])

    def offer(self, m, layout, empty, placed):
        self.close_assist()
        if empty and self.others(placed):
            self.assist = Assist(self, m, layout, empty, placed)

    def fill(self, m, layout, empty, placed, f):
        self.close_assist()
        if f:
            self.place(f, m, LAYOUTS[layout][empty[0]])
            placed = placed | {f.get_xid()}
        GLib.timeout_add(320, lambda: (self.offer(m, layout, empty[1:], placed), False)[1])

    def close_assist(self):
        if self.assist:
            self.assist.destroy()
            self.assist = None

    # --- the keyboard
    def choose(self):
        f = self.desktop.get_active_window()
        if self.click_window or self.assist:
            self.click_window = None
            self.conceal()
            self.close_assist()
        elif f and self.ordinary(f):
            x, y, l, h = f.get_geometry()
            self.click_window = f
            m = monitor_at(x + l // 2, y + h // 2)
            self.open_bar(m, "top", m[0] + m[2] // 2, m[1])
        return True


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    f = open(LOCK, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        alone = True
    except OSError:
        alone = False
    if command in ("choose", "stop"):
        if not alone:
            f.seek(0)
            os.kill(int(f.read()), signal.SIGUSR1 if command == "choose" else signal.SIGTERM)
        return
    if not alone:
        print("already running")
        return
    f.truncate(0)
    f.write(str(os.getpid()))
    f.flush()
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    App()
    Gtk.main()


if __name__ == "__main__":
    main()
