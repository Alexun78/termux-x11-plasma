// Place les fenêtres de KWin (une par écran) sur les moniteurs de Termux:X11, sans cadre, et suit le branchement du LG.
#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/extensions/Xrandr.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static Display *d; static Window racine;
static int rien(Display *x, XErrorEvent *e) { (void)x; (void)e; return 0; }
static int de_kwin(Window w) {
    Atom t; int f; unsigned long n = 0, r; unsigned char *p = NULL; int ok = 0;
    if (XGetWindowProperty(d, w, XInternAtom(d, "_NET_WM_PID", False), 0, 1, False, XA_CARDINAL, &t, &f, &n, &r, &p) == Success && p && n) {
        char c[64], nom[32] = ""; snprintf(c, 64, "/proc/%ld/comm", *(long *)p); FILE *h = fopen(c, "r");
        if (h) { if (fgets(nom, 32, h)) ok = !strncmp(nom, "kwin_wayland", 12); fclose(h); }
    }
    if (p) XFree(p);
    return ok;
}
static void cherche(Window w, int prof, Window *v, int *n) {
    Window a, b, *e = NULL; unsigned k = 0;
    if (de_kwin(w) && *n < 8) { XWindowAttributes s; if (XGetWindowAttributes(d, w, &s) && s.class == InputOutput && s.width > 300) v[(*n)++] = w; return; }
    if (prof < 4 && XQueryTree(d, w, &a, &b, &e, &k)) for (unsigned i = 0; i < k; i++) cherche(e[i], prof + 1, v, n);
    if (e) XFree(e);
}
static int croissant(const void *a, const void *b) { Window x = *(Window *)a, y = *(Window *)b; return x < y ? -1 : x > y; }
static int par_x(const void *a, const void *b) { return ((XRRMonitorInfo *)a)->x - ((XRRMonitorInfo *)b)->x; }
int main(void) {
    for (int i = 0; i < 100 && !(d = XOpenDisplay(":0")); i++) usleep(100000);
    if (!d) return 1;
    XSetErrorHandler(rien); racine = DefaultRootWindow(d); int ev, er; XRRQueryExtension(d, &ev, &er);
    XRRSelectInput(d, racine, RRScreenChangeNotifyMask | RROutputChangeNotifyMask); char avant[200] = ""; int vu = 0;
    for (;;) {
        Window v[8]; int n = 0, m = 0; cherche(racine, 0, v, &n); qsort(v, n, sizeof *v, croissant);
        if (!n && vu) return 0;
        if (n) {
            vu = 1; XRRMonitorInfo *q = XRRGetMonitors(d, racine, True, &m); if (q) qsort(q, m, sizeof *q, par_x);
            char ici[200] = ""; for (int i = 0; i < m && i < 4; i++) sprintf(ici + strlen(ici), "%d:%dx%d+%d+%d ", n, q[i].width, q[i].height, q[i].x, q[i].y);
            if (q && strcmp(ici, avant)) {
                strcpy(avant, ici); char ordre[600] = "kscreen-doctor";
                for (int i = 0; i < n; i++) {
                    XSetWindowAttributes s = {.override_redirect = True}; XUnmapWindow(d, v[i]); XSync(d, False);
                    if (i >= m && m) { // moniteur absent : KWin ne sait pas l'éteindre, son écran se superpose au premier (rien ne s'y perd)
                        XMoveResizeWindow(d, v[i], q[0].x, q[0].y, q[0].width, q[0].height);
                        sprintf(ordre + strlen(ordre), " output.X11-%d.position.%d,%d", i, q[0].x, q[0].y); continue;
                    }
                    XReparentWindow(d, v[i], racine, q[i].x, q[i].y); XChangeWindowAttributes(d, v[i], CWOverrideRedirect, &s);
                    XMoveResizeWindow(d, v[i], q[i].x, q[i].y, q[i].width, q[i].height); XMapRaised(d, v[i]);
                    sprintf(ordre + strlen(ordre), " output.X11-%d.enable output.X11-%d.position.%d,%d", i, i, q[i].x, q[i].y);
                }
                XSync(d, False); XSetInputFocus(d, PointerRoot, RevertToPointerRoot, CurrentTime); XSync(d, False);
                fprintf(stderr, "ecrans: %s-> %s\n", ici, ordre);
                char c[900]; snprintf(c, 900, "(i=0; while [ $i -lt 40 ]; do sleep 0.3; for s in $XDG_RUNTIME_DIR/wayland-?; do WAYLAND_DISPLAY=${s##*/} DISPLAY= timeout 5 %s >/dev/null 2>&1 && break 2; done; i=$((i+1)); done; echo \"ecrans: regles ($i)\" >&2) &", ordre); if (system(c)) {}
            }
            if (q) XRRFreeMonitors(q);
        }
        struct pollfd p = {ConnectionNumber(d), POLLIN, 0}; if (!XPending(d)) poll(&p, 1, vu ? 2000 : 150);
        while (XPending(d)) { XEvent e; XNextEvent(d, &e); XRRUpdateConfiguration(&e); }
    }
}
