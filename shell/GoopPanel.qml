import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import qs.Commons as Commons
import qs.Ui

// Goop's settings, in the bar: a button that opens a popup with the animation level, voice, agent and a setup checklist.
// Everything it changes goes through ~/.config/goop/config.json (via daemon/settings.py), which the overlay watches, so
// changes apply instantly. It shows only while the plugin is enabled, i.e. whenever goop runs.
Panel {
  id: root
  moduleName: "io.github.magonox.goop"
  ipcTarget: "io.github.magonox.goop"

  readonly property color fg: bar ? bar.foreground : Commons.Color.foreground
  readonly property color dim: Qt.darker(fg, 1.5)
  readonly property color urgent: bar ? bar.urgent : Commons.Color.urgent
  readonly property string fontFamily: bar ? bar.fontFamily : Commons.Style.font.family

  // where the plugin lives (plain paths: used for scripts, not for QML imports)
  readonly property string pluginDir: Qt.resolvedUrl("GoopPanel.qml").toString().replace("file://", "").replace(/\/[^\/]*$/, "") + "/.."

  // live state, published by the overlay (see Goop.qml) to a file the panel watches
  property var st: ({ enabled: true, goops: 0, voiceReady: false, muted: false, animations: "full", provider: "claude", access: "ask", explainers: "offer", voiceInput: true, youngUser: false })
  FileView {
    path: Quickshell.env("HOME") + "/.cache/goop/status.json"
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: { try { root.st = JSON.parse(text()) } catch (e) {} }
  }

  property var checks: []
  property string version: ""
  FileView {      // the version, for the footer
    path: root.pluginDir + "/manifest.json"
    onLoaded: { try { root.version = JSON.parse(text()).version; } catch (e) {} }
  }
  property var providers: []
  readonly property var problems: checks.filter(function(c) { return !c.ok })
  readonly property bool voiceMissing: checks.some(function(c) { return (c.id === "voice" || c.id === "listen") && !c.ok })
  readonly property var activeProvider: {
    for (var i = 0; i < providers.length; i++) if (providers[i].active) return providers[i]
    return null
  }
  readonly property bool on: st.enabled !== false
  readonly property string summary: !on ? "Goop is off" : st.goops + (st.goops === 1 ? " goop" : " goops")
    + " · " + (!st.voiceReady ? "no voice" : (st.muted ? "muted" : "voice on"))
    + " · " + st.provider

  function change(key, value) {
    Quickshell.execDetached(["python3", root.pluginDir + "/daemon/settings.py", "set", key, String(value)])
    refreshTimer.restart()           // the checklist depends on the agent, so look again once the file is written
  }
  function refreshChecks() { if (!doctor.running) doctor.running = true }
  onOpenedChanged: if (opened) refreshChecks()
  Timer { id: refreshTimer; interval: 500; onTriggered: root.refreshChecks() }

  Process {
    id: doctor
    command: ["python3", root.pluginDir + "/daemon/doctor.py"]
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          var d = JSON.parse(text)
          root.checks = d.checks
          root.providers = d.providers
        } catch (e) {}
      }
    }
  }

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: "󰊠"
    slotSize: Commons.Style.bar.iconSlot
    tooltipText: ""
    onPressed: function(b) { root.toggle() }
  }

  KeyboardPanel {
    id: panel
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.opened
    focusTarget: keyCatcher
    contentWidth: panel.fittedContentWidth(Commons.Style.space(360))
    contentHeight: panel.fittedContentHeight(column.implicitHeight, Commons.Style.space(780))

    PanelKeyCatcher {
      id: keyCatcher
      anchors.fill: parent
      onCloseRequested: root.close()
      onTabRequested: function(direction) { root.switchPanel(direction) }

      // the popup can be taller than the screen: the contents scroll (mouse wheel or drag)
      Flickable {
        id: flick
        anchors.fill: parent
        contentWidth: width
        contentHeight: column.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.VerticalFlick
        interactive: contentHeight > height
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

      Column {
        id: column
        width: flick.width
        spacing: Commons.Style.space(14)

        // ---------- hero ----------
        Row {
          spacing: Commons.Style.space(12)
          Text {
            textFormat: Text.PlainText
            text: "󰊠"
            font.family: root.fontFamily
            font.pixelSize: Commons.Style.font.display
            color: root.fg
            anchors.verticalCenter: parent.verticalCenter
          }
          Column {
            anchors.verticalCenter: parent.verticalCenter
            Text { textFormat: Text.PlainText; text: "Goop"; color: root.fg; font.family: root.fontFamily; font.pixelSize: Commons.Style.font.title; font.bold: true }
            Text { textFormat: Text.PlainText; text: root.summary; color: root.dim; font.family: root.fontFamily; font.pixelSize: Commons.Style.font.bodySmall }
          }
        }

        Button {
          text: root.on ? "Turn off Goop" : "Turn on Goop"
          fontSize: Commons.Style.font.bodySmall
          foreground: root.on ? root.urgent : root.fg
          fontFamily: root.fontFamily
          bordered: true
          horizontalPadding: Commons.Style.spacing.controlPaddingX
          verticalPadding: Commons.Style.spacing.controlPaddingY
          onClicked: root.change("enabled", root.on ? "false" : "true")      // the overlay watches the config; this panel stays so it can be turned back on
        }

        Button {
          visible: root.on
          text: "Bring my goop here"
          fontSize: Commons.Style.font.bodySmall
          foreground: root.fg
          fontFamily: root.fontFamily
          bordered: true
          horizontalPadding: Commons.Style.spacing.controlPaddingX
          verticalPadding: Commons.Style.spacing.controlPaddingY
          onClicked: { Quickshell.execDetached([root.pluginDir + "/bin/goopctl", "bring"]); root.close() }
        }

        // ---------- animations ----------
        PanelSeparator { foreground: root.fg }
        Column {
          width: parent.width
          spacing: Commons.Style.space(10)
          PanelSectionHeader { text: "ANIMATIONS"; foreground: root.fg; fontFamily: root.fontFamily }
          Row {
            id: animRow
            width: parent.width
            spacing: Commons.Style.space(6)
            Repeater {
              model: [{ k: "full", t: "Full" }, { k: "reduced", t: "Reduced" }, { k: "off", t: "Off" }]
              Button {
                required property var modelData
                width: (animRow.width - animRow.spacing * 2) / 3
                text: modelData.t
                fontSize: Commons.Style.font.bodySmall
                foreground: root.fg
                fontFamily: root.fontFamily
                horizontalPadding: Commons.Style.spacing.controlPaddingX
                verticalPadding: Commons.Style.spacing.controlPaddingY + Commons.Style.space(2)
                bordered: true
                active: root.st.animations === modelData.k
                onClicked: root.change("animations", modelData.k)
              }
            }
          }
          Text {
            textFormat: Text.PlainText
            width: parent.width
            wrapMode: Text.Wrap
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Commons.Style.font.caption
            text: root.st.animations === "full" ? "Liquid wobble, jelly breathing and drips. Uses the most CPU."
                : root.st.animations === "reduced" ? "Plain round goops that still blink and look at the cursor."
                : "Static goops. The lightest setting for older machines."
          }
        }

        // ---------- voice ----------
        PanelSeparator { foreground: root.fg }
        Column {
          width: parent.width
          spacing: Commons.Style.space(10)
          PanelSectionHeader { text: "VOICE"; foreground: root.fg; fontFamily: root.fontFamily }
          Toggle {
            width: parent.width
            label: "Speak replies"
            description: root.st.voiceReady ? "On-device, nothing leaves your machine" : "Voice is not installed yet (see Setup below)"
            checked: !root.st.muted
            foreground: root.fg
            fontFamily: root.fontFamily
            onClicked: root.change("tts.muted", root.st.muted ? "false" : "true")
          }
          Toggle {
            width: parent.width
            label: "Talk to goops"
            description: "Click a goop, then Talk. On-device; the microphone is only open while you talk"
            checked: root.st.voiceInput
            foreground: root.fg
            fontFamily: root.fontFamily
            onClicked: root.change("stt.enabled", root.st.voiceInput ? "false" : "true")
          }
        }

        // ---------- access ----------
        PanelSeparator { foreground: root.fg }
        Column {
          width: parent.width
          spacing: Commons.Style.space(10)
          PanelSectionHeader { text: "ACCESS"; foreground: root.fg; fontFamily: root.fontFamily }
          Repeater {
            model: [{ k: "look", t: "Look only" }, { k: "ask", t: "Ask first" }, { k: "ask_all", t: "Ask for everything" }]
            Button {
              required property var modelData
              width: parent.width
              text: modelData.t
              leftAlign: true
              fontSize: Commons.Style.font.bodySmall
              foreground: root.fg
              fontFamily: root.fontFamily
              horizontalPadding: Commons.Style.spacing.controlPaddingX
              verticalPadding: Commons.Style.spacing.controlPaddingY
              bordered: true
              active: root.st.access === modelData.k
              onClicked: root.change("access", modelData.k)
            }
          }
          Text {
            textFormat: Text.PlainText
            width: parent.width
            wrapMode: Text.Wrap
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Commons.Style.font.caption
            text: root.st.access === "look" ? "Goop can see and read, but never change anything."
                : root.st.access === "ask_all" ? "Goop asks before it looks at anything or does anything."
                : "Goop asks before it acts. Plain read-only commands (ls, cd, pwd) run at once."
          }
          Toggle {
            width: parent.width
            label: "Young user"
            description: "Kid-friendly answers. A guide for the AI, not a filter or a lock"
            checked: !!root.st.youngUser
            foreground: root.fg
            fontFamily: root.fontFamily
            onClicked: root.change("young_user", root.st.youngUser ? "false" : "true")
          }
        }

        // ---------- 3D lessons ----------
        PanelSeparator { foreground: root.fg }
        Column {
          width: parent.width
          spacing: Commons.Style.space(10)
          PanelSectionHeader { text: "3D LESSONS"; foreground: root.fg; fontFamily: root.fontFamily }
          Repeater {
            model: [{ k: "offer", t: "On: ask me first" }, { k: "auto", t: "On: build automatically" }, { k: "never", t: "Off" }]
            Button {
              required property var modelData
              visible: root.st.provider === "claude"
              width: parent.width
              text: modelData.t
              leftAlign: true
              fontSize: Commons.Style.font.bodySmall
              foreground: root.fg
              fontFamily: root.fontFamily
              horizontalPadding: Commons.Style.spacing.controlPaddingX
              verticalPadding: Commons.Style.spacing.controlPaddingY
              bordered: true
              active: root.st.explainers === modelData.k
              onClicked: root.change("explainers", modelData.k)
            }
          }
          Text {
            textFormat: Text.PlainText
            width: parent.width
            wrapMode: Text.Wrap
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Commons.Style.font.caption
            text: root.st.provider !== "claude" ? "Off: 3D lessons need Claude. Goop is using another AI (experimental), which may be slow or get things wrong."
                : root.st.explainers === "auto" ? "Goop builds a narrated 3D model whenever it thinks one would help, without asking."
                : root.st.explainers === "never" ? "3D lessons are off. Goop only explains in words."
                : "Goop asks first, then builds a narrated 3D model of what you are reading."
          }
        }

        // ---------- agent ----------
        PanelSeparator { foreground: root.fg }
        Column {
          width: parent.width
          spacing: Commons.Style.space(10)
          PanelSectionHeader { text: "AGENT"; foreground: root.fg; fontFamily: root.fontFamily }
          Flow {
            width: parent.width
            spacing: Commons.Style.space(6)
            Repeater {
              model: root.providers
              Button {
                required property var modelData
                text: modelData.name + (modelData.ready ? "" : "  ✗")
                fontSize: Commons.Style.font.bodySmall
                foreground: root.fg
                fontFamily: root.fontFamily
                horizontalPadding: Commons.Style.spacing.controlPaddingX
                verticalPadding: Commons.Style.spacing.controlPaddingY + Commons.Style.space(2)
                bordered: true
                active: modelData.active
                onClicked: root.change("provider", modelData.name)
              }
            }
          }
          Text {
            textFormat: Text.PlainText
            visible: !!root.activeProvider && !root.activeProvider.ready
            width: parent.width
            wrapMode: Text.Wrap
            color: root.urgent
            font.family: root.fontFamily
            font.pixelSize: Commons.Style.font.caption
            text: root.activeProvider ? root.activeProvider.problem : ""
          }
          Text {
            textFormat: Text.PlainText
            visible: root.providers.length <= 1
            width: parent.width
            wrapMode: Text.Wrap
            color: root.dim
            font.family: root.fontFamily
            font.pixelSize: Commons.Style.font.caption
            text: "More agents (OpenAI, Grok, Gemini, Ollama...) are added in the config file; see the docs."
          }
        }

        // ---------- setup checklist ----------
        PanelSeparator { foreground: root.fg }
        Column {
          width: parent.width
          spacing: Commons.Style.space(8)
          PanelSectionHeader { text: "SETUP"; foreground: root.fg; fontFamily: root.fontFamily }
          Text { textFormat: Text.PlainText; // healthy: one line. Otherwise: only what needs attention is listed below.
            visible: root.checks.length > 0
            width: parent.width
            wrapMode: Text.Wrap
            color: root.problems.length === 0 ? root.fg : root.dim
            opacity: root.problems.length === 0 ? 0.75 : 1
            font.family: root.fontFamily
            font.pixelSize: Commons.Style.font.bodySmall
            text: root.problems.length === 0 ? "✓ Everything is set up"
                : (root.checks.length - root.problems.length) + " of " + root.checks.length + " checks passed"
          }
          Repeater {
            model: root.problems
            Row {
              required property var modelData
              width: parent.width
              spacing: Commons.Style.space(8)
              Text {
                textFormat: Text.PlainText
                text: modelData.ok ? "✓" : (modelData.required ? "✗" : "○")
                color: modelData.ok ? root.fg : root.urgent
                opacity: modelData.ok ? 0.6 : 1
                font.family: root.fontFamily
                font.pixelSize: Commons.Style.font.bodySmall
              }
              Column {
                width: parent.width - Commons.Style.space(24)
                Text { textFormat: Text.PlainText; text: modelData.label; color: root.fg; font.family: root.fontFamily; font.pixelSize: Commons.Style.font.bodySmall }
                Text {
                  textFormat: Text.PlainText
                  visible: !modelData.ok
                  width: parent.width
                  wrapMode: Text.Wrap
                  text: modelData.hint
                  color: root.dim
                  font.family: root.fontFamily
                  font.pixelSize: Commons.Style.font.caption
                }
              }
            }
          }
          Button {
            visible: root.voiceMissing
            text: "Set up voice"
            fontSize: Commons.Style.font.bodySmall
            foreground: root.fg
            fontFamily: root.fontFamily
            bordered: true
            horizontalPadding: Commons.Style.spacing.controlPaddingX
            verticalPadding: Commons.Style.spacing.controlPaddingY + Commons.Style.space(2)
            onClicked: { Quickshell.execDetached([root.pluginDir + "/bin/goopctl", "setup"]); root.close() }      // the setup card installs by clicking
          }
        }

        // ---------- footer ----------
        Row {
          width: parent.width
          spacing: Commons.Style.space(6)
          Button {
            text: "Open config"
            fontSize: Commons.Style.font.bodySmall
            foreground: root.fg
            fontFamily: root.fontFamily
            horizontalPadding: Commons.Style.spacing.controlPaddingX
            verticalPadding: Commons.Style.spacing.controlPaddingY
            onClicked: {
              Quickshell.execDetached(["bash", "-c", "mkdir -p ~/.config/goop && [ -f ~/.config/goop/config.json ] || echo '{}' > ~/.config/goop/config.json; xdg-open ~/.config/goop/config.json"])
              root.close()
            }
          }
          Button {
            text: "Run setup again"
            fontSize: Commons.Style.font.bodySmall
            foreground: root.fg
            fontFamily: root.fontFamily
            horizontalPadding: Commons.Style.spacing.controlPaddingX
            verticalPadding: Commons.Style.spacing.controlPaddingY
            tooltipText: root.on ? "Opens the setup card again, from page 1." : "Turns Goop on and opens setup."
            onClicked: {      // one command after another: two writes at once could lose one. Asking the overlay also reopens a card left by "Finish later"
              Quickshell.execDetached(["bash", "-c", 'python3 "$1/daemon/settings.py" set setup_version 0 && python3 "$1/daemon/settings.py" set enabled true && "$1/bin/goopctl" wizard true',
                                       "goop-setup", root.pluginDir])
              root.close()
            }
          }
          Button {
            text: "Docs"
            fontSize: Commons.Style.font.bodySmall
            foreground: root.fg
            fontFamily: root.fontFamily
            horizontalPadding: Commons.Style.spacing.controlPaddingX
            verticalPadding: Commons.Style.spacing.controlPaddingY
            onClicked: { Quickshell.execDetached(["xdg-open", root.pluginDir + "/README.md"]); root.close() }
          }
        }
        Text {
          textFormat: Text.PlainText
          visible: root.version !== ""
          text: "Goop " + root.version
          color: root.dim
          font.family: root.fontFamily
          font.pixelSize: Commons.Style.font.caption
        }
      }
      }
    }
  }
}
