// Shows Android's Adreno GPU (/dev/kgsl-3d0) as a DRM device to KWin, Mesa and Wayland applications (LD_PRELOAD).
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
#define TRACE(...) do { if (getenv("SHIM_TRACE")) fprintf(stderr, "kgsl-shim: " __VA_ARGS__); } while (0)
static char empty[1], node[] = KGSL, *nodes[DRM_NODE_MAX] = {empty, empty, node};
static drmPlatformBusInfo bus = {"kgsl-3d0"};
static drmPlatformDeviceInfo info;
static drmDevice card = {.nodes = nodes, .available_nodes = 1 << DRM_NODE_RENDER, .bustype = DRM_BUS_PLATFORM, .businfo.platform = &bus, .deviceinfo.platform = &info};
static int kgsl(int fd) { struct stat a, b; return fstat(fd, &a) == 0 && stat(KGSL, &b) == 0 && S_ISCHR(a.st_mode) && a.st_rdev == b.st_rdev; }
int drmGetDevices2(uint32_t f, drmDevicePtr d[], int n) { (void)f; TRACE("drmGetDevices2 %p %d\n", (void *)d, n); if (d && n > 0) d[0] = &card; return 1; }
int drmGetDevices(drmDevicePtr d[], int n) { return drmGetDevices2(0, d, n); }
int drmGetDevice2(int fd, uint32_t f, drmDevicePtr *d) { (void)f; TRACE("drmGetDevice2 fd %d kgsl %d\n", fd, kgsl(fd)); *d = &card; return 0; }
int drmGetDevice(int fd, drmDevicePtr *d) { return drmGetDevice2(fd, 0, d); }
int drmGetDeviceFromDevId(dev_t id, uint32_t f, drmDevicePtr *d) { (void)id; (void)f; *d = &card; return 0; }
void drmFreeDevice(drmDevicePtr *d) { if (d) *d = NULL; }
void drmFreeDevices(drmDevicePtr d[], int n) { for (int i = 0; d && i < n; i++) d[i] = NULL; }
int drmDevicesEqual(drmDevicePtr a, drmDevicePtr b) { return a && b; }
char *drmGetDeviceNameFromFd2(int fd) { TRACE("drmGetDeviceNameFromFd2 fd %d\n", fd); return strdup(KGSL); }
char *drmGetRenderDeviceNameFromFd(int fd) { (void)fd; return strdup(KGSL); }
int drmGetNodeTypeFromFd(int fd) { (void)fd; return DRM_NODE_RENDER; }
int drmIsKMS(int fd) { (void)fd; return 0; }
int drmGetCap(int fd, uint64_t cap, uint64_t *v) {
    if (kgsl(fd)) {
        if (cap == DRM_CAP_PRIME) { *v = DRM_PRIME_CAP_IMPORT | DRM_PRIME_CAP_EXPORT; return 0; }
        errno = EINVAL;
        return -1;
    }
    int (*real)(int, uint64_t, uint64_t *) = dlsym(RTLD_NEXT, "drmGetCap");
    return real ? real(fd, cap, v) : -1;
}
// Termux:X11 gives no device through DRI3: here it is.
static __thread int opened[1];
xcb_dri3_open_reply_t *xcb_dri3_open_reply(xcb_connection_t *c, xcb_dri3_open_cookie_t k, xcb_generic_error_t **e) {
    xcb_discard_reply(c, k.sequence);
    if (e) *e = NULL;
    xcb_dri3_open_reply_t *r = calloc(1, sizeof *r + 16);
    opened[0] = open(KGSL, O_RDWR | O_CLOEXEC);
    r->response_type = 1, r->nfd = opened[0] >= 0;
    TRACE("xcb_dri3_open_reply fd %d\n", opened[0]);
    return r;
}
int *xcb_dri3_open_reply_fds(xcb_connection_t *c, xcb_dri3_open_reply_t *r) { (void)c; (void)r; return opened; }

