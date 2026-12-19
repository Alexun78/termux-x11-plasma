// Présente la puce Adreno d'Android (/dev/kgsl-3d0) comme une carte DRM à KWin, Mesa et aux applis Wayland (LD_PRELOAD).
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <stdio.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <xcb/dri3.h>
#include <xcb/xcb.h>
#include <xf86drm.h>
#define KGSL "/dev/kgsl-3d0"
#define DIT(...) do { if (getenv("ADAPTE_TRACE")) fprintf(stderr, "adapte: " __VA_ARGS__); } while (0)
static char vide[1], noeud[] = KGSL, *noeuds[DRM_NODE_MAX] = {vide, vide, noeud};
static drmPlatformBusInfo bus = {"kgsl-3d0"};
static drmPlatformDeviceInfo infos;
static drmDevice carte = {.nodes = noeuds, .available_nodes = 1 << DRM_NODE_RENDER, .bustype = DRM_BUS_PLATFORM, .businfo.platform = &bus, .deviceinfo.platform = &infos};
static int kgsl(int fd) { struct stat a, b; return fstat(fd, &a) == 0 && stat(KGSL, &b) == 0 && S_ISCHR(a.st_mode) && a.st_rdev == b.st_rdev; }
int drmGetDevices2(uint32_t f, drmDevicePtr d[], int n) { (void)f; DIT("drmGetDevices2 %p %d\n", (void *)d, n); if (d && n > 0) d[0] = &carte; return 1; }
int drmGetDevices(drmDevicePtr d[], int n) { return drmGetDevices2(0, d, n); }
int drmGetDevice2(int fd, uint32_t f, drmDevicePtr *d) { (void)f; DIT("drmGetDevice2 fd %d kgsl %d\n", fd, kgsl(fd)); *d = &carte; return 0; }
int drmGetDevice(int fd, drmDevicePtr *d) { return drmGetDevice2(fd, 0, d); }
int drmGetDeviceFromDevId(dev_t id, uint32_t f, drmDevicePtr *d) { (void)id; (void)f; *d = &carte; return 0; }
void drmFreeDevice(drmDevicePtr *d) { if (d) *d = NULL; }
void drmFreeDevices(drmDevicePtr d[], int n) { for (int i = 0; d && i < n; i++) d[i] = NULL; }
int drmDevicesEqual(drmDevicePtr a, drmDevicePtr b) { return a && b; }
char *drmGetDeviceNameFromFd2(int fd) { DIT("drmGetDeviceNameFromFd2 fd %d\n", fd); return strdup(KGSL); }
char *drmGetRenderDeviceNameFromFd(int fd) { (void)fd; return strdup(KGSL); }
int drmGetNodeTypeFromFd(int fd) { (void)fd; return DRM_NODE_RENDER; }
int drmIsKMS(int fd) { (void)fd; return 0; }
int drmGetCap(int fd, uint64_t cap, uint64_t *v) {
    if (kgsl(fd)) {
        if (cap == DRM_CAP_PRIME) { *v = DRM_PRIME_CAP_IMPORT | DRM_PRIME_CAP_EXPORT; return 0; }
        errno = EINVAL;
        return -1;
    }
    int (*vrai)(int, uint64_t, uint64_t *) = dlsym(RTLD_NEXT, "drmGetCap");
    return vrai ? vrai(fd, cap, v) : -1;
}
// Termux:X11 ne donne pas de carte : la voici.
static __thread int ouvert[1];
xcb_dri3_open_reply_t *xcb_dri3_open_reply(xcb_connection_t *c, xcb_dri3_open_cookie_t k, xcb_generic_error_t **e) {
    xcb_discard_reply(c, k.sequence);
    if (e) *e = NULL;
    xcb_dri3_open_reply_t *r = calloc(1, sizeof *r + 16);
    ouvert[0] = open(KGSL, O_RDWR | O_CLOEXEC);
    r->response_type = 1, r->nfd = ouvert[0] >= 0;
    DIT("xcb_dri3_open_reply fd %d\n", ouvert[0]);
    return r;
}
int *xcb_dri3_open_reply_fds(xcb_connection_t *c, xcb_dri3_open_reply_t *r) { (void)c; (void)r; return ouvert; }

