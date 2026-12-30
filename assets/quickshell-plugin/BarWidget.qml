import QtQuick
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui as Ui

Ui.BarWidget {
  id: root
  moduleName: "screen-studio.recording"
  property bool controlsRevealed: false
  readonly property bool controlActive: recording || mode === "checking" || menuOpen || actionProc.running
  property string mode: "checking"
  property var recorderPids: []
  property bool replayEnabled: false
  property bool managed: true
  property bool menuOpen: false
  property real bufferedSeconds: 0
  property real ringRamMb: 0
  readonly property bool capturing: mode === "manual" || mode === "highlight"
  readonly property bool busy: actionProc.running || mode === "checking"
  readonly property bool canAct: managed && !busy

  readonly property color popupForeground: Commons.Color.popups.text
  readonly property color popupMuted: Qt.rgba(popupForeground.r, popupForeground.g, popupForeground.b, 0.65)
  readonly property color accentColor: Commons.Color.accent
  readonly property color urgentColor: Commons.Color.urgent
  readonly property color warningColor: Commons.Color.warning
  readonly property color mutedColor: Commons.Color.muted
  readonly property string fontFamily: bar ? bar.fontFamily : Style.font.family

  function close() { menuOpen = false }
  function act(action) {
    if (!canAct && action !== "open-studio") return
    menuOpen = false
    actionProc.command = ["bash", "-lc", "exec \"$HOME/.local/bin/screen-studio-cli\" \"$1\"", "--", action]
    actionProc.running = true
  }
  Process { id: actionProc; onExited: root.refresh() }

  readonly property bool recording: mode === "manual" || mode === "highlight" || mode === "replay"
  readonly property color dotColor: mode === "replay"
    ? accentColor
    : capturing
      ? urgentColor
      : mode === "inactive"
        ? mutedColor
        : warningColor
  readonly property string statusText: strings.t("status." + mode)
  readonly property string detailText: recording
    ? (statusText + " · " + Math.round(bufferedSeconds) + "s (" + Math.round(ringRamMb) + " MB RAM)")
    : statusText

  implicitWidth: controlActive || controlsRevealed ? Style.bar.statusSlot : 0
  implicitHeight: barSize
  visible: controlActive || controlsRevealed

  function refresh() {
    if (!statusProc.running) statusProc.running = true
  }
  Component.onCompleted: refresh()

  Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
  Timer { interval: 2000; running: true; repeat: true; onTriggered: root.refresh() }
  Process {
    id: statusProc
    command: ["/usr/bin/python3", Qt.resolvedUrl("status.py").toString().replace(/^file:\/\//, "")]
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          const data = JSON.parse(text)
          root.mode = ["manual", "highlight", "replay", "inactive"].indexOf(data.mode) >= 0 ? data.mode : "checking"
          root.recorderPids = data.pids || []
          root.replayEnabled = data.replay_enabled === true
          root.managed = data.managed === true
          root.bufferedSeconds = data.buffered_seconds || 0
          root.ringRamMb = data.ring_ram_mb || 0
        } catch (error) { root.mode = "checking"; root.recorderPids = [] }
      }
    }
    onExited: function(code) { if (code !== 0) root.mode = "checking" }
  }

  Ui.WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    labelVisible: false
    hasVisualContent: true
    pressable: true
    interactive: !actionProc.running
    onPressed: function(mouseButton) {
      if (mouseButton === Qt.LeftButton || mouseButton === Qt.RightButton) {
        root.refresh()
        root.menuOpen = !root.menuOpen
      }
    }
    tooltipText: root.detailText + "\nClick to open recording controls"
    Rectangle {
      anchors.centerIn: parent
      width: Style.space(10)
      height: width
      radius: width / 2
      color: root.dotColor
    }
  }

  Ui.PopupCard {
    id: menu
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.menuOpen
    contentWidth: menu.fittedContentWidth(Style.space(288))
    contentHeight: menu.fittedContentHeight(menuColumn.implicitHeight)

    Column {
      id: menuColumn
      anchors.fill: parent
      spacing: Style.space(6)

      Text {
        textFormat: Text.PlainText
        text: "Screen Studio"
        color: root.popupForeground
        font.family: root.fontFamily
        font.pixelSize: Style.font.body
        font.bold: true
      }

      Text {
        textFormat: Text.PlainText
        text: root.detailText
        color: root.popupMuted
        font.family: root.fontFamily
        font.pixelSize: Style.font.caption
        wrapMode: Text.WordWrap
        width: parent.width
      }

      // Open Studio Hub button
      Rectangle {
        width: menuColumn.width
        implicitHeight: studioLabel.implicitHeight + Style.space(12)
        radius: Style.cornerRadius
        color: studioMouse.containsMouse
          ? Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.34)
          : Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.22)
        border.width: 1
        border.color: root.accentColor

        Text {
          id: studioLabel
          anchors.centerIn: parent
          textFormat: Text.PlainText
          text: "Open Studio Hub"
          color: root.accentColor
          font.family: root.fontFamily
          font.pixelSize: Style.font.bodySmall
          font.bold: true
        }

        MouseArea {
          id: studioMouse
          anchors.fill: parent
          hoverEnabled: true
          cursorShape: Qt.PointingHandCursor
          onClicked: root.act("open-studio")
        }
      }

      // Replay Buffer card
      Rectangle {
        readonly property bool isActive: root.replayEnabled || root.mode === "replay"
        width: menuColumn.width
        implicitHeight: bufferRow.implicitHeight + Style.space(12)
        radius: Style.cornerRadius
        opacity: root.canAct ? 1.0 : 0.5
        color: bufferMouse.containsMouse && root.canAct
          ? Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.14)
          : isActive
            ? Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.08)
            : Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.04)
        border.width: 1
        border.color: isActive
          ? root.accentColor
          : Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.16)

        Row {
          id: bufferRow
          anchors.left: parent.left
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          anchors.leftMargin: Style.space(8)
          anchors.rightMargin: Style.space(8)
          spacing: Style.space(8)

          Text {
            textFormat: Text.PlainText
            text: parent.parent.isActive ? "●" : "○"
            color: parent.parent.isActive ? root.accentColor : root.popupForeground
            font.family: root.fontFamily
            font.pixelSize: Style.font.body
            anchors.verticalCenter: parent.verticalCenter
          }

          Column {
            width: parent.width - Style.space(24)
            spacing: Style.space(2)

            Row {
              spacing: Style.space(6)
              Text {
                textFormat: Text.PlainText
                text: "Replay Buffer"
                color: root.popupForeground
                font.family: root.fontFamily
                font.pixelSize: Style.font.bodySmall
                font.bold: parent.parent.parent.parent.isActive
              }
              Text {
                textFormat: Text.PlainText
                text: parent.parent.parent.parent.isActive
                  ? (root.recording ? "(Active)" : "(Queued)")
                  : "(Off)"
                color: parent.parent.parent.parent.isActive ? root.accentColor : root.popupMuted
                font.family: root.fontFamily
                font.pixelSize: Style.font.caption
              }
            }

            Text {
              textFormat: Text.PlainText
              text: root.replayEnabled ? "10m RAM ring · Super+End to turn off" : "10m RAM ring · Super+End"
              color: root.popupMuted
              font.family: root.fontFamily
              font.pixelSize: Style.font.caption
              elide: Text.ElideRight
              width: parent.width
            }
          }
        }

        MouseArea {
          id: bufferMouse
          anchors.fill: parent
          hoverEnabled: true
          enabled: root.canAct
          cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
          onClicked: root.act(root.replayEnabled ? "buffer-off" : "buffer-on")
        }
      }

      // Manual Recording card
      Rectangle {
        readonly property bool isActive: root.capturing
        width: menuColumn.width
        implicitHeight: manualRow.implicitHeight + Style.space(12)
        radius: Style.cornerRadius
        opacity: root.canAct ? 1.0 : 0.5
        color: manualMouse.containsMouse && root.canAct
          ? Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.14)
          : isActive
            ? Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.08)
            : Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.04)
        border.width: 1
        border.color: isActive
          ? root.urgentColor
          : Qt.rgba(root.popupForeground.r, root.popupForeground.g, root.popupForeground.b, 0.16)

        Row {
          id: manualRow
          anchors.left: parent.left
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          anchors.leftMargin: Style.space(8)
          anchors.rightMargin: Style.space(8)
          spacing: Style.space(8)

          Text {
            textFormat: Text.PlainText
            text: parent.parent.isActive ? "●" : "○"
            color: parent.parent.isActive ? root.urgentColor : root.popupForeground
            font.family: root.fontFamily
            font.pixelSize: Style.font.body
            anchors.verticalCenter: parent.verticalCenter
          }

          Column {
            width: parent.width - Style.space(24)
            spacing: Style.space(2)

            Row {
              spacing: Style.space(6)
              Text {
                textFormat: Text.PlainText
                text: "Manual Recording"
                color: root.popupForeground
                font.family: root.fontFamily
                font.pixelSize: Style.font.bodySmall
                font.bold: parent.parent.parent.parent.isActive
              }
              Text {
                textFormat: Text.PlainText
                text: parent.parent.parent.parent.isActive
                  ? (root.mode === "highlight" ? "(Retro+Live)" : "(Recording)")
                  : "(Off)"
                color: parent.parent.parent.parent.isActive ? root.urgentColor : root.popupMuted
                font.family: root.fontFamily
                font.pixelSize: Style.font.caption
              }
            }

            Text {
              textFormat: Text.PlainText
              text: root.capturing ? "Stop and save recording" : "Unbounded · Super+Home"
              color: root.popupMuted
              font.family: root.fontFamily
              font.pixelSize: Style.font.caption
              elide: Text.ElideRight
              width: parent.width
            }
          }
        }

        MouseArea {
          id: manualMouse
          anchors.fill: parent
          hoverEnabled: true
          enabled: root.canAct
          cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
          onClicked: root.act(root.capturing ? "record-stop" : "record-start")
        }
      }

      // Quick Clip (60s) & Extended Clip (5m) row
      Row {
        visible: root.recording
        width: menuColumn.width
        spacing: Style.space(6)

        Rectangle {
          width: (menuColumn.width - Style.space(6)) / 2
          implicitHeight: quickLabel.implicitHeight + Style.space(12)
          radius: Style.cornerRadius
          opacity: root.canAct ? 1.0 : 0.5
          color: quickMouse.containsMouse && root.canAct
            ? Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.28)
            : Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.14)
          border.width: 1
          border.color: Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.35)

          Text {
            id: quickLabel
            anchors.centerIn: parent
            textFormat: Text.PlainText
            text: "Quick Clip (60s)"
            color: root.accentColor
            font.family: root.fontFamily
            font.pixelSize: Style.font.caption
            font.bold: true
          }

          MouseArea {
            id: quickMouse
            anchors.fill: parent
            hoverEnabled: true
            enabled: root.canAct
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: root.act("clip-quick")
          }
        }

        Rectangle {
          width: (menuColumn.width - Style.space(6)) / 2
          implicitHeight: extLabel.implicitHeight + Style.space(12)
          radius: Style.cornerRadius
          opacity: root.canAct ? 1.0 : 0.5
          color: extMouse.containsMouse && root.canAct
            ? Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.28)
            : Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.14)
          border.width: 1
          border.color: Qt.rgba(root.accentColor.r, root.accentColor.g, root.accentColor.b, 0.35)

          Text {
            id: extLabel
            anchors.centerIn: parent
            textFormat: Text.PlainText
            text: "Clip Last 5m"
            color: root.accentColor
            font.family: root.fontFamily
            font.pixelSize: Style.font.caption
            font.bold: true
          }

          MouseArea {
            id: extMouse
            anchors.fill: parent
            hoverEnabled: true
            enabled: root.canAct
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: root.act("clip-extended")
          }
        }
      }

      // Contextual action: Retroactive + Continue Recording
      Rectangle {
        visible: root.mode === "replay" || root.mode === "highlight"
        readonly property color pillTint: root.mode === "highlight" ? root.warningColor : root.accentColor
        width: menuColumn.width
        implicitHeight: clipLabel.implicitHeight + Style.space(12)
        radius: Style.cornerRadius
        opacity: root.canAct ? 1.0 : 0.5
        color: clipMouse.containsMouse && root.canAct
          ? Qt.rgba(pillTint.r, pillTint.g, pillTint.b, 0.28)
          : Qt.rgba(pillTint.r, pillTint.g, pillTint.b, 0.16)
        border.width: 1
        border.color: Qt.rgba(pillTint.r, pillTint.g, pillTint.b, 0.35)

        Text {
          id: clipLabel
          anchors.centerIn: parent
          textFormat: Text.PlainText
          text: root.mode === "highlight" ? "Finish Retroactive Recording" : "Past 2m + Continue Recording"
          color: parent.pillTint
          font.family: root.fontFamily
          font.pixelSize: Style.font.bodySmall
          font.bold: true
        }

        MouseArea {
          id: clipMouse
          anchors.fill: parent
          hoverEnabled: true
          enabled: root.canAct
          cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
          onClicked: root.act("clip-toggle")
        }
      }

      // Contextual action: Stop All Capture
      Rectangle {
        visible: root.recording
        width: menuColumn.width
        implicitHeight: stopAllLabel.implicitHeight + Style.space(12)
        radius: Style.cornerRadius
        opacity: root.canAct ? 1.0 : 0.5
        color: stopAllMouse.containsMouse && root.canAct
          ? Qt.rgba(root.urgentColor.r, root.urgentColor.g, root.urgentColor.b, 0.28)
          : Qt.rgba(root.urgentColor.r, root.urgentColor.g, root.urgentColor.b, 0.16)
        border.width: 1
        border.color: Qt.rgba(root.urgentColor.r, root.urgentColor.g, root.urgentColor.b, 0.35)

        Text {
          id: stopAllLabel
          anchors.centerIn: parent
          textFormat: Text.PlainText
          text: "Stop All Capture"
          color: root.urgentColor
          font.family: root.fontFamily
          font.pixelSize: Style.font.bodySmall
          font.bold: true
        }

        MouseArea {
          id: stopAllMouse
          anchors.fill: parent
          hoverEnabled: true
          enabled: root.canAct
          cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
          onClicked: root.act("stop")
        }
      }
    }
  }

  IpcHandler {
    target: "screen-studio.recording"
    function status(): string {
      return JSON.stringify({mode: root.mode, recording: root.recording, visible: root.visible,
        pids: root.recorderPids, replayEnabled:root.replayEnabled, managed:root.managed, menuOpen:root.menuOpen, busy:actionProc.running, tooltip: root.detailText, color: root.dotColor.toString()})
    }
    function refresh(): void { root.refresh() }
  }
}
