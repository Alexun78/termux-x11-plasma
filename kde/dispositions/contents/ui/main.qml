// Dispositions de fenêtres façon Windows 11 pour KWin : la version KDE de ~/projets/dispositions-fenetres (XFCE).
import QtQuick
import QtQuick.Window as Fenetre // (KWin a son propre type « Window »)
import org.kde.kirigami as Kirigami
import org.kde.kwin

Item {
    id: racine
    readonly property real t: 1 / 3
    readonly property var modeles: [
        [[0, 0, 1, 1]],
        [[0, 0, .5, 1], [.5, 0, .5, 1]],
        [[0, 0, 2 * t, 1], [2 * t, 0, t, 1]],
        [[0, 0, t, 1], [t, 0, t, 1], [2 * t, 0, t, 1]],
        [[0, 0, .5, .5], [.5, 0, .5, .5], [0, .5, .5, .5], [.5, .5, .5, .5]]]
    readonly property int marge: 12
    readonly property int zoneBord: 30
    readonly property int zoneMilieu: 90 // au bord commun à deux écrans, le pointeur ne bute pas

    property var fen: null         // la fenêtre qu'on glisse
    property var ecran: null       // l'écran de la barre
    property bool montree: false
    property bool vertical: false
    property real ech: 1
    property point ou: Qt.point(0, 0)
    property int modeleVise: -1
    property int caseVisee: -1
    property rect place: Qt.rect(0, 0, 0, 0)
    property string attendu: ""    // le bord où le pointeur attend
    property string ouverte: ""    // le bord de la barre montrée
    property var auClic: null      // la fenêtre, barre ouverte au clavier
    property var suite: null       // { ecran, modele, vides, placees } : le choix des autres fenêtres
    property var choix: []

    readonly property real cl: Math.round(124 * ech)
    readonly property real ch: Math.round(76 * ech)
    readonly property real bl: vertical ? cl + 2 * marge : marge + modeles.length * (cl + marge)
    readonly property real bh: vertical ? marge + modeles.length * (ch + marge) : ch + 2 * marge

    function utile(e) { return Workspace.clientArea(Workspace.MaximizeArea, e, Workspace.currentDesktop); }
    function rectangle(e, c) {
        const u = utile(e), x = Math.round(u.x + c[0] * u.width), y = Math.round(u.y + c[1] * u.height);
        return Qt.rect(x, y, Math.round(u.x + (c[0] + c[2]) * u.width) - x, Math.round(u.y + (c[1] + c[3]) * u.height) - y);
    }
    function ecranA(x, y) { // l'écran sous ce point, ou rien
        return Workspace.screens.find(e => x >= e.geometry.x && x < e.geometry.x + e.geometry.width && y >= e.geometry.y && y < e.geometry.y + e.geometry.height) || null;
    }
    function bordDe(p) { // { ecran, nom, milieu }, ou rien
        const e = Workspace.screenAt(p);
        if (!e) return null;
        const u = utile(e), g = e.geometry;
        if (p.y < u.y + zoneBord) return { ecran: e, nom: "haut", milieu: false };
        for (const [nom, d, dehors] of [["gauche", p.x - u.x, g.x - 20], ["droite", u.x + u.width - 1 - p.x, g.x + g.width + 20]]) {
            const milieu = ecranA(dehors, p.y) !== null;
            if (d < (milieu ? zoneMilieu : zoneBord)) return { ecran: e, nom: nom, milieu: milieu };
        }
        return p.y >= u.y + u.height - zoneBord ? { ecran: e, nom: "bas", milieu: false } : null;
    }
    function ouvrir(b, p) {
        const u = utile(b.ecran);
        ecran = b.ecran; vertical = b.nom === "gauche" || b.nom === "droite"; ech = b.ecran.geometry.height > 1100 ? 1.3 : 1;
        const recul = b.milieu ? zoneMilieu + 14 : 46;
        const x = b.nom === "gauche" ? u.x + recul : b.nom === "droite" ? u.x + u.width - recul - bl : p.x - bl / 2;
        const y = b.nom === "haut" ? u.y + recul : b.nom === "bas" ? u.y + u.height - recul - bh : p.y - bh / 2;
        ou = Qt.point(Math.round(Math.max(u.x + 4, Math.min(x, u.x + u.width - bl - 4))), Math.round(Math.max(u.y + 4, Math.min(y, u.y + u.height - bh - 4))));
        ouverte = b.ecran.name + b.nom; montree = true;
        console.info("dispositions: barre", b.ecran.name, b.nom, ou.x, ou.y);
    }
    function cacher() { montree = false; ouverte = ""; modeleVise = caseVisee = -1; attente.stop(); attendu = ""; }
    function viser(p) {
        const x = p.x - ou.x - marge, y = p.y - ou.y - marge;
        const i = Math.floor(vertical ? y / (ch + marge) : x / (cl + marge));
        const cx = (vertical ? x : x - i * (cl + marge)) / cl, cy = (vertical ? y - i * (ch + marge) : y) / ch;
        let j = -1;
        if (i >= 0 && i < modeles.length && cx >= 0 && cx < 1 && cy >= 0 && cy < 1)
            j = modeles[i].findIndex(c => cx >= c[0] && cx < c[0] + c[2] && cy >= c[1] && cy < c[1] + c[3]);
        modeleVise = j >= 0 ? i : -1; caseVisee = j;
        place = rectangle(ecran, j >= 0 ? modeles[i][j] : [0, 0, 1, 1]);
    }
    function proche(p) { return p.x >= ou.x - 60 && p.x < ou.x + bl + 60 && p.y >= ou.y - 60 && p.y < ou.y + bh + 60; }

    // --- la souris, pendant qu'on glisse une fenêtre
    function bouge() {
        if (auClic) { viser(Workspace.cursorPos); return; }
        if (!fen) return;
        const p = Workspace.cursorPos, b = bordDe(p), nom = b ? b.ecran.name + b.nom : "";
        if (nom !== attendu) {
            attendu = nom;
            attente.stop();
            if (b && nom !== ouverte) { attente.interval = b.milieu ? 140 : 60; attente.start(); }
        }
        if (montree && !b && !proche(p)) { cacher(); return; }
        if (montree) viser(p);
    }
    Timer {
        id: attente
        onTriggered: {
            if (!racine.fen) return;
            const p = Workspace.cursorPos, b = racine.bordDe(p);
            if (b && b.ecran.name + b.nom === racine.attendu) { racine.ouvrir(b, p); racine.viser(p); }
        }
    }
    Connections { target: Workspace; function onCursorPosChanged() { racine.bouge(); } }

    function suivre(f) {
        if (!f || !f.normalWindow) return;
        f.interactiveMoveResizeStarted.connect(() => { if (f.move) { fermer(); fen = f; } });
        f.interactiveMoveResizeFinished.connect(() => {
            if (fen !== f) return;
            const p = Workspace.cursorPos, b = bordDe(p), i = modeleVise, j = caseVisee, e = ecran, vue = montree;
            fen = null; cacher();
            if (vue && j >= 0) apres(() => poser(f, e, i, j));
            else if (vue || (b && !b.milieu)) apres(() => poser(f, b ? b.ecran : e, 0, 0));
        });
    }
    Component.onCompleted: {
        Workspace.stackingOrder.forEach(suivre);
        Workspace.windowAdded.connect(suivre);
        Workspace.screensChanged.connect(() => { fen = null; suite = null; auClic = null; cacher(); }); // un écran branché ou retiré : on repart à zéro
        Workspace.windowRemoved.connect(f => { if (fen === f) { fen = null; cacher(); } if (auClic === f) fermer(); oublier(f); });
        Workspace.windowActivated.connect(f => { if (suite && f && f.normalWindow && f.caption !== "" && !suite.placees.includes(f)) fermer(); }); // on est passé à autre chose
        Workspace.currentDesktopChanged.connect(() => { if (suite) fermer(); });
        fenetres = [formeVoile.createObject(null), formeClic.createObject(null)];
        console.info("dispositions: pret");
    }
    property var aFaire: []
    function apres(f) { aFaire.push(f); plusTard.restart(); }
    Timer { id: plusTard; interval: 30; onTriggered: { const l = racine.aFaire; racine.aFaire = []; l.forEach(f => f()); } }

    // --- placer
    function placer(f, e, c) {
        const r = rectangle(e, c), plein = c[2] === 1 && c[3] === 1;
        if (f.minimized) f.minimized = false;
        f.setMaximize(false, false);
        if (plein) { if (f.output !== e) f.frameGeometry = Qt.rect(r.x + 60, r.y + 60, Math.min(f.width, r.width - 120), Math.min(f.height, r.height - 120)); f.setMaximize(true, true); }
        else f.frameGeometry = r;
        Workspace.activeWindow = f;
        verifie.fen = f; verifie.restart();
    }
    Timer { id: verifie; property var fen; interval: 350; onTriggered: if (fen) console.info("dispositions: place", fen.resourceClass, Math.round(fen.x), Math.round(fen.y), Math.round(fen.width), Math.round(fen.height)) }
    function poser(f, e, i, j) {
        placer(f, e, modeles[i][j]);
        proposer({ ecran: e, modele: i, vides: modeles[i].map((_, n) => n).filter(n => n !== j), placees: [f] });
    }
    function proposer(s) {
        const l = s.vides.length ? Workspace.stackingOrder.filter(f => f.normalWindow && !f.skipTaskbar && f.caption !== "" && !String(f.resourceClass).startsWith("kwin") && !s.placees.includes(f) && (f.onAllDesktops || f.desktops.includes(Workspace.currentDesktop))).reverse() : [];
        choix = l; suite = l.length ? s : null;
        if (suite) { const r = rectangle(s.ecran, modeles[s.modele][s.vides[0]]); console.info("dispositions: proposer", l.length, r.x, r.y, r.width, r.height); }
    }
    function completer(f) {
        const s = suite;
        suite = null;
        if (f) { placer(f, s.ecran, modeles[s.modele][s.vides[0]]); s.placees.push(f); }
        proposer({ ecran: s.ecran, modele: s.modele, vides: s.vides.slice(1), placees: s.placees });
    }
    function oublier(f) { // une fenêtre fermée : ne plus la proposer, ni attendre de voisine pour elle
        if (!suite) return;
        if (suite.placees.includes(f)) { fermer(); return; }
        if (choix.includes(f)) { const l = choix.filter(x => x !== f); if (l.length) { choix = l; console.info("dispositions: reste", l.length); } else fermer(); }
    }
    function fermer() { if (suite) console.info("dispositions: panneau ferme"); suite = null; if (auClic) { auClic = null; cacher(); } }

    ShortcutHandler {
        name: "Dispositions de fenêtres"; text: "Choisir la place de la fenêtre active"; sequence: "Meta+Z"
        onActivated: {
            const f = Workspace.activeWindow;
            if (racine.auClic || racine.suite) { racine.fermer(); return; }
            if (!f || !f.normalWindow) return;
            const u = racine.utile(f.output);
            racine.auClic = f;
            racine.ouvrir({ ecran: f.output, nom: "haut", milieu: false }, Qt.point(u.x + u.width / 2, u.y));
            racine.viser(Workspace.cursorPos);
        }
    }

    component Barre: Rectangle {
        property point origine
        x: racine.ou.x - origine.x; y: racine.ou.y - origine.y; width: racine.bl; height: racine.bh
        radius: 12; color: "#f0202028"; border.color: "#55555f"
        Repeater {
            model: racine.modeles
            Item {
                id: modele
                required property var modelData
                required property int index
                x: racine.marge + (racine.vertical ? 0 : index * (racine.cl + racine.marge)); y: racine.marge + (racine.vertical ? index * (racine.ch + racine.marge) : 0)
                Repeater {
                    model: modele.modelData
                    Rectangle {
                        required property var modelData
                        required property int index
                        x: modelData[0] * racine.cl + 2; y: modelData[1] * racine.ch + 2; width: modelData[2] * racine.cl - 4; height: modelData[3] * racine.ch - 4
                        radius: 5; color: racine.modeleVise === modele.index && racine.caseVisee === index ? "#1d99f3" : "#4a4a55"
                    }
                }
            }
        }
    }
    component Voile: Fenetre.Window {
        property var surEcran: null
        property bool _q_showWithoutActivating: true
        color: "transparent"
        x: surEcran ? surEcran.geometry.x : 0; y: surEcran ? surEcran.geometry.y : 0
        width: surEcran ? surEcran.geometry.width : 1; height: surEcran ? surEcran.geometry.height : 1
    }

    // Sans parent : une fenêtre déclarée dans un élément sans fenêtre ne s'affiche jamais.
    Component { id: formeVoile
        Voile { // pendant le glissement : le cadre et la barre, sans rien intercepter
            id: voile
            surEcran: racine.ecran
            flags: Qt.BypassWindowManagerHint | Qt.FramelessWindowHint | Qt.WindowTransparentForInput
            visible: racine.montree && !racine.auClic
            Rectangle {
                x: racine.place.x - voile.x + 6; y: racine.place.y - voile.y + 6; width: racine.place.width - 12; height: racine.place.height - 12
                radius: 10; color: "#401d99f3"; border.color: "#1d99f3"; border.width: 3
                Behavior on x { NumberAnimation { duration: 90 } }
                Behavior on y { NumberAnimation { duration: 90 } }
                Behavior on width { NumberAnimation { duration: 90 } }
                Behavior on height { NumberAnimation { duration: 90 } }
            }
            Barre { origine: Qt.point(voile.x, voile.y) }
        }
    }
    Component { id: formeClic
        Voile { // au clic : la barre de Super+Z, ou les autres fenêtres pour une case vide
            id: clic
            surEcran: racine.suite ? racine.suite.ecran : racine.ecran
            flags: Qt.BypassWindowManagerHint | Qt.FramelessWindowHint
            visible: racine.auClic !== null || racine.suite !== null
            MouseArea {
                anchors.fill: parent
                onClicked: souris => {
                    if (!racine.auClic) { racine.fermer(); return; }
                    racine.viser(Qt.point(clic.x + souris.x, clic.y + souris.y));
                    const f = racine.auClic, e = racine.ecran, i = racine.modeleVise, j = racine.caseVisee;
                    racine.fermer();
                    if (j >= 0) racine.poser(f, e, i, j);
                }
            }
            Barre { visible: racine.auClic !== null; origine: Qt.point(clic.x, clic.y) }
            Rectangle {
                id: panneau
                readonly property rect zone: racine.suite ? racine.rectangle(racine.suite.ecran, racine.modeles[racine.suite.modele][racine.suite.vides[0]]) : Qt.rect(0, 0, 1, 1)
                visible: racine.suite !== null
                x: zone.x - clic.x + 8; y: zone.y - clic.y + 8; width: zone.width - 16; height: zone.height - 16
                radius: 12; color: "#d0202028"; border.color: "#55555f"
                MouseArea { anchors.fill: parent }
                Text { id: titre; x: 16; y: 14; text: "Que mettre ici ?"; color: "white"; font.bold: true; font.pixelSize: 17 }
                Rectangle {
                    anchors { right: parent.right; top: parent.top; margins: 10 }
                    width: vide.implicitWidth + 24; height: 30; radius: 6; color: sourisVide.containsMouse ? "#1d99f3" : "#3a3a45"
                    Text { id: vide; anchors.centerIn: parent; text: "Laisser vide"; color: "white"; font.pixelSize: 14 }
                    MouseArea { id: sourisVide; anchors.fill: parent; hoverEnabled: true; onClicked: racine.completer(null) }
                }
                Flickable {
                    anchors { fill: parent; margins: 12; topMargin: 50 }
                    clip: true; contentHeight: grille.height
                    Flow {
                        id: grille
                        width: parent.width; spacing: 10
                        Repeater {
                            model: racine.choix
                            Rectangle {
                                id: carte
                                required property var modelData
                                width: Math.min(250, grille.width); height: 170; radius: 8; color: sourisCarte.containsMouse ? "#1d99f3" : "#33333d"
                                WindowThumbnail { x: 8; y: 36; width: parent.width - 16; height: parent.height - 44; client: carte.modelData }
                                Kirigami.Icon { x: 8; y: 7; width: 22; height: 22; source: carte.modelData.icon }
                                Text { x: 38; y: 8; width: parent.width - 46; text: carte.modelData.caption; elide: Text.ElideRight; color: "white"; font.pixelSize: 14 }
                                MouseArea { id: sourisCarte; anchors.fill: parent; hoverEnabled: true; onClicked: racine.completer(carte.modelData) }
                            }
                        }
                    }
                }
            }
        }
    }
    property var fenetres: []
}