// Images : le pilote refuse certains usages d'affichage direct, inutiles ici ; on recommence sans. Les refus sont notés.
#include <gbm.h>
struct gbm_bo *gbm_bo_create(struct gbm_device *g, uint32_t l, uint32_t h, uint32_t f, uint32_t u) {
    static struct gbm_bo *(*vrai)(struct gbm_device *, uint32_t, uint32_t, uint32_t, uint32_t);
    if (!vrai) vrai = dlsym(RTLD_NEXT, "gbm_bo_create");
    struct gbm_bo *b = vrai(g, l, h, f, u);
    if (!b && (u & GBM_BO_USE_SCANOUT)) b = vrai(g, l, h, f, u & ~GBM_BO_USE_SCANOUT);
    if (!b) fprintf(stderr, "adapte: image refusee %ux%u format %.4s usage %x\n", l, h, (char *)&f, u);
    return b;
}
struct gbm_bo *gbm_bo_create_with_modifiers2(struct gbm_device *g, uint32_t l, uint32_t h, uint32_t f, const uint64_t *m, const unsigned n, uint32_t u) {
    static struct gbm_bo *(*vrai)(struct gbm_device *, uint32_t, uint32_t, uint32_t, const uint64_t *, const unsigned, uint32_t);
    if (!vrai) vrai = dlsym(RTLD_NEXT, "gbm_bo_create_with_modifiers2");
    struct gbm_bo *b = vrai(g, l, h, f, m, n, u);
    if (!b && (u & GBM_BO_USE_SCANOUT)) b = vrai(g, l, h, f, m, n, u & ~GBM_BO_USE_SCANOUT);
    if (!b) fprintf(stderr, "adapte: image refusee %ux%u format %.4s usage %x, %u modificateurs dont %llx\n", l, h, (char *)&f, u, n, n ? (unsigned long long)m[0] : 0);
    return b;
}
// ADAPTE_PLANTAGE=1 : où un programme plante, dans son journal.
#include <execinfo.h>
#include <signal.h>
#include <unistd.h>
static void plante(int s) { void *p[48]; int n = backtrace(p, 48); (void)!write(2, "PLANTAGE\n", 9); backtrace_symbols_fd(p, n, 2); signal(s, SIG_DFL); raise(s); }
__attribute__((constructor)) static void debut(void) { if (getenv("ADAPTE_PLANTAGE")) { void *p[2]; backtrace(p, 2); signal(SIGSEGV, plante); signal(SIGABRT, plante); } }
// Sans RealtimeKit, une bibliothèque met la limite « temps réel » du programme à 0 µs : le noyau le tue (SIGKILL) sans un mot.
#include <sys/resource.h>
int prlimit(pid_t p, __rlimit_resource_t r, const struct rlimit *n, struct rlimit *a) {
    static int (*vrai)(pid_t, __rlimit_resource_t, const struct rlimit *, struct rlimit *);
    if (!vrai) vrai = dlsym(RTLD_NEXT, "prlimit");
    return vrai(p, r, r == RLIMIT_RTTIME ? NULL : n, a);
}
int prlimit64(pid_t p, __rlimit_resource_t r, const struct rlimit64 *n, struct rlimit64 *a) { return prlimit(p, r, (const struct rlimit *)n, (struct rlimit *)a); }
int setrlimit(__rlimit_resource_t r, const struct rlimit *n) { return r == RLIMIT_RTTIME ? 0 : prlimit(0, r, n, NULL); }
int setrlimit64(__rlimit_resource_t r, const struct rlimit64 *n) { return r == RLIMIT_RTTIME ? 0 : prlimit(0, r, (const struct rlimit *)n, NULL); }
// KWin imbriqué dans X11 est fixé à 60 Hz. ADAPTE_HZ="120000,60000" : la cadence de chaque écran, dans l'ordre où KWin les crée.
#include <stdlib.h>
void _ZN4KWin10RenderLoop14setRefreshRateEi(void *boucle, int hz) {
    static void (*vrai)(void *, int); static const char *l; static int lu;
    if (!vrai) vrai = dlsym(RTLD_NEXT, "_ZN4KWin10RenderLoop14setRefreshRateEi");
    if (!lu) { lu = 1; l = getenv("ADAPTE_HZ"); }
    if (l && *l) { char *f; int v = strtol(l, &f, 10); if (v >= 30000 && v <= 240000) hz = v; if (*f == ',') l = f + 1; }
    vrai(boucle, hz);
}
// kgsl ne protège pas une image partagée tant que la puce la dessine. On attend donc la fin du dessin avant de la montrer.
// ADAPTE_ATTENTE=0 : sans attendre. ADAPTE_COMPTE=1 : toutes les 300 images, combien n'étaient pas finies et combien de temps il a fallu.
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <time.h>
#include <xcb/present.h>
static void fini(const char *qui) {
    static __eglMustCastToProperFunctionPointerType (*proc)(const char *); static PFNEGLCREATESYNCKHRPROC cree; static PFNEGLCLIENTWAITSYNCKHRPROC attend; static PFNEGLDESTROYSYNCKHRPROC ote; static EGLDisplay (*ecran)(void);
    static int lu, attendre = 1, compte; static __thread int n, tard; static __thread double somme, pire;
    if (!lu) {
        char *v = getenv("ADAPTE_ATTENTE"); attendre = !v || *v != '0'; v = getenv("ADAPTE_COMPTE"); compte = v && *v == '1';
        proc = dlsym(RTLD_NEXT, "eglGetProcAddress"); ecran = dlsym(RTLD_NEXT, "eglGetCurrentDisplay");
        if (proc) cree = (void *)proc("eglCreateSyncKHR"), attend = (void *)proc("eglClientWaitSyncKHR"), ote = (void *)proc("eglDestroySyncKHR");
        lu = 1;
    }
    if ((!attendre && !compte) || !cree || !attend || !ote || !ecran) return;
    EGLDisplay e = ecran(); if (e == EGL_NO_DISPLAY) return;
    EGLSyncKHR s = cree(e, EGL_SYNC_FENCE_KHR, NULL); if (s == EGL_NO_SYNC_KHR) return;
    int pret = attend(e, s, EGL_SYNC_FLUSH_COMMANDS_BIT_KHR, 0) == EGL_CONDITION_SATISFIED_KHR; n++; tard += !pret;
    if (!pret && attendre) {
        struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a); attend(e, s, 0, 100000000); clock_gettime(CLOCK_MONOTONIC, &b);
        double ms = (b.tv_sec - a.tv_sec) * 1e3 + (b.tv_nsec - a.tv_nsec) / 1e6; somme += ms; if (ms > pire) pire = ms;
    }
    ote(e, s);
    if (compte && n == 300) { fprintf(stderr, "adapte: %s %s : %d images sur %d pas finies, attente moyenne %.2f ms, pire %.1f ms\n", program_invocation_short_name, qui, tard, n, tard ? somme / tard : 0, pire); n = tard = 0; somme = pire = 0; }
}
xcb_void_cookie_t xcb_present_pixmap(xcb_connection_t *c, xcb_window_t w, xcb_pixmap_t p, uint32_t serial, xcb_xfixes_region_t valid, xcb_xfixes_region_t update, int16_t x, int16_t y, xcb_randr_crtc_t crtc, xcb_sync_fence_t wf, xcb_sync_fence_t idle, uint32_t opt, uint64_t msc, uint64_t div, uint64_t rem, uint32_t nn, const xcb_present_notify_t *notes) {
    static __typeof__(xcb_present_pixmap) *vrai; if (!vrai) vrai = dlsym(RTLD_NEXT, "xcb_present_pixmap");
    if (wf == XCB_NONE) fini("ecran");
    return vrai(c, w, p, serial, valid, update, x, y, crtc, wf, idle, opt, msc, div, rem, nn, notes);
}
EGLBoolean eglSwapBuffers(EGLDisplay d, EGLSurface s) { static EGLBoolean (*vrai)(EGLDisplay, EGLSurface); if (!vrai) vrai = dlsym(RTLD_NEXT, "eglSwapBuffers"); fini("fenetre"); return vrai(d, s); }
static PFNEGLSWAPBUFFERSWITHDAMAGEKHRPROC degatsK, degatsE;
static EGLBoolean echangeK(EGLDisplay d, EGLSurface s, const EGLint *r, EGLint n) { fini("fenetre"); return degatsK(d, s, r, n); }
static EGLBoolean echangeE(EGLDisplay d, EGLSurface s, const EGLint *r, EGLint n) { fini("fenetre"); return degatsE(d, s, r, n); }
__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *nom) {
    static __eglMustCastToProperFunctionPointerType (*vrai)(const char *); if (!vrai) vrai = dlsym(RTLD_NEXT, "eglGetProcAddress");
    __eglMustCastToProperFunctionPointerType f = vrai(nom);
    if (f && !strcmp(nom, "eglSwapBuffers")) return (void *)eglSwapBuffers;
    if (f && !strcmp(nom, "eglSwapBuffersWithDamageKHR")) { degatsK = (void *)f; return (void *)echangeK; }
    if (f && !strcmp(nom, "eglSwapBuffersWithDamageEXT")) { degatsE = (void *)f; return (void *)echangeE; }
    return f;
}
// Molette : KWin imbriqué dans X11 annonce 1200 par cran (120 x 10) au lieu de 10, les applis font un bond. ADAPTE_MOLETTE=0 : sans corriger.
#include <stdbool.h>
#define SIGNAL_MOLETTE _ZN4KWin11InputDevice18pointerAxisChangedENS_11PointerAxisEdiNS_17PointerAxisSourceEbbNSt6chrono8durationIlSt5ratioILl1ELl1000000EEEEPS0_
#define NOM_(x) #x
#define NOM(x) NOM_(x)
void SIGNAL_MOLETTE(void *moi, int axe, double pas, int v120, int source, bool inverse, bool naturel, long quand, void *appareil) {
    static void (*vrai)(void *, int, double, int, int, bool, bool, long, void *); static int corrige = -1;
    if (!vrai) vrai = dlsym(RTLD_NEXT, NOM(SIGNAL_MOLETTE));
    if (corrige < 0) { const char *e = getenv("ADAPTE_MOLETTE"); corrige = !e || *e != '0'; }
    if (corrige && v120 && pas == v120 * 10.0) pas = v120 / 12.0;
    vrai(moi, axe, pas, v120, source, inverse, naturel, quand, appareil);
}
