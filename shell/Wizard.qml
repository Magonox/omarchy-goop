import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// The first-run setup card: five short steps, a centred card, Back / Next. It opens by itself once (Goop.qml: setup_version is 0), and again from
// the bar panel's "Run setup again". Every choice is written through daemon/settings.py, the same path the bar panel uses, so the two always agree.
// Nothing here is required: closing the card (x) skips it, and every step says plainly what is missing and how to fix it.
PanelWindow {
    id: wz
    required property var app                 // the Goop overlay window (settings state and helpers)
    required property var paths               // the Goop scope (where the plugin lives)
    screen: app.screen                        // on the monitor the overlay is on
    property int step: 0
    readonly property int steps: 5
    // page 2, "Choose the AI": choose -> connect -> extras. The logic (what is done, what a button runs) is daemon/goop/connect.py.
    property string aiStage: "choose"       // choose | connect | extras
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
    function aiReset() { aiStage = "choose"; aiPick = app.setupVersion >= 1 && (app.provider === "claude" || app.provider === "ollama") ? app.provider : ""; aiConnected = false; aiSteps = []; aiResult = null; aiProgress = ""; aiWaiting = ""; }
    function aiChoose() { aiStage = "connect"; aiSteps = []; aiResult = null; aiConnected = false; aiRefresh(); }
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
    // leaving the voice page or closing the card always closes the microphone
    onStepChanged: app.stopMicTest()
    // One button moves on, bottom right on every page; buttons inside a page only do things (install, sign in, test, listen).
    property bool aiConnected: false        // the picked AI is already the one in use and ready: no need to test it again to go on
    readonly property bool aiCanGo: !aiBusy && (aiResult ? aiResult.ok : aiConnected)
    readonly property bool canNext: step !== 1 || (aiStage === "choose" ? aiPick !== "" : aiStage === "connect" ? aiCanGo : !installing)
    function goNext() {
        if (!canNext) return;
        if (step === 1 && aiStage === "choose") aiChoose();
        else if (step === 1 && aiStage === "connect") { aiStage = "extras"; refresh(); }
        else if (step === steps - 1) finish();
        else { step += 1; if (step === 2) refresh(); }
    }
    property var answered: null             // what "Ask Goop" got back: {ok, message}
    property string practice: ""            // "" | shown | no | yes
    property bool practiceArmed: false      // like the real card, "Yes" wakes up a moment after it appears
    readonly property bool lessonReady: app.provider === "claude" && ok("quick3d")
    function backFromElsewhere() {
        if (aiWaiting === "lesson") Quickshell.execDetached([paths.here + "/../bin/goop-explain", "--stop"]);
        else aiRefresh();
        aiWaiting = "";
    }
    function finishLater() { app.wizardOpen = false; }      // setup is not marked done, so the card comes back next time
    property var checks: []
    property bool installing: false
    property string installWhat: ""
    property string installLine: ""
    property var installResult: null        // how the last install ended: {ok, message}
    property int installSeconds: 0
    readonly property color accent: "#e84a52"
    readonly property color ink: "#f0f0f4"
    readonly property color dim: "#9a9aa6"
    readonly property color panel: "#fb141418"
    readonly property int body: 15          // one size for what you read, one for small notes
    readonly property int small: 12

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

    onVisibleChanged: if (!visible) app.stopMicTest(); else { step = 0; installResult = null; answered = null; practice = ""; aiReset(); refresh(); }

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
        id: installer
        stdout: SplitParser { onRead: line => wz.installEvent(line) }
        stderr: StdioCollector { onStreamFinished: if (text) console.log("INSTALL-ERR:", text) }
        onExited: (code) => {
            wz.installing = false;
            if (!wz.installResult) wz.installResult = { ok: false, message: "It did not finish. Press Try again." };
            wz.refresh();
            if (wz.installWhat === "voice") wz.app.reloadVoice();
        }
    }

    Process {
        id: aiStatus
        onExited: if (command[3] !== wz.aiPick) Qt.callLater(wz.aiRefresh)
        stdout: StdioCollector { onStreamFinished: { try { var s = JSON.parse(text); if (s.choice === wz.aiPick) { wz.aiSteps = s.steps; wz.aiModel = s.model; wz.aiConnected = s.connected === true; } } catch (e) {} } }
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
    Process {
        id: asker
        command: ["python3", wz.paths.daemon + "/tryit.py"]
        stdout: StdioCollector {
            onStreamFinished: {
                try { wz.answered = JSON.parse(text); } catch (e) { wz.answered = { ok: false, message: "No answer came back. Try again." }; }
                if (wz.answered.ok && wz.step === 4 && wz.visible) wz.app.speak("setup", wz.answered.message);
            }
        }
    }
    Timer { id: practiceArm; interval: 1200; onTriggered: wz.practiceArmed = true }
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
        Text { textFormat: Text.PlainText; id: label; anchors.centerIn: parent; color: pill.primary ? "white" : wz.ink; font.pixelSize: 13; font.weight: pill.primary ? Font.DemiBold : Font.Normal }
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
        height: 48; radius: 10
        color: selected ? "#2a2024" : (ma2.containsMouse ? "#202026" : "transparent")
        border.width: 1; border.color: selected ? wz.accent : "#34343c"
        Rectangle { x: 12; anchors.verticalCenter: parent.verticalCenter; width: 14; height: 14; radius: 7; color: "transparent"; border.width: 2; border.color: ch.selected ? wz.accent : "#5a5a64"
            Rectangle { anchors.centerIn: parent; width: 6; height: 6; radius: 3; color: wz.accent; visible: ch.selected } }
        Column {
            x: 38; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 50; spacing: 1
            Text { textFormat: Text.PlainText; text: ch.title; color: wz.ink; font.pixelSize: wz.body; font.weight: Font.DemiBold }
            Text { textFormat: Text.PlainText; text: ch.note; color: wz.dim; font.pixelSize: wz.small; width: parent.width; elide: Text.ElideRight }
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
            textFormat: Text.PlainText
            x: 20; width: parent.width - 190; anchors.verticalCenter: parent.verticalCenter; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: 13
            text: wz.aiWaiting === "lesson" ? "Watching the lesson. When you are done, come back."
                : parent.step && parent.step.done ? "\u2713 Done. Close that window, then come back."
                : parent.step && parent.step.password ? "Type the password in the other window. Goop never sees it."
                : "Finish signing in with the other window and your web browser."
        }
        Pill { anchors.right: parent.right; anchors.rightMargin: 20; anchors.verticalCenter: parent.verticalCenter; text: "Back to setup"; primary: true
               onClicked: wz.backFromElsewhere() }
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
            Column {       // the one heading of every page
                x: 58; anchors.verticalCenter: parent.verticalCenter; spacing: 1
                Text {
                    textFormat: Text.PlainText
                    text: wz.step !== 1 ? ["Hi! I'm Goop.", "", "Give Goop a voice", "You're in charge", "Let's try Goop!"][wz.step]
                        : wz.aiStage === "extras" ? "Optional extras"
                        : wz.aiStage === "connect" ? (wz.aiPick === "claude" ? "Connect Claude" : "AI on this computer")
                        : "Choose the AI"
                    color: wz.ink; font.pixelSize: 20; font.weight: Font.DemiBold
                }
                Text { textFormat: Text.PlainText; // page 2 is three screens under one dot
                    visible: text !== ""
                    text: wz.step === 1 ? "Step " + (wz.aiStage === "choose" ? 1 : wz.aiStage === "connect" ? 2 : 3) + " of 3" : ""
                    color: wz.dim; font.pixelSize: wz.small
                }
            }
            Text {
                textFormat: Text.PlainText
                anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                text: "Skip setup"; color: wz.dim; font.pixelSize: 12
                MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: wz.finish() }
            }
        }

        // ---------- 1: meet goop ----------
        Column {
            visible: wz.step === 0
            x: 24; y: 82; width: parent.width - 48; spacing: 22
            Text { textFormat: Text.PlainText; width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: wz.body; text: "I'm a little helper that sits on your windows." }
            Repeater {
                model: [
                    { i: "\ud83d\udc46", t: "Click me", d: "and ask about what you see." },
                    { i: "\u270b", t: "I ask first", d: "before I change anything." },
                    { i: "\ud83e\udd16", t: "I'm an AI,", d: "not a person. I can be wrong, so check with a grown-up about anything important." }
                ]
                delegate: Row {
                    required property var modelData
                    width: parent.width; spacing: 14
                    Text { textFormat: Text.PlainText; text: modelData.i; font.pixelSize: 26; width: 36 }
                    Text { width: parent.width - 50; wrapMode: Text.Wrap; textFormat: Text.StyledText; color: wz.ink; font.pixelSize: wz.body; lineHeight: 1.15
                           text: "<b>" + modelData.t + "</b> " + modelData.d }
                }
            }
        }

        // ---------- 2: choose the AI ----------
        Item {
            visible: wz.step === 1
            x: 24; y: 82; width: parent.width - 48; height: parent.height - 160

            Column {    // 2b: choose
                visible: wz.aiStage === "choose"
                width: parent.width; spacing: 10
                Text { textFormat: Text.PlainText; width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small
                       text: "With Claude, what is in a window is sent to Claude when someone asks about it. With the AI on this computer it stays here. Voices stay here either way." }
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
                            Text { textFormat: Text.PlainText; text: modelData.t; color: wz.ink; font.pixelSize: wz.body; font.weight: Font.DemiBold }
                            Text { textFormat: Text.PlainText; text: modelData.d; width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small }
                        }
                        MouseArea { anchors.fill: parent; enabled: parent.open; cursorShape: parent.open ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: wz.aiPick = modelData.k }
                    }
                }
            }

            Column {    // 2c: connect, one button at a time
                visible: wz.aiStage === "connect"
                width: parent.width; spacing: 12
                Text { textFormat: Text.PlainText; visible: wz.aiPick === "ollama"; width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small
                       text: "Experimental: it may be slow or get things wrong, and has no 3D lessons." }
                Text { textFormat: Text.PlainText; visible: wz.aiSteps.length === 0; text: "Checking..."; color: wz.dim; font.pixelSize: wz.body }
                Repeater {
                    model: wz.aiSteps
                    delegate: Row {
                        required property var modelData
                        required property int index
                        readonly property bool tested: modelData.id === "test" && !!wz.aiResult && wz.aiResult.ok
                        spacing: 10
                        Text { textFormat: Text.PlainText; text: modelData.done || parent.tested ? "\u2713" : (index + 1) + "."; width: 18; font.pixelSize: wz.body; font.weight: Font.Bold
                               color: modelData.done || parent.tested ? "#6fcf8a" : wz.dim }
                        Text { textFormat: Text.PlainText; text: modelData.label + (modelData.password && !modelData.done ? "  (needs the password)" : ""); font.pixelSize: wz.body
                               color: wz.aiNext && wz.aiNext.id === modelData.id ? wz.ink : wz.dim }
                    }
                }
                Text { textFormat: Text.PlainText; visible: wz.aiConnected && !wz.aiResult; width: parent.width; wrapMode: Text.Wrap; color: "#6fcf8a"; font.pixelSize: wz.body
                       text: "\u2713 " + (wz.aiPick === "claude" ? "Claude" : "This AI") + " is already connected. Press Next, or Test it to make sure." }
                Pill {
                    visible: !!wz.aiNext && !(wz.aiResult && wz.aiResult.ok)
                    enabled: !wz.aiBusy
                    primary: !wz.aiConnected
                    text: wz.aiResult ? "Try again" : (wz.aiNext ? wz.aiNext.button : "")
                    onClicked: wz.aiDo(wz.aiNext)
                }
                Text {
                    textFormat: Text.PlainText
                    visible: wz.aiBusy
                    width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: wz.body
                    text: aiDownload.running ? wz.aiProgress : "Asking the AI one tiny question..."
                }
                Text {
                    visible: !!wz.aiResult && !wz.aiBusy
                    width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; font.pixelSize: wz.body
                    text: wz.aiResult ? wz.aiResult.message : ""
                    color: wz.aiResult && wz.aiResult.ok ? "#6fcf8a" : wz.accent
                }
            }

            Column {    // 2d: optional extras, and anything needed that is missing
                visible: wz.aiStage === "extras"
                width: parent.width; spacing: 12
                Repeater {
                    model: wz.checks.filter(function (c) { return c.required && !c.ok && c.id !== "agent"; })
                    delegate: Text { textFormat: Text.PlainText; required property var modelData; width: parent.width; wrapMode: Text.Wrap; color: wz.accent; font.pixelSize: wz.body
                                     text: "\u2717 " + modelData.label + ": " + modelData.hint }
                }
                Text { textFormat: Text.PlainText; width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: wz.body
                       text: "Reading web pages: lets Goop read the page open in Chromium when asked. Without it, Goop looks at a picture of the page." }
                Row {
                    spacing: 10
                    Text { textFormat: Text.PlainText; visible: wz.ok("pagereader"); text: "\u2713 Installed"; color: "#6fcf8a"; font.pixelSize: wz.body }
                    Pill { visible: !wz.ok("pagereader"); text: wz.installResult && !wz.installResult.ok && wz.installWhat === "pagereader" ? "Try again" : "Install the page reader"
                           enabled: !wz.installing; onClicked: wz.run("pagereader") }
                }
                Text {
                    visible: wz.installWhat === "pagereader" && (wz.installing || !!wz.installResult)
                    width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; font.pixelSize: wz.body
                    color: wz.installing || !wz.installResult ? wz.ink : (wz.installResult.ok ? "#6fcf8a" : wz.accent)
                    text: wz.installing ? wz.installLine : (wz.installResult ? wz.installResult.message : "")
                }
                Text {
                    textFormat: Text.PlainText
                    visible: wz.app.provider === "claude" && wz.pacmanLine !== ""
                    width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small
                    text: "For 3D lessons, run this in a terminal:  " + wz.pacmanLine
                }
            }

            Text { textFormat: Text.PlainText; // only while Next cannot be pressed: the small way out
                visible: wz.aiStage !== "extras" && !wz.canNext
                anchors.right: parent.right; anchors.bottom: parent.bottom
                text: "Finish later"; color: wz.dim; font.pixelSize: wz.small
                MouseArea { anchors.fill: parent; anchors.margins: -8; cursorShape: Qt.PointingHandCursor; onClicked: wz.finishLater() }
            }
        }

        // ---------- 3: voice ----------
        Column {
            visible: wz.step === 2
            x: 24; y: 82; width: parent.width - 48; spacing: 14
            readonly property bool ready: wz.ok("voice") && wz.ok("listen")
            Text { textFormat: Text.PlainText; width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: wz.body; text: "Goop can talk and listen. Your voice stays on your computer." }

            Text { textFormat: Text.PlainText; visible: parent.ready; width: parent.width; wrapMode: Text.Wrap; color: "#6fcf8a"; font.pixelSize: wz.body
                   text: "\u2713 The voice is ready. Try it, or press Next." }
            Row {
                visible: !parent.ready
                spacing: 10
                Pill { text: wz.installResult && !wz.installResult.ok && wz.installWhat === "voice" ? "Try again" : "Get the voice"; primary: true
                       enabled: !wz.installing; onClicked: wz.run("voice") }
                Text { textFormat: Text.PlainText; anchors.verticalCenter: parent.verticalCenter; text: "A download that takes a few minutes"; color: wz.dim; font.pixelSize: wz.small }
            }
            Text {
                visible: wz.installWhat === "voice" && (wz.installing || !!wz.installResult)
                width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; font.pixelSize: wz.body
                color: wz.installing || !wz.installResult ? wz.ink : (wz.installResult.ok ? "#6fcf8a" : wz.accent)
                text: wz.installing ? (wz.installLine + (wz.installSeconds >= 10 ? "  (" + wz.installSeconds + " seconds so far)" : ""))
                                    : (wz.installResult ? wz.installResult.message : "")
            }

            Text { textFormat: Text.PlainText; visible: parent.ready && !wz.app.gooEnabled; width: parent.width; wrapMode: Text.Wrap; color: wz.accent; font.pixelSize: wz.body
                   text: "Goop is switched off. Turn it on with the ghost at the top of the screen to try these." }
            Pill {
                visible: parent.ready
                text: "Hear Goop"; enabled: wz.app.ttsReady && !wz.app.muted
                onClicked: wz.app.speak(wz.app.perched.length ? wz.app.perched[0] : "setup", "Hi! I am Goop. Click me, then choose Talk or Type, and ask me anything.")
            }
            Text { textFormat: Text.PlainText; visible: parent.ready && wz.app.muted; color: wz.dim; font.pixelSize: wz.small; text: "Speaking is switched off in the bar popup." }
            Pill {
                visible: parent.ready
                text: wz.app.micTesting ? "Stop listening" : "Try your microphone"
                enabled: wz.app.gooEnabled && wz.app.sttEnabled
                onClicked: wz.app.micTesting ? wz.app.stopMicTest() : wz.app.testMic()
            }
            Text {
                visible: parent.ready && text !== ""
                width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; font.pixelSize: wz.body
                readonly property bool good: !wz.app.micTesting && wz.app.micHeard !== ""
                color: good ? "#6fcf8a" : wz.ink
                text: !wz.app.sttEnabled ? "Talking is switched off in the bar popup."
                    : wz.app.micTesting ? (!wz.app.sttReady ? "Starting the microphone..."
                                           : wz.app.micHeard !== "" ? "I hear: " + wz.app.micHeard : "Listening... say Hello Goop")
                    : good ? "\u2713 I heard: \u201c" + wz.app.micHeard + "\u201d"
                    : wz.app.micNote
            }
        }

        // ---------- 4: how careful ----------
        Column {
            visible: wz.step === 3
            x: 24; y: 82; width: parent.width - 48; spacing: 8
            Text { textFormat: Text.PlainText; text: "How careful should Goop be?"; color: wz.ink; font.pixelSize: wz.body }
            Repeater {
                model: [
                    { k: "ask", t: "Ask first (recommended)", d: "Goop asks before it changes anything." },
                    { k: "ask_all", t: "Ask for everything", d: "Goop also asks before it looks." },
                    { k: "look", t: "Look only", d: "Goop can't change anything." }
                ]
                delegate: Choice { required property var modelData; title: modelData.t; note: modelData.d; selected: wz.app.access === modelData.k; onPicked: wz.set("access", modelData.k) }
            }
            Item { width: 1; height: 6 }
            Row {
                width: parent.width; spacing: 12
                Column {
                    width: parent.width - 60; spacing: 2
                    Text { textFormat: Text.PlainText; text: "A child will use Goop"; color: wz.ink; font.pixelSize: wz.body; font.weight: Font.DemiBold }
                    Text { textFormat: Text.PlainText; width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small; text: "Kid-friendly answers. This guides the AI; it isn't a filter or a lock." }
                }
                Switch { on: wz.app.youngUser; onToggled: wz.set("young_user", wz.app.youngUser ? "false" : "true") }
            }
            Item { width: 1; height: 6 }
            Row {       // one switch here; "build without asking" is only in the bar popup, because it spends the plan unasked
                visible: wz.app.provider === "claude"
                width: parent.width; spacing: 12
                Column {
                    width: parent.width - 60; spacing: 2
                    Text { textFormat: Text.PlainText; text: "3D lessons"; color: wz.ink; font.pixelSize: wz.body; font.weight: Font.DemiBold }
                    Text { textFormat: Text.PlainText; width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small
                           text: wz.app.explainers === "never" ? "Off: Goop only explains in words."
                               : wz.app.explainers === "auto" ? "On: Goop builds one without asking (change this in the bar popup). Each uses your Claude plan."
                               : "Goop asks before it builds one. Each uses your Claude plan." }
                }
                Switch { on: wz.app.explainers !== "never"; onToggled: wz.set("explainers", wz.app.explainers === "never" ? "offer" : "never") }
            }
            Text {
                textFormat: Text.PlainText
                visible: wz.app.provider !== "claude"
                width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small
                text: "3D lessons need Claude. Goop is using another AI (experimental), which may be slow or get things wrong."
            }
        }

        // ---------- 5: try it ----------
        Column {
            visible: wz.step === 4
            x: 24; y: 82; width: parent.width - 48; spacing: 10

            Text { textFormat: Text.PlainText; text: "1. Ask something"; color: wz.ink; font.pixelSize: wz.body; font.weight: Font.DemiBold }
            Row {
                spacing: 10
                Pill { text: asker.running ? "Thinking..." : "Ask Goop \u201cWhat can you do?\u201d"; enabled: !asker.running; onClicked: { wz.answered = null; asker.running = true; } }
                Text { textFormat: Text.PlainText; visible: wz.app.provider === "claude"; anchors.verticalCenter: parent.verticalCenter; text: "Uses a little of your plan"; color: wz.dim; font.pixelSize: wz.small }
            }
            Text {
                visible: !!wz.answered
                width: parent.width; wrapMode: Text.Wrap; textFormat: Text.PlainText; maximumLineCount: 3; elide: Text.ElideRight; font.pixelSize: wz.body
                text: wz.answered ? wz.answered.message : ""
                color: wz.answered && wz.answered.ok ? "#6fcf8a" : wz.accent
            }

            Text { textFormat: Text.PlainText; text: "2. Practise saying no"; color: wz.ink; font.pixelSize: wz.body; font.weight: Font.DemiBold }
            Pill { visible: wz.practice === ""; text: "Show me a practice card"; onClicked: { wz.practice = "shown"; wz.practiceArmed = false; practiceArm.restart(); } }
            Rectangle {     // looks like the real card; nothing is behind its buttons
                visible: wz.practice === "shown"
                width: parent.width; height: card.implicitHeight + 20; radius: 12; color: "#1c1c22"; border.width: 1.5; border.color: wz.accent
                Column {
                    id: card
                    x: 12; y: 10; width: parent.width - 24; spacing: 8
                    Text { textFormat: Text.PlainText; text: "PRACTICE \u00b7 nothing will happen, whatever you press"; color: wz.dim; font.pixelSize: wz.small }
                    Text { textFormat: Text.PlainText; width: parent.width; wrapMode: Text.Wrap; color: wz.ink; font.pixelSize: wz.small
                           text: "Goop wants to type a command for you. Commands can change or delete things on this computer." }
                    Text { textFormat: Text.PlainText; text: "ls"; color: wz.ink; font.family: "monospace"; font.pixelSize: wz.body }
                    Row {
                        spacing: 10
                        Pill { text: "No, don't"; primary: true; onClicked: wz.practice = "no" }
                        Pill { text: "Yes, do it"; enabled: wz.practiceArmed; onClicked: wz.practice = "yes" }
                    }
                }
            }
            Text {
                textFormat: Text.PlainText
                visible: wz.practice === "no" || wz.practice === "yes"
                width: parent.width; wrapMode: Text.Wrap; color: "#6fcf8a"; font.pixelSize: wz.body
                text: wz.practice === "no" ? "\u2713 Great! You're in charge." : "\u2713 On a real card, that lets Goop do it. Read it first!"
            }

            Text { textFormat: Text.PlainText; visible: wz.lessonReady; text: "3. Watch a 3D lesson"; color: wz.ink; font.pixelSize: wz.body; font.weight: Font.DemiBold }
            Pill {
                visible: wz.lessonReady; text: "Show me a jet engine"
                onClicked: { wz.aiWaiting = "lesson"; Quickshell.execDetached([wz.paths.here + "/../bin/goop-explain", "jet_engine"]); }
            }

            Item { width: 1; height: 2 }
            Text { textFormat: Text.PlainText; visible: wz.practice !== "shown"      // no room while the practice card is up
                   width: parent.width; wrapMode: Text.Wrap; color: wz.dim; font.pixelSize: wz.small; lineHeight: 1.2
                   text: "Where to find Goop: click the ghost at the top of the screen, then Bring my goop here. Drag a goop onto another window to make a copy." }
        }

        // footer: dots, Back, Next
        Item {
            x: 24; y: parent.height - 62; width: parent.width - 48; height: 36
            Pill {
                visible: wz.step > 0; text: "Back"; enabled: !(wz.step === 1 && wz.aiBusy)
                onClicked: {
                    if (wz.step === 1 && wz.aiStage === "extras") wz.aiStage = "connect";
                    else if (wz.step === 1 && wz.aiStage === "connect") { wz.aiStage = "choose"; wz.aiResult = null; }
                    else wz.step -= 1;
                }
            }
            Row {
                anchors.centerIn: parent; spacing: 7
                Repeater { model: wz.steps; delegate: Rectangle { required property int index; width: index === wz.step ? 18 : 7; height: 7; radius: 3.5; color: index === wz.step ? wz.accent : "#4a4a54"
                                                                  Behavior on width { NumberAnimation { duration: 120 } } } }
            }
            Pill {
                anchors.right: parent.right
                primary: true
                enabled: wz.canNext
                text: wz.step === wz.steps - 1 ? "Finish" : (wz.step === 0 ? "Let's set me up" : "Next")
                onClicked: wz.goNext()
            }
        }
    }
}
