import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// The first-run setup card: six short steps, a centred card, Back / Next. It opens by itself once (Goop.qml: setup_version is 0), and again from
// the bar panel's "Run setup again". Every choice is written through daemon/settings.py, the same path the bar panel uses, so the two always agree.
// Nothing here is required: closing the card (x) skips it, and every step says plainly what is missing and how to fix it.
PanelWindow {
    id: wz
    required property var app                 // the Goop overlay window (settings state and helpers)
    required property var paths               // the Goop scope (where the plugin lives)
    screen: app.screen                        // on the monitor the overlay is on
    property int step: 0
    readonly property int steps: 6
    // page 2, "Ask a grown-up": hand over -> choose -> connect. The logic (what is done, what a button runs) is daemon/goop/connect.py.
    property string aiStage: "hand"         // hand | choose | connect
    property string aiPick: ""              // claude | ollama
    property string aiModel: ""
    property var aiSteps: []
    property var aiResult: null             // how "Test it" or the download ended: {ok, message}
    property string aiProgress: ""
    property string aiWaiting: ""           // a step that is happening in another window: the card shrinks out of its way
    readonly property var aiNext: { for (var i = 0; i < aiSteps.length; i++) if (!aiSteps[i].done) return aiSteps[i]; return null; }
    readonly property bool aiBusy: aiTester.running || aiDownload.running
    function aiStep(id) { for (var i = 0; i < aiSteps.length; i++) if (aiSteps[i].id === id) return aiSteps[i]; return null; }
    function aiRefresh() { if (aiPick !== "" && !aiStatus.running) { aiStatus.command = ["python3", paths.daemon + "/connect.py", "status", aiPick]; aiStatus.running = true; } }
    function aiReset() { aiStage = "hand"; aiPick = ""; aiSteps = []; aiResult = null; aiProgress = ""; aiWaiting = ""; }
    function aiChoose() { aiStage = "connect"; aiSteps = []; aiResult = null; aiRefresh(); }
    function aiDo(step) {
        aiResult = null;
        if (step.terminal) {
            aiWaiting = step.id;
            Quickshell.execDetached(["python3", paths.daemon + "/connect.py", "open", aiPick, step.id]);
        } else if (step.id === "download") {
            aiProgress = "Starting the download..."; aiDownload.running = true;
        } else {
            aiTester.command = ["python3", paths.daemon + "/connect.py", "use", aiPick].concat(aiModel !== "" ? ["--model", aiModel] : []);
            aiTester.running = true;
        }
    }
    function aiDownloadEvent(line) {
        var e;
        try { e = JSON.parse(line); } catch (x) { return; }
        if (e.type === "progress") aiProgress = e.message;
        else if (e.type === "done") { aiResult = e.ok ? null : { ok: false, message: e.message }; aiRefresh(); }
    }
    function finishLater() { app.wizardOpen = false; }      // setup is not marked done, so the card comes back next time
    property var checks: []
    property bool installing: false
    property string installWhat: ""
    property string installLine: ""
    property var installResult: null        // how the last install ended: {ok, message}
    property int installSeconds: 0
    property var tested: null               // what "Test it" found: {ok, message}
    readonly property color accent: "#e84a52"
    readonly property color ink: "#f0f0f4"
    readonly property color dim: "#9a9aa6"
    readonly property color panel: "#fb141418"

    visible: app.wizardOpen
    implicitWidth: 580
    // while a password or sign-in window is open the card is a strip at the bottom, so it does not cover that window
    implicitHeight: aiWaiting !== "" ? 96 : 566
    anchors.bottom: aiWaiting !== ""
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    WlrLayershell.namespace: "goop-setup"

    onVisibleChanged: if (visible) { step = 0; installResult = null; tested = null; aiReset(); refresh(); }

    function set(key, value) { Quickshell.execDetached(["python3", paths.daemon + "/settings.py", "set", key, String(value)]); }
    function refresh() { if (!doctor.running) doctor.running = true; }
    function check(id) { for (var i = 0; i < checks.length; i++) if (checks[i].id === id) return checks[i]; return null; }
    function ok(id) { var c = check(id); return !!c && c.ok; }
    function finish() { set("setup_version", 1); app.wizardOpen = false; }
    function run(what) {
        if (installing) return;
        installWhat = what; installLine = "Starting..."; installResult = null; installSeconds = 0; installing = true;
        installer.command = ["python3", paths.daemon + "/install.py", what];
        installer.running = true;
    }
    function installEvent(line) {
        var e;
        try { e = JSON.parse(line); } catch (x) { return; }
        if (e.type === "progress") installLine = e.message;
        else if (e.type === "done") installResult = { ok: e.ok, message: e.message };
    }
    // some steps are quiet for minutes: a moving count shows it has not frozen
    Timer { interval: 1000; repeat: true; running: wz.installing; onTriggered: wz.installSeconds += 1 }
    // the packages Goop's optional 3D lessons need, as one command to copy (Goop never runs sudo itself)
    readonly property string pacmanLine: {
        var pk = [];
        if (!ok("quick3d")) pk.push("qt6-quick3d");
        if (!ok("sandbox")) pk.push("deno");
        return pk.length ? "sudo pacman -S " + pk.join(" ") : "";
    }

    Process {
        id: doctor
        command: ["python3", wz.paths.daemon + "/doctor.py"]
        stdout: StdioCollector { onStreamFinished: { try { wz.checks = JSON.parse(text).checks; } catch (e) {} } }
    }
    Process {
        id: tester
        command: ["python3", wz.paths.daemon + "/readiness.py", "--test"]
        stdout: StdioCollector { onStreamFinished: { try { wz.tested = JSON.parse(text); } catch (e) { wz.tested = { ok: false, message: "The test did not finish. Try again." }; } wz.refresh(); } }
    }
    Process {
        id: installer
        stdout: SplitParser { onRead: line => wz.installEvent(line) }
        stderr: StdioCollector { onStreamFinished: if (text) console.log("INSTALL-ERR:", text) }
        onExited: (code) => {
            wz.installing = false;
            if (!wz.installResult) wz.installResult = { ok: false, message: "It did not finish. Press Try again. If it still does not work, ask a grown-up." };
            wz.refresh();
            if (wz.installWhat === "voice") wz.app.reloadVoice();
        }
    }

    Process {
        id: aiStatus
        stdout: StdioCollector { onStreamFinished: { try { var s = JSON.parse(text); if (s.choice === wz.aiPick) { wz.aiSteps = s.steps; wz.aiModel = s.model; } } catch (e) {} } }
    }
    Process {
        id: aiTester
        stdout: StdioCollector { onStreamFinished: { try { wz.aiResult = JSON.parse(text); } catch (e) { wz.aiResult = { ok: false, message: "The test did not finish. Try again." }; } wz.refresh(); } }
    }
    Process {
        id: aiDownload
        command: ["python3", wz.paths.daemon + "/connect.py", "download"]
        stdout: SplitParser { onRead: line => wz.aiDownloadEvent(line) }
        onExited: (code) => { if (code !== 0) wz.aiResult = { ok: false, message: "The download did not finish. Press Try again." }; }
    }
    // ticks steps off as they are done in the other window
    Timer { interval: 3000; repeat: true; running: wz.visible && wz.step === 1 && wz.aiStage === "connect" && !wz.aiBusy; onTriggered: wz.aiRefresh() }

    // ---- small building blocks ----
    component Pill: Rectangle {
        id: pill
        property alias text: label.text
        property bool primary: false
        property bool enabled: true
        signal clicked()
        implicitWidth: label.implicitWidth + 32; implicitHeight: 34; radius: 17
        opacity: enabled ? 1 : 0.4
        color: primary ? (ma.containsMouse && enabled ? Qt.lighter(wz.accent, 1.12) : wz.accent) : (ma.containsMouse && enabled ? "#2c2c33" : "transparent")
        border.width: primary ? 0 : 1
        border.color: "#4a4a54"
        Text { id: label; anchors.centerIn: parent; color: pill.primary ? "white" : wz.ink; font.pixelSize: 13; font.weight: pill.primary ? Font.DemiBold : Font.Normal }
        MouseArea { id: ma; anchors.fill: parent; enabled: pill.enabled; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pill.clicked() }
    }
    component Switch: Rectangle {
        id: sw
        property bool on: false
        property bool enabled: true
        signal toggled()
        width: 42; height: 24; radius: 12
        opacity: enabled ? 1 : 0.4
        color: on ? wz.accent : "#3a3a44"
        Behavior on color { ColorAnimation { duration: 120 } }
        Rectangle { y: 3; x: sw.on ? 21 : 3; width: 18; height: 18; radius: 9; color: "white"; Behavior on x { NumberAnimation { duration: 120 } } }
        MouseArea { anchors.fill: parent; enabled: sw.enabled; cursorShape: Qt.PointingHandCursor; onClicked: sw.toggled() }
    }
    component Choice: Rectangle {
        id: ch
        property string title: ""
        property string note: ""
        property bool selected: false
        signal picked()
        width: parent ? parent.width : 400
        height: 44; radius: 10
        color: selected ? "#2a2024" : (ma2.containsMouse ? "#202026" : "transparent")
        border.width: 1; border.color: selected ? wz.accent : "#34343c"
        Rectangle { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 14; height: 14; radius: 7; color: "transparent"; border.width: 2; border.color: ch.selected ? wz.accent : "#5a5a64"
            Rectangle { anchors.centerIn: parent; width: 6; height: 6; radius: 3; color: wz.accent; visible: ch.selected } }
        Column {
            x: 38; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 50; spacing: 1
            Text { text: ch.title; color: wz.ink; font.pixelSize: 13; font.weight: Font.DemiBold }
            Text { text: ch.note; color: wz.dim; font.pixelSize: 11; width: parent.width; elide: Text.ElideRight }
        }
        MouseArea { id: ma2; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: ch.picked() }
    }

    // the strip shown while another window does a step
    Rectangle {
        visible: wz.aiWaiting !== ""
        anchors.fill: parent
        radius: 18
        color: wz.panel
        border.width: 1
        border.color: Qt.alpha(wz.accent, 0.7)
        readonly property var step: wz.aiStep(wz.aiWaiting)
        Text {
            x: 20; width: parent.width - 190; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: 13
            text: parent.step && parent.step.done ? "\u2713 Done. Close that window, then come back."
                : parent.step && parent.step.password ? "Finish in the other window. A grown-up types the password there; Goop never sees it."
                : "Finish signing in with the other window and your web browser."
        }
        Pill { anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; text: "Back to setup"; primary: true
               onClicked: { wz.aiWaiting = ""; wz.aiRefresh(); } }
    }

    Rectangle {
        visible: wz.aiWaiting === ""
        anchors.fill: parent
        radius: 18
        color: wz.panel
        border.width: 1
        border.color: Qt.alpha(wz.accent, 0.7)

        // header: the goop, the step title and a way out
        Item {
            id: head
            x: 24; y: 20; width: parent.width - 48; height: 40
            GoopMark { x: 2; y: -6; size: 42; color: wz.accent; animate: wz.visible }
            Text {
                x: 58; anchors.verticalCenter: parent.verticalCenter
                text: ["Meet Goop", "Ask a grown-up", "Check your setup", "Voice", "Safety and 3D lessons", "Try it"][wz.step]
                color: wz.ink; font.pixelSize: 20; font.weight: Font.DemiBold
            }
            Text {
                visible: wz.step > 1                 // not on pages 1 and 2, so a child cannot skip the AI by accident
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                text: "Skip setup"; color: wz.dim; font.pixelSize: 12
                MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: wz.finish() }
            }
        }

        // ---------- 1: meet goop ----------
        Column {
            visible: wz.step === 0
            x: 24; y: 82; width: parent.width - 48; spacing: 22
            Column {
                width: parent.width; spacing: 6
                Text { text: "Hi! I'm Goop."; color: wz.ink; font.pixelSize: 28; font.weight: Font.DemiBold }
                Text { width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: 17; text: "I'm a little helper that sits on your windows." }
            }
            Repeater {
                model: [
                    { i: "\ud83d\udc46", t: "Click me", d: "and ask about what you see." },
                    { i: "\u270b", t: "I ask first", d: "before I change anything." },
                    { i: "\ud83e\udd16", t: "I'm an AI", d: "not a person. I can be wrong, so check with a grown-up about anything important." }
                ]
                delegate: Row {
                    required property var modelData
                    width: parent.width; spacing: 14
                    Text { text: modelData.i; font.pixelSize: 26; width: 36 }
                    Text { width: parent.width - 50; wrapMode: Text.Wrap; textFormat: Text.StyledText; color: wz.ink; font.pixelSize: 17; lineHeight: 1.15
                           text: "<b>" + modelData.t + "</b> " + modelData.d }
                }
            }
        }

        // ---------- 2: ask a grown-up ----------
        Item {
            visible: wz.step === 1
            x: 24; y: 82; width: parent.width - 48; height: parent.height - 160

            Column {    // 2a: hand over
                visible: wz.aiStage === "hand"
                width: parent.width; spacing: 18
                Text { text: "Time to get a grown-up! \ud83d\ude4b"; color: wz.ink; font.pixelSize: 22; font.weight: Font.DemiBold }
                Text { width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: 15; text: "They'll choose Goop's brain and type any passwords." }
                Pill { text: "I'm the grown-up"; primary: true; onClicked: wz.aiStage = "choose" }
                Pill { text: "Finish later"; onClicked: wz.finishLater() }
            }

            Column {    // 2b: choose
                visible: wz.aiStage === "choose"
                width: parent.width; spacing: 10
                Text { text: "Which AI should Goop use?"; color: wz.ink; font.pixelSize: 16; font.weight: Font.DemiBold }
                Repeater {
                    model: [
                        { k: "claude", t: "Claude", d: "Sign in with your account. Paid. Can build 3D lessons.\nFor adults (18+). Accounts can't be shared." },
                        { k: "ollama", t: "On this computer  \u00b7  Experimental", d: "Free, and nothing leaves the computer. Big download (about 2 GB).\nSlow, can get things wrong, no 3D lessons." },
                        { k: "", t: "Another online service or LM Studio  \u00b7  Coming soon", d: "Not ready yet." }
                    ]
                    delegate: Rectangle {
                        required property var modelData
                        readonly property bool open: modelData.k !== ""
                        readonly property bool selected: open && wz.aiPick === modelData.k
                        width: parent.width; height: words.implicitHeight + 20; radius: 10
                        opacity: open ? 1 : 0.45
                        color: selected ? "#2a2024" : "transparent"
                        border.width: 1; border.color: selected ? wz.accent : "#34343c"
                        Column {
                            id: words
                            x: 14; y: 10; width: parent.width - 28; spacing: 4
                            Text { text: modelData.t; color: wz.ink; font.pixelSize: 14; font.weight: Font.DemiBold }
                            Text { text: modelData.d; width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: 12 }
                        }
                        MouseArea { anchors.fill: parent; enabled: parent.open; cursorShape: parent.open ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: wz.aiPick = modelData.k }
                    }
                }
                Row {
                    spacing: 10
                    Pill { text: "Next"; primary: true; enabled: wz.aiPick !== ""; onClicked: wz.aiChoose() }
                    Pill { text: "Finish later"; onClicked: wz.finishLater() }
                }
                Text {      // the grown-up's way to turn the setup card off for good
                    text: "Skip setup"; color: wz.dim; font.pixelSize: 12
                    MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: wz.finish() }
                }
            }

            Column {    // 2c: connect, one button at a time
                visible: wz.aiStage === "connect"
                width: parent.width; spacing: 12
                Text { text: wz.aiPick === "claude" ? "Connect Claude" : "Set up the AI on this computer (experimental)"; color: wz.ink; font.pixelSize: 16; font.weight: Font.DemiBold }
                Text { visible: wz.aiSteps.length === 0; text: "Checking..."; color: wz.dim; font.pixelSize: 13 }
                Repeater {
                    model: wz.aiSteps
                    delegate: Row {
                        required property var modelData
                        required property int index
                        readonly property bool tested: modelData.id === "test" && !!wz.aiResult && wz.aiResult.ok
                        spacing: 10
                        Text { text: modelData.done || parent.tested ? "\u2713" : (index + 1) + "."; width: 18; font.pixelSize: 15; font.weight: Font.Bold
                               color: modelData.done || parent.tested ? "#6fcf8a" : wz.dim }
                        Text { text: modelData.label + (modelData.password && !modelData.done ? "  (needs the password)" : ""); font.pixelSize: 14
                               color: wz.aiNext && wz.aiNext.id === modelData.id ? wz.ink : wz.dim }
                    }
                }
                Text {
                    visible: wz.aiBusy
                    width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: 13
                    text: aiDownload.running ? wz.aiProgress : "Asking the AI one tiny question..."
                }
                Text {
                    visible: !!wz.aiResult && !wz.aiBusy
                    width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; font.pixelSize: 14
                    text: wz.aiResult ? wz.aiResult.message : ""
                    color: wz.aiResult && wz.aiResult.ok ? "#6fcf8a" : wz.accent
                }
                Row {
                    spacing: 10
                    Pill {
                        visible: !!wz.aiNext && !(wz.aiResult && wz.aiResult.ok)
                        enabled: !wz.aiBusy
                        primary: true
                        text: wz.aiResult ? "Try again" : (wz.aiNext ? wz.aiNext.button : "")
                        onClicked: wz.aiDo(wz.aiNext)
                    }
                    Pill { visible: !!wz.aiResult && wz.aiResult.ok; text: "Done, give it back"; primary: true; onClicked: { wz.step = 2; wz.refresh(); } }
                    Pill { visible: !(wz.aiResult && wz.aiResult.ok); text: "Finish later"; onClicked: wz.finishLater() }
                }
            }
        }

        // ---------- 3: checks ----------
        Column {
            visible: wz.step === 2
            x: 24; y: 78; width: parent.width - 48; spacing: 8
            Text { text: "NEEDED"; color: wz.dim; font.pixelSize: 11; font.letterSpacing: 1 }
            Repeater {
                model: wz.checks.filter(function (c) { return c.required; })
                delegate: Column {
                    required property var modelData
                    width: parent.width; spacing: 1
                    Row {
                        spacing: 8
                        Text { text: modelData.ok ? "✓" : "✗"; color: modelData.ok ? "#6fcf8a" : wz.accent; font.pixelSize: 14; font.weight: Font.Bold }
                        Text { text: modelData.label; color: wz.ink; font.pixelSize: 13 }
                    }
                    Text { visible: !modelData.ok; x: 22; width: parent.width - 22; wrapMode: Text.Wrap; text: modelData.hint; color: wz.dim; font.pixelSize: 11 }
                }
            }
            Row {
                spacing: 10
                Pill { text: tester.running ? "Testing..." : "Test it"; enabled: !tester.running; onClicked: { wz.tested = null; tester.running = true; } }
                Text { anchors.verticalCenter: parent.verticalCenter; text: "Asks the AI one tiny question"; color: wz.dim; font.pixelSize: 11 }
            }
            Text {
                visible: !!wz.tested
                width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText
                text: wz.tested ? wz.tested.message : ""
                color: wz.tested && wz.tested.ok ? "#6fcf8a" : wz.accent; font.pixelSize: 13
            }
            Item { width: 1; height: 4 }
            Text { text: "EXTRAS"; color: wz.dim; font.pixelSize: 11; font.letterSpacing: 1 }
            Grid {
                width: parent.width; columns: 2; columnSpacing: 12; rowSpacing: 5
                Repeater {
                    model: wz.checks.filter(function (c) { return !c.required; })
                    delegate: Row {
                        required property var modelData
                        width: (parent.width - 12) / 2; spacing: 7
                        Text { text: modelData.ok ? "✓" : "○"; color: modelData.ok ? "#6fcf8a" : wz.dim; font.pixelSize: 13 }
                        Text { width: parent.width - 22; text: modelData.label; color: modelData.ok ? wz.ink : wz.dim; font.pixelSize: 11; elide: Text.ElideRight }
                    }
                }
            }
            Item { width: 1; height: 2 }
            Flow {
                width: parent.width; spacing: 8
                Pill { visible: !wz.ok("voice") || !wz.ok("listen"); text: "Install voice and talking"; primary: true; enabled: !wz.installing
                       onClicked: wz.run("voice") }
                Pill { visible: !wz.ok("pagereader"); text: "Install the page reader"; enabled: !wz.installing
                       onClicked: wz.run("pagereader") }
                Pill { text: "Check again"; enabled: !wz.installing; onClicked: wz.refresh() }
                Pill { visible: !!wz.installResult && !wz.installResult.ok; text: "Try again"; primary: true; onClicked: wz.run(wz.installWhat) }
            }
            Text {
                visible: wz.installing || !!wz.installResult
                width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; font.pixelSize: 13
                color: wz.installing || !wz.installResult ? wz.ink : (wz.installResult.ok ? "#6fcf8a" : wz.accent)
                text: wz.installing ? (wz.installLine + (wz.installSeconds >= 10 ? "  (" + wz.installSeconds + " seconds so far)" : ""))
                                    : (wz.installResult ? wz.installResult.message : "")
            }
            Text {
                visible: wz.pacmanLine !== ""
                width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: 11
                text: "For 3D lessons, run this in a terminal:  " + wz.pacmanLine
            }
        }

        // ---------- 3: voice ----------
        Column {
            visible: wz.step === 3
            x: 24; y: 84; width: parent.width - 48; spacing: 16
            Text { width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: 14; text: "Your voice stays on your computer: speaking and listening happen here." }
            Row {
                width: parent.width; spacing: 12
                Column {
                    width: parent.width - 60; spacing: 2
                    Text { text: "Goops speak their answers"; color: wz.ink; font.pixelSize: 14; font.weight: Font.DemiBold }
                    Text { width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: 12
                           text: wz.ok("voice") ? "A friendly voice reads each reply. Each goop gets its own." : "The voice is not installed yet. Go back one step and tap Install voice and talking." }
                }
                Switch { on: !wz.app.muted; enabled: wz.ok("voice"); onToggled: wz.set("tts.muted", wz.app.muted ? "false" : "true") }
            }
            Row {
                width: parent.width; spacing: 12
                Column {
                    width: parent.width - 60; spacing: 2
                    Text { text: "Talk to goops"; color: wz.ink; font.pixelSize: 14; font.weight: Font.DemiBold }
                    Text { width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: 12
                           text: wz.ok("listen") ? "Click a goop, then Talk. The microphone is open only while you talk, and nothing is recorded or sent anywhere." : "Speech recognition is not installed yet. Go back one step and tap Install voice and talking." }
                }
                Switch { on: wz.app.sttEnabled; enabled: wz.ok("listen"); onToggled: wz.set("stt.enabled", wz.app.sttEnabled ? "false" : "true") }
            }
            Pill {
                text: "Hear a goop"; enabled: wz.app.ttsReady && !wz.app.muted
                onClicked: wz.app.speak(wz.app.perched.length ? wz.app.perched[0] : "setup", "Hi! I am a goop. Click me, then choose Talk or Type, and ask me anything.")
            }
        }

        // ---------- 4: safety and 3D lessons ----------
        Column {
            visible: wz.step === 4
            x: 24; y: 76; width: parent.width - 48; spacing: 6
            Text { text: "HOW CAREFUL SHOULD GOOP BE?"; color: wz.dim; font.pixelSize: 11; font.letterSpacing: 1 }
            Repeater {
                model: [
                    { k: "ask", t: "Ask first (recommended)", d: "Asks before it acts. Plain read-only commands like ls run at once." },
                    { k: "ask_all", t: "Ask for everything", d: "A card before it looks at or does anything." },
                    { k: "look", t: "Look only", d: "It can see and read, but never change anything." }
                ]
                delegate: Choice { required property var modelData; title: modelData.t; note: modelData.d; selected: wz.app.access === modelData.k; onPicked: wz.set("access", modelData.k) }
            }
            Row {
                width: parent.width; spacing: 12
                Column {
                    width: parent.width - 60; spacing: 1
                    Text { text: "A young person will use Goop"; color: wz.ink; font.pixelSize: 13; font.weight: Font.DemiBold }
                    Text { text: "Kid-friendly answers. A guide for the AI, not a filter."; color: wz.dim; font.pixelSize: 11 }
                }
                Switch { on: wz.app.youngUser; onToggled: wz.set("young_user", wz.app.youngUser ? "false" : "true") }
            }
            Item { width: 1; height: 4 }
            Text { text: "3D LESSONS"; color: wz.dim; font.pixelSize: 11; font.letterSpacing: 1 }
            Repeater {
                model: [
                    { k: "offer", t: "Ask me first (recommended)", d: "Goop offers a 3D lesson of what you are reading; a card asks before it builds." },
                    { k: "auto", t: "Build automatically", d: "Builds one whenever it thinks it would help." },
                    { k: "never", t: "Off", d: "Goop only explains in words." }
                ]
                delegate: Choice { required property var modelData; visible: wz.app.provider === "claude"; title: modelData.t; note: modelData.d; selected: wz.app.explainers === modelData.k; onPicked: wz.set("explainers", modelData.k) }
            }
            Text { width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: 11
                   text: wz.app.provider === "claude" ? "A lesson takes about a minute to build and uses your Claude plan (roughly 20 to 40 cents on the API)."
                       : "Off: 3D lessons need Claude. Goop is using another AI (experimental), which may be slow or get things wrong." }
        }

        // ---------- 5: try it ----------
        Column {
            visible: wz.step === 5
            x: 24; y: 84; width: parent.width - 48; spacing: 16
            Text { width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: 15; lineHeight: 1.25
                   text: "Click the goop at the top of a window. Two buttons appear beside it:" }
            Row {
                spacing: 36; anchors.horizontalCenter: parent.horizontalCenter
                Column {
                    spacing: 6
                    Rectangle { width: 54; height: 54; radius: 27; color: "#1c1c22"; border.width: 1.5; border.color: Qt.alpha(wz.accent, 0.85); anchors.horizontalCenter: parent.horizontalCenter
                        MicGlyph { anchors.centerIn: parent; scale: 1.5 } }
                    Text { text: "Talk"; color: wz.ink; font.pixelSize: 13; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter }
                }
                Column {
                    spacing: 6
                    Rectangle { width: 54; height: 54; radius: 27; color: "#1c1c22"; border.width: 1.5; border.color: Qt.alpha(wz.accent, 0.85); anchors.horizontalCenter: parent.horizontalCenter
                        PencilGlyph { anchors.centerIn: parent; scale: 1.5 } }
                    Text { text: "Type"; color: wz.ink; font.pixelSize: 13; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter }
                }
            }
            Text { width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: 13; lineHeight: 1.25
                   text: (wz.app.provider === "claude" ? "Try: \"Explain how this page works with a 3D model.\"  " : "Try: \"What can you see here?\"  ") + "You can drag a goop onto another window to give it a copy, and change anything later from the ghost icon in the bar." }
        }

        // footer: dots, Back, Next
        Item {
            x: 24; y: parent.height - 62; width: parent.width - 48; height: 36
            Pill {
                visible: wz.step > 0; text: "Back"; enabled: !(wz.step === 1 && wz.aiBusy)
                onClicked: {
                    if (wz.step === 1 && wz.aiStage === "connect") { wz.aiStage = "choose"; wz.aiResult = null; }
                    else if (wz.step === 1 && wz.aiStage === "choose") wz.aiStage = "hand";
                    else wz.step -= 1;
                }
            }
            Row {
                anchors.centerIn: parent; spacing: 7
                Repeater { model: wz.steps; delegate: Rectangle { required property int index; width: index === wz.step ? 18 : 7; height: 7; radius: 3.5; color: index === wz.step ? wz.accent : "#4a4a54"
                                                                  Behavior on width { NumberAnimation { duration: 120 } } } }
            }
            Pill {
                visible: wz.step !== 1               // page 2 moves on only after a test that worked
                anchors.right: parent.right
                primary: true
                text: wz.step === wz.steps - 1 ? "Finish" : (wz.step === 0 ? "Let's set me up" : "Next")
                onClicked: { if (wz.step === wz.steps - 1) wz.finish(); else { wz.step += 1; if (wz.step === 2) wz.refresh(); } }
            }
        }
    }
}
