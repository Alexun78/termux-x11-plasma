// SPDX-License-Identifier: GPL-2.0-or-later
// KWin in an X11 window does not remember the brightness (only its DRM output does). This module, loaded in KWin only, remembers it for the first output.
// Built against the headers of the same KWin version: rebuild it when KWin changes (plasma.sh checks).
#include "core/backendoutput.h"
#include "core/outputconfiguration.h"
#include <cstdlib>
#include <dlfcn.h>
using namespace KWin;
static BackendOutput *panel; static double value = 1.0;
template<typename F> static F real(const char *name) { return reinterpret_cast<F>(dlsym(RTLD_NEXT, name)); }
void BackendOutput::setInformation(const Information &info)
{
    static const auto f = real<void (*)(BackendOutput *, const Information &)>("_ZN4KWin13BackendOutput14setInformationERKNS0_11InformationE");
    const char *e = getenv("SHIM_BRIGHTNESS");
    if (!panel && e && *e == '1') {
        panel = this;
        Information i = info;
        i.capabilities |= Capability::BrightnessControl;
        return f(this, i);
    }
    f(this, info);
}
double BackendOutput::brightnessSetting() const
{
    static const auto f = real<double (*)(const BackendOutput *)>("_ZNK4KWin13BackendOutput17brightnessSettingEv");
    return this == panel ? value : f(this);
}
void BackendOutput::applyChanges(const OutputConfiguration &config)
{
    static const auto f = real<void (*)(BackendOutput *, const OutputConfiguration &)>("_ZN4KWin13BackendOutput12applyChangesERKNS_19OutputConfigurationE");
    f(this, config);
    if (this != panel) return;
    if (const auto c = config.constChangeSet(this); c && c->brightness && *c->brightness != value) {
        value = *c->brightness;
        Q_EMIT brightnessChanged();
    }
}
// Do not follow into the programs KWin starts.
__attribute__((constructor)) static void only_here() { if (const char *s = getenv("SHIM_NEXT_PRELOAD")) setenv("LD_PRELOAD", s, 1); }
