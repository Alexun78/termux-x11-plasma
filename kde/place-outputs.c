// Puts KWin's windows (one per output) on the monitors of Termux:X11, without frames, and follows the external monitor being plugged in or out.
#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/extensions/Xrandr.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static Display *d; static Window root;
static int ignore_error(Display *x, XErrorEvent *e) { (void)x; (void)e; return 0; }
static int is_kwin(Window w) {
    Atom t; int f; unsigned long n = 0, r; unsigned char *p = NULL; int ok = 0;
    if (XGetWindowProperty(d, w, XInternAtom(d, "_NET_WM_PID", False), 0, 1, False, XA_CARDINAL, &t, &f, &n, &r, &p) == Success && p && n) {
        char c[64], name[32] = ""; snprintf(c, 64, "/proc/%ld/comm", *(long *)p); FILE *h = fopen(c, "r");
        if (h) { if (fgets(name, 32, h)) ok = !strncmp(name, "kwin_wayland", 12); fclose(h); }
    }
    if (p) XFree(p);
    return ok;
}
static void find_windows(Window w, int depth, Window *v, int *n) {
    Window a, b, *e = NULL; unsigned k = 0;
    if (is_kwin(w) && *n < 8) { XWindowAttributes s; if (XGetWindowAttributes(d, w, &s) && s.class == InputOutput && s.width > 300) v[(*n)++] = w; return; }
    if (depth < 4 && XQueryTree(d, w, &a, &b, &e, &k)) for (unsigned i = 0; i < k; i++) find_windows(e[i], depth + 1, v, n);
    if (e) XFree(e);
}
static int by_id(const void *a, const void *b) { Window x = *(Window *)a, y = *(Window *)b; return x < y ? -1 : x > y; }
static int by_x(const void *a, const void *b) { return ((XRRMonitorInfo *)a)->x - ((XRRMonitorInfo *)b)->x; }
int main(void) {
    for (int i = 0; i < 100 && !(d = XOpenDisplay(":0")); i++) usleep(100000);
    if (!d) return 1;
    XSetErrorHandler(ignore_error); root = DefaultRootWindow(d); int ev, er; XRRQueryExtension(d, &ev, &er);
    XRRSelectInput(d, root, RRScreenChangeNotifyMask | RROutputChangeNotifyMask); char before[200] = ""; int seen = 0;
    for (;;) {
        Window v[8]; int n = 0, m = 0; find_windows(root, 0, v, &n); qsort(v, n, sizeof *v, by_id);
        if (!n && seen) return 0;
        if (n) {
            seen = 1; XRRMonitorInfo *q = XRRGetMonitors(d, root, True, &m); if (q) qsort(q, m, sizeof *q, by_x);
            char now[200] = ""; for (int i = 0; i < m && i < 4; i++) sprintf(now + strlen(now), "%d:%dx%d+%d+%d ", n, q[i].width, q[i].height, q[i].x, q[i].y);
            if (q && strcmp(now, before)) {
                strcpy(before, now); char command[600] = "kscreen-doctor";
                for (int i = 0; i < n; i++) {
                    XSetWindowAttributes s = {.override_redirect = True}; XUnmapWindow(d, v[i]); XSync(d, False);
                    if (i >= m && m) { // missing monitor: KWin cannot turn this output off, so it overlaps the first one (nothing gets lost there)
                        XMoveResizeWindow(d, v[i], q[0].x, q[0].y, q[0].width, q[0].height);
                        sprintf(command + strlen(command), " output.X11-%d.position.%d,%d", i, q[0].x, q[0].y); continue;
                    }
                    XReparentWindow(d, v[i], root, q[i].x, q[i].y); XChangeWindowAttributes(d, v[i], CWOverrideRedirect, &s);
                    XMoveResizeWindow(d, v[i], q[i].x, q[i].y, q[i].width, q[i].height); XMapRaised(d, v[i]);
                    sprintf(command + strlen(command), " output.X11-%d.enable output.X11-%d.position.%d,%d", i, i, q[i].x, q[i].y);
                }
                XSync(d, False); XSetInputFocus(d, PointerRoot, RevertToPointerRoot, CurrentTime); XSync(d, False);
                fprintf(stderr, "outputs: %s-> %s\n", now, command);
                char c[900]; snprintf(c, 900, "(i=0; while [ $i -lt 40 ]; do sleep 0.3; for s in $XDG_RUNTIME_DIR/wayland-?; do WAYLAND_DISPLAY=${s##*/} DISPLAY= timeout 5 %s >/dev/null 2>&1 && break 2; done; i=$((i+1)); done; echo \"outputs: set ($i)\" >&2) &", command); if (system(c)) {}
            }
            if (q) XRRFreeMonitors(q);
        }
        struct pollfd p = {ConnectionNumber(d), POLLIN, 0}; if (!XPending(d)) poll(&p, 1, seen ? 2000 : 150);
        while (XPending(d)) { XEvent e; XNextEvent(d, &e); XRRUpdateConfiguration(&e); }
    }
}
