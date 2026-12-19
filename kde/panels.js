// One panel at the bottom of each screen. Each panel is arranged only once: after that, the user's choices stay.
var P = "org.kde.plasma.", orders = {
    tablet: ["kickoff", "icontasks", "panelspacer", "pager", "systemtray", "digitalclock", "lock_logout", "volume", "CAPTURE", "showdesktop"],
    other: ["kickoff", "icontasks", "panelspacer", "pager", "digitalclock", "lock_logout", "volume", "CAPTURE", "showdesktop"] };
var has = {};
panels().forEach(function (p) { has[p.screen] = true; });
for (var e = 0; e < screenCount; e++) if (!has[e]) { var n = new Panel; n.screen = e; n.location = "bottom"; n.height = panels()[0].height; }
panels().forEach(function (p) {
    p.currentConfigGroup = ["Arrangement"];
    if (String(p.readConfig("model", "")) === "xfce1") return;
    var order = orders[p.screen === 0 ? "tablet" : "other"], kept = [];
    order.forEach(function (o) {
        var type = o === "CAPTURE" ? P + "icon" : P + o, w = p.widgets(type)[0];
        if (o === "CAPTURE" && !applicationExists("org.kde.spectacle.desktop")) return;
        if (!w) { w = p.addWidget(type); if (o === "CAPTURE" && w) { w.currentConfigGroup = []; w.writeConfig("url", "file:///usr/share/applications/org.kde.spectacle.desktop"); w.reloadConfig(); } }
        if (w) kept.push(w);
    });
    p.widgets().forEach(function (w) { if (!kept.some(function (g) { return g.id === w.id; })) w.remove(); });
    kept.forEach(function (w, i) { w.index = i; });
    p.widgets(P + "icontasks").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("showOnlyCurrentScreen", true); w.writeConfig("fill", false); w.reloadConfig(); });
    p.widgets(P + "volume").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("showVirtualDevices", true); w.reloadConfig(); }); // Android's sound output looks like a virtual one
    p.widgets(P + "pager").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("showOnlyCurrentScreen", true); w.reloadConfig(); }); // one thumbnail per screen, less wide
    p.widgets(P + "lock_logout").forEach(function (w) { w.currentConfigGroup = ["General"]; w.writeConfig("show_lockScreen", false); w.reloadConfig(); }); // without a password, one would stay locked out
    p.currentConfigGroup = ["Arrangement"]; p.writeConfig("model", "xfce1"); p.reloadConfig();
});
print(panels().map(function (p) { return "screen " + p.screen + " " + p.location + " " + p.height + " : " + p.widgets().sort(function (a, b) { return a.index - b.index; }).map(function (w) { return w.type.split(".").pop(); }).join(" "); }).join(" ; "));