// Buffers: the driver refuses some scanout uses, which are useless here, so try again without them. Refusals are logged.
#include <gbm.h>
struct gbm_bo *gbm_bo_create(struct gbm_device *g, uint32_t l, uint32_t h, uint32_t f, uint32_t u) {
    static struct gbm_bo *(*real)(struct gbm_device *, uint32_t, uint32_t, uint32_t, uint32_t);
    if (!real) real = dlsym(RTLD_NEXT, "gbm_bo_create");
    struct gbm_bo *b = real(g, l, h, f, u);
    if (!b && (u & GBM_BO_USE_SCANOUT)) b = real(g, l, h, f, u & ~GBM_BO_USE_SCANOUT);
    if (!b) fprintf(stderr, "kgsl-shim: buffer refused %ux%u format %.4s usage %x\n", l, h, (char *)&f, u);
    return b;
}
struct gbm_bo *gbm_bo_create_with_modifiers2(struct gbm_device *g, uint32_t l, uint32_t h, uint32_t f, const uint64_t *m, const unsigned n, uint32_t u) {
    static struct gbm_bo *(*real)(struct gbm_device *, uint32_t, uint32_t, uint32_t, const uint64_t *, const unsigned, uint32_t);
    if (!real) real = dlsym(RTLD_NEXT, "gbm_bo_create_with_modifiers2");
    struct gbm_bo *b = real(g, l, h, f, m, n, u);
    if (!b && (u & GBM_BO_USE_SCANOUT)) b = real(g, l, h, f, m, n, u & ~GBM_BO_USE_SCANOUT);
    if (!b) fprintf(stderr, "kgsl-shim: buffer refused %ux%u format %.4s usage %x, %u modifiers including %llx\n", l, h, (char *)&f, u, n, n ? (unsigned long long)m[0] : 0);
    return b;
}
// SHIM_BACKTRACE=1: where a program crashes, in its log.
#include <execinfo.h>
#include <signal.h>
#include <unistd.h>
static void on_crash(int s) { void *p[48]; int n = backtrace(p, 48); (void)!write(2, "CRASHED\n", 8); backtrace_symbols_fd(p, n, 2); signal(s, SIG_DFL); raise(s); }
__attribute__((constructor)) static void init(void) { if (getenv("SHIM_BACKTRACE")) { void *p[2]; backtrace(p, 2); signal(SIGSEGV, on_crash); signal(SIGABRT, on_crash); } }
// Without RealtimeKit, a library sets the program's realtime limit (RLIMIT_RTTIME) to 0 us and the kernel kills it (SIGKILL) without a word.
#include <sys/resource.h>
int prlimit(pid_t p, __rlimit_resource_t r, const struct rlimit *n, struct rlimit *a) {
    static int (*real)(pid_t, __rlimit_resource_t, const struct rlimit *, struct rlimit *);
    if (!real) real = dlsym(RTLD_NEXT, "prlimit");
    return real(p, r, r == RLIMIT_RTTIME ? NULL : n, a);
}
int prlimit64(pid_t p, __rlimit_resource_t r, const struct rlimit64 *n, struct rlimit64 *a) { return prlimit(p, r, (const struct rlimit *)n, (struct rlimit *)a); }
int setrlimit(__rlimit_resource_t r, const struct rlimit *n) { return r == RLIMIT_RTTIME ? 0 : prlimit(0, r, n, NULL); }
int setrlimit64(__rlimit_resource_t r, const struct rlimit64 *n) { return r == RLIMIT_RTTIME ? 0 : prlimit(0, r, (const struct rlimit *)n, NULL); }
// KWin nested on X11 is fixed at 60 Hz. SHIM_HZ="120000,60000": the rate of each output, in the order KWin creates them.
#include <stdlib.h>
void _ZN4KWin10RenderLoop14setRefreshRateEi(void *loop, int hz) {
    static void (*real)(void *, int); static const char *l; static int loaded;
    if (!real) real = dlsym(RTLD_NEXT, "_ZN4KWin10RenderLoop14setRefreshRateEi");
    if (!loaded) { loaded = 1; l = getenv("SHIM_HZ"); }
    if (l && *l) { char *f; int v = strtol(l, &f, 10); if (v >= 30000 && v <= 240000) hz = v; if (*f == ',') l = f + 1; }
    real(loop, hz);
}
// kgsl does not protect a shared buffer while the GPU is still drawing it, so wait for the end of the drawing before showing it.
// SHIM_WAIT=0: do not wait. SHIM_COUNT=1: every 300 frames, how many were not finished and how long it took.
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <time.h>
#include <xcb/present.h>
static void wait_done(const char *who) {
    static __eglMustCastToProperFunctionPointerType (*proc)(const char *); static PFNEGLCREATESYNCKHRPROC create; static PFNEGLCLIENTWAITSYNCKHRPROC wait_sync; static PFNEGLDESTROYSYNCKHRPROC destroy; static EGLDisplay (*current_display)(void);
    static int loaded, do_wait = 1, do_count; static __thread int n, late; static __thread double sum, worst;
    if (!loaded) {
        char *v = getenv("SHIM_WAIT"); do_wait = !v || *v != '0'; v = getenv("SHIM_COUNT"); do_count = v && *v == '1';
        proc = dlsym(RTLD_NEXT, "eglGetProcAddress"); current_display = dlsym(RTLD_NEXT, "eglGetCurrentDisplay");
        if (proc) create = (void *)proc("eglCreateSyncKHR"), wait_sync = (void *)proc("eglClientWaitSyncKHR"), destroy = (void *)proc("eglDestroySyncKHR");
        loaded = 1;
    }
    if ((!do_wait && !do_count) || !create || !wait_sync || !destroy || !current_display) return;
    EGLDisplay e = current_display(); if (e == EGL_NO_DISPLAY) return;
    EGLSyncKHR s = create(e, EGL_SYNC_FENCE_KHR, NULL); if (s == EGL_NO_SYNC_KHR) return;
    int finished = wait_sync(e, s, EGL_SYNC_FLUSH_COMMANDS_BIT_KHR, 0) == EGL_CONDITION_SATISFIED_KHR; n++; late += !finished;
    if (!finished && do_wait) {
        struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a); wait_sync(e, s, 0, 100000000); clock_gettime(CLOCK_MONOTONIC, &b);
        double ms = (b.tv_sec - a.tv_sec) * 1e3 + (b.tv_nsec - a.tv_nsec) / 1e6; sum += ms; if (ms > worst) worst = ms;
    }
    destroy(e, s);
    if (do_count && n == 300) { fprintf(stderr, "kgsl-shim: %s %s: %d frames out of %d not finished, average wait %.2f ms, worst %.1f ms\n", program_invocation_short_name, who, late, n, late ? sum / late : 0, worst); n = late = 0; sum = worst = 0; }
}
xcb_void_cookie_t xcb_present_pixmap(xcb_connection_t *c, xcb_window_t w, xcb_pixmap_t p, uint32_t serial, xcb_xfixes_region_t valid, xcb_xfixes_region_t update, int16_t x, int16_t y, xcb_randr_crtc_t crtc, xcb_sync_fence_t wf, xcb_sync_fence_t idle, uint32_t opt, uint64_t msc, uint64_t div, uint64_t rem, uint32_t nn, const xcb_present_notify_t *notes) {
    static __typeof__(xcb_present_pixmap) *real; if (!real) real = dlsym(RTLD_NEXT, "xcb_present_pixmap");
    if (wf == XCB_NONE) wait_done("output");
    return real(c, w, p, serial, valid, update, x, y, crtc, wf, idle, opt, msc, div, rem, nn, notes);
}
EGLBoolean eglSwapBuffers(EGLDisplay d, EGLSurface s) { static EGLBoolean (*real)(EGLDisplay, EGLSurface); if (!real) real = dlsym(RTLD_NEXT, "eglSwapBuffers"); wait_done("window"); return real(d, s); }
static PFNEGLSWAPBUFFERSWITHDAMAGEKHRPROC swapK, swapE;
static EGLBoolean swap_damageK(EGLDisplay d, EGLSurface s, const EGLint *r, EGLint n) { wait_done("window"); return swapK(d, s, r, n); }
static EGLBoolean swap_damageE(EGLDisplay d, EGLSurface s, const EGLint *r, EGLint n) { wait_done("window"); return swapE(d, s, r, n); }
__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *name) {
    static __eglMustCastToProperFunctionPointerType (*real)(const char *); if (!real) real = dlsym(RTLD_NEXT, "eglGetProcAddress");
    __eglMustCastToProperFunctionPointerType f = real(name);
    if (f && !strcmp(name, "eglSwapBuffers")) return (void *)eglSwapBuffers;
    if (f && !strcmp(name, "eglSwapBuffersWithDamageKHR")) { swapK = (void *)f; return (void *)swap_damageK; }
    if (f && !strcmp(name, "eglSwapBuffersWithDamageEXT")) { swapE = (void *)f; return (void *)swap_damageE; }
    return f;
}
// Wheel: KWin nested on X11 sends 1200 per click (120 x 10) instead of 10, and applications jump. SHIM_WHEEL=0: leave it.
#include <stdbool.h>
#define WHEEL_SIGNAL _ZN4KWin11InputDevice18pointerAxisChangedENS_11PointerAxisEdiNS_17PointerAxisSourceEbbNSt6chrono8durationIlSt5ratioILl1ELl1000000EEEEPS0_
#define STR_(x) #x
#define STR(x) STR_(x)
void WHEEL_SIGNAL(void *self, int axis, double step, int v120, int source, bool inverted, bool natural, long when, void *device) {
    static void (*real)(void *, int, double, int, int, bool, bool, long, void *); static int fix = -1;
    if (!real) real = dlsym(RTLD_NEXT, STR(WHEEL_SIGNAL));
    if (fix < 0) { const char *e = getenv("SHIM_WHEEL"); fix = !e || *e != '0'; }
    if (fix && v120 && step == v120 * 10.0) step = v120 / 12.0;
    real(self, axis, step, v120, source, inverted, natural, when, device);
}
