// SPDX-License-Identifier: GPL-2.0-or-later
// KWin dans une fenêtre X11 ne retient pas la luminosité (seule la sortie DRM le fait). Ce module, chargé dans KWin seul, la retient pour la dalle.
// Compilé avec les en-têtes de la même version de KWin : à refaire si KWin change (kde.sh le vérifie).
#include "core/backendoutput.h"
#include "core/outputconfiguration.h"
#include <cstdlib>
#include <dlfcn.h>
using namespace KWin;
static BackendOutput *dalle; static double valeur = 1.0;
template<typename F> static F vrai(const char *nom) { return reinterpret_cast<F>(dlsym(RTLD_NEXT, nom)); }
void BackendOutput::setInformation(const Information &infos)
{
    static const auto f = vrai<void (*)(BackendOutput *, const Information &)>("_ZN4KWin13BackendOutput14setInformationERKNS0_11InformationE");
    const char *e = getenv("ADAPTE_LUMIERE");
    if (!dalle && e && *e == '1') {
        dalle = this;
        Information i = infos;
        i.capabilities |= Capability::BrightnessControl;
        return f(this, i);
    }
    f(this, infos);
}
double BackendOutput::brightnessSetting() const
{
    static const auto f = vrai<double (*)(const BackendOutput *)>("_ZNK4KWin13BackendOutput17brightnessSettingEv");
    return this == dalle ? valeur : f(this);
}
void BackendOutput::applyChanges(const OutputConfiguration &config)
{
    static const auto f = vrai<void (*)(BackendOutput *, const OutputConfiguration &)>("_ZN4KWin13BackendOutput12applyChangesERKNS_19OutputConfigurationE");
    f(this, config);
    if (this != dalle) return;
    if (const auto c = config.constChangeSet(this); c && c->brightness && *c->brightness != valeur) {
        valeur = *c->brightness;
        Q_EMIT brightnessChanged();
    }
}
// Ne pas suivre dans les programmes que KWin lance.
__attribute__((constructor)) static void seul() { if (const char *s = getenv("ADAPTE_SUITE")) setenv("LD_PRELOAD", s, 1); }
