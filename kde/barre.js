// Une barre en bas de chaque écran, rangée comme les barres XFCE. Le rangement n'est fait qu'une fois par barre : ensuite, les choix de l'utilisateur restent.
var P = "org.kde.plasma.", ordres = {
    tablette: ["kickoff", "icontasks", "panelspacer", "pager", "systemtray", "digitalclock", "lock_logout", "volume", "CAPTURE", "showdesktop"],
    autre: ["kickoff", "icontasks", "panelspacer", "pager", "digitalclock", "lock_logout", "volume", "CAPTURE", "showdesktop"] };
var avec = {};
panels().forEach(function (p) { avec[p.screen] = true; });
for (var e = 0; e < screenCount; e++) if (!avec[e]) { var n = new Panel; n.screen = e; n.location = "bottom"; n.height = panels()[0].height; }
panels().forEach(function (p) {
    p.currentConfigGroup = ["Rangement"];
    if (String(p.readConfig("modele", "")) === "xfce1") return;
    var ordre = ordres[p.screen === 0 ? "tablette" : "autre"], gardes = [];
    ordre.forEach(function (o) {
        var type = o === "CAPTURE" ? P + "icon" : P + o, w = p.widgets(type)[0];
        if (o === "CAPTURE" && !applicationExists("org.kde.spectacle.desktop")) return;
        if (!w) { w = p.addWidget(type); if (o === "CAPTURE" && w) { w.currentConfigGroup = []; w.writeConfig("url", "file:///usr/share/applications/org.kde.spectacle.desktop"); w.reloadConfig(); } }
        if (w) gardes.push(w);
    });
    p.widgets().forEach(function (w) { if (!gardes.some(function (g) { return g.id === w.id; })) w.remove(); });
    gardes.forEach(function (w, i) { w.index = i; });
    p.widgets(P + "icontasks").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("showOnlyCurrentScreen", true); w.writeConfig("fill", false); w.reloadConfig(); });
    p.widgets(P + "volume").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("showVirtualDevices", true); w.reloadConfig(); }); // la sortie son d'Android passe pour virtuelle
    p.widgets(P + "pager").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("showOnlyCurrentScreen", true); w.reloadConfig(); }); // une vignette par écran, moins large
    p.widgets(P + "lock_logout").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("show_lockScreen", false); w.reloadConfig(); }); // sans mot de passe, on resterait enfermé
    p.currentConfigGroup = ["Rangement"]; p.writeConfig("modele", "xfce1"); p.reloadConfig();
});
print(panels().map(function (p) { return "ecran " + p.screen + " " + p.location + " " + p.height + " : " + p.widgets().sort(function (a, b) { return a.index - b.index; }).map(function (w) { return w.type.split(".").pop(); }).join(" "); }).join(" ; "));
