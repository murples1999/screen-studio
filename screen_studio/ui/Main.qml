import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Effects
import QtMultimedia

ApplicationWindow {
    id: win
    visible: true
    width: 1480
    height: 880
    minimumWidth: 1140
    minimumHeight: 700
    title: "Screen Studio"
    color: win.bgBase
    font.family: win.uiFont

    // ==================== LIVE OMARCHY APP CHROME THEME ====================
    // Note: Omarchy theme styles ONLY the app UI — NEVER the video canvas or overlays!
    readonly property var th: studio.theme || ({})
    readonly property string uiFont: th.fontFamily || "Liberation Sans"
    readonly property string monoFont: th.monoFontFamily || "Maple Mono Normal NF"
    readonly property color bgBase: th.bgBase || "#000000"
    readonly property color bgPanel: th.bgPanel || "#0A0A0C"
    readonly property color bgCard: th.bgCard || "#141417"
    readonly property color bgCardHover: th.bgCardHover || "#1F1F24"
    readonly property color borderSubtle: th.borderSubtle || "#26262C"
    readonly property color borderStrong: th.borderStrong || "#40404A"
    readonly property color accent: th.accent || "#FFD1DF"
    readonly property color accentText: th.accentText || "#000000"
    readonly property color accentSoft: th.accentSoft || "#24FFD1DF"
    readonly property color accentHover: th.accentHover || "#FFE3EC"
    readonly property color textPrimary: th.textPrimary || "#FFFFFF"
    readonly property color textMuted: th.textMuted || "#9A9AA6"
    readonly property color danger: th.danger || "#D76B7A"
    readonly property color dangerText: th.dangerText || "#000000"
    readonly property color dangerSoft: th.dangerSoft || "#30D76B7A"
    readonly property color warn: th.warn || "#FFE600"
    readonly property color success: th.success || "#4ADE80"
    readonly property color successSoft: th.successSoft || "#244ADE80"

    // ==================== CRISP VECTOR ICONS (ZERO EMOJIS) ====================
    component VectorIcon: Canvas {
        id: vi
        property string name: ""
        property color iconColor: win.textPrimary
        property real strokeWidth: 1.7
        implicitWidth: 16; implicitHeight: 16
        onNameChanged: requestPaint()
        onIconColorChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.strokeStyle = iconColor; ctx.fillStyle = iconColor
            ctx.lineWidth = strokeWidth; ctx.lineCap = "round"; ctx.lineJoin = "round"
            var w = width, h = height, cx = w / 2, cy = h / 2

            if (name === "gear") {
                var rOut = w * 0.42, rIn = w * 0.28
                ctx.beginPath()
                for (var i = 0; i < 16; i++) {
                    var a = (i * Math.PI) / 8
                    var r = (i % 2 === 0) ? rOut : rIn
                    var x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r
                    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
                }
                ctx.closePath(); ctx.stroke()
                ctx.beginPath(); ctx.arc(cx, cy, w * 0.14, 0, Math.PI * 2); ctx.stroke()
            } else if (name === "play") {
                ctx.beginPath()
                ctx.moveTo(w * 0.28, h * 0.18); ctx.lineTo(w * 0.82, cy); ctx.lineTo(w * 0.28, h * 0.82)
                ctx.closePath(); ctx.fill()
            } else if (name === "pause") {
                ctx.fillRect(w * 0.24, h * 0.2, w * 0.18, h * 0.6)
                ctx.fillRect(w * 0.58, h * 0.2, w * 0.18, h * 0.6)
            } else if (name === "mic") {
                ctx.beginPath(); ctx.roundedRect(cx - w * 0.16, h * 0.12, w * 0.32, h * 0.46, w * 0.16, w * 0.16); ctx.stroke()
                ctx.beginPath(); ctx.arc(cx, h * 0.48, w * 0.28, 0.1 * Math.PI, 0.9 * Math.PI); ctx.stroke()
                ctx.beginPath(); ctx.moveTo(cx, h * 0.76); ctx.lineTo(cx, h * 0.9); ctx.moveTo(cx - w * 0.18, h * 0.9); ctx.lineTo(cx + w * 0.18, h * 0.9); ctx.stroke()
            } else if (name === "headphones") {
                ctx.beginPath(); ctx.arc(cx, cy + h * 0.04, w * 0.34, Math.PI, 0); ctx.stroke()
                ctx.fillRect(w * 0.14, cy, w * 0.16, h * 0.34); ctx.fillRect(w * 0.70, cy, w * 0.16, h * 0.34)
            } else if (name === "speaker") {
                ctx.beginPath()
                ctx.moveTo(w * 0.16, h * 0.38); ctx.lineTo(w * 0.36, h * 0.38); ctx.lineTo(w * 0.60, h * 0.18); ctx.lineTo(w * 0.60, h * 0.82); ctx.lineTo(w * 0.36, h * 0.62); ctx.lineTo(w * 0.16, h * 0.62)
                ctx.closePath(); ctx.stroke()
                ctx.beginPath(); ctx.arc(w * 0.64, cy, w * 0.16, -0.35 * Math.PI, 0.35 * Math.PI); ctx.stroke()
            } else if (name === "grid") {
                ctx.beginPath()
                ctx.moveTo(w * 0.35, h * 0.14); ctx.lineTo(w * 0.35, h * 0.86)
                ctx.moveTo(w * 0.65, h * 0.14); ctx.lineTo(w * 0.65, h * 0.86)
                ctx.moveTo(w * 0.14, h * 0.35); ctx.lineTo(w * 0.86, h * 0.35)
                ctx.moveTo(w * 0.14, h * 0.65); ctx.lineTo(w * 0.86, h * 0.65)
                ctx.stroke()
            } else if (name === "sparkle") {
                ctx.beginPath()
                ctx.moveTo(cx, h * 0.12); ctx.quadraticCurveTo(cx, cy, w * 0.88, cy)
                ctx.quadraticCurveTo(cx, cy, cx, h * 0.88); ctx.quadraticCurveTo(cx, cy, w * 0.12, cy)
                ctx.quadraticCurveTo(cx, cy, cx, h * 0.12); ctx.closePath(); ctx.fill()
            } else if (name === "close") {
                ctx.beginPath(); ctx.moveTo(w * 0.24, h * 0.24); ctx.lineTo(w * 0.76, h * 0.76); ctx.moveTo(w * 0.76, h * 0.24); ctx.lineTo(w * 0.24, h * 0.76); ctx.stroke()
            } else if (name === "chev_down") {
                ctx.beginPath(); ctx.moveTo(w * 0.22, h * 0.36); ctx.lineTo(cx, h * 0.66); ctx.lineTo(w * 0.78, h * 0.36); ctx.stroke()
            } else if (name === "chev_up") {
                ctx.beginPath(); ctx.moveTo(w * 0.22, h * 0.64); ctx.lineTo(cx, h * 0.34); ctx.lineTo(w * 0.78, h * 0.64); ctx.stroke()
            } else if (name === "refresh") {
                ctx.beginPath(); ctx.arc(cx, cy, w * 0.32, 0.25 * Math.PI, 1.85 * Math.PI); ctx.stroke()
                ctx.beginPath(); ctx.moveTo(w * 0.68, h * 0.16); ctx.lineTo(w * 0.84, h * 0.32); ctx.lineTo(w * 0.62, h * 0.36); ctx.stroke()
            } else if (name === "scissors") {
                ctx.beginPath(); ctx.arc(w * 0.28, h * 0.30, w * 0.14, 0, Math.PI * 2); ctx.stroke()
                ctx.beginPath(); ctx.arc(w * 0.28, h * 0.70, w * 0.14, 0, Math.PI * 2); ctx.stroke()
                ctx.beginPath(); ctx.moveTo(w * 0.40, h * 0.36); ctx.lineTo(w * 0.82, h * 0.72); ctx.moveTo(w * 0.40, h * 0.64); ctx.lineTo(w * 0.82, h * 0.28); ctx.stroke()
            } else if (name === "music") {
                ctx.beginPath(); ctx.arc(w * 0.28, h * 0.76, w * 0.13, 0, Math.PI * 2); ctx.fill()
                ctx.beginPath(); ctx.arc(w * 0.72, h * 0.68, w * 0.13, 0, Math.PI * 2); ctx.fill()
                ctx.beginPath()
                ctx.moveTo(w * 0.40, h * 0.74); ctx.lineTo(w * 0.40, h * 0.24)
                ctx.lineTo(w * 0.84, h * 0.16); ctx.lineTo(w * 0.84, h * 0.66)
                ctx.stroke()
            } else if (name === "search") {
                ctx.beginPath(); ctx.arc(w * 0.44, h * 0.44, w * 0.26, 0, Math.PI * 2); ctx.stroke()
                ctx.beginPath(); ctx.moveTo(w * 0.64, h * 0.64); ctx.lineTo(w * 0.86, h * 0.86); ctx.stroke()
            }
        }
    }

    // ==================== COHESIVE INLINE CONTROLS ====================
    component StudioButton: Rectangle {
        id: sb
        property string text: ""
        property string iconName: ""
        property string variant: "secondary"
        property bool active: false
        property int fontSize: 12
        property int radiusSize: 8
        signal clicked()

        implicitHeight: 34
        implicitWidth: sbRow.implicitWidth + (sb.text.length > 0 ? 22 : 16)
        radius: radiusSize
        opacity: enabled ? 1.0 : 0.42

        color: {
            if (variant === "primary") return sbMa.pressed ? win.accent : (sbMa.containsMouse ? win.accentHover : win.accent)
            if (variant === "danger") return sbMa.pressed ? win.danger : (sbMa.containsMouse ? win.danger : win.dangerSoft)
            if (active) return win.accentSoft
            if (variant === "ghost") return sbMa.containsMouse ? win.bgCard : "transparent"
            return sbMa.containsMouse ? win.bgCardHover : win.bgCard
        }
        border.width: variant === "primary" ? 0 : 1
        border.color: {
            if (variant === "danger") return win.danger
            if (active) return win.accent
            if (variant === "ghost") return sbMa.containsMouse ? win.borderSubtle : "transparent"
            return sbMa.containsMouse ? win.borderStrong : win.borderSubtle
        }

        readonly property color fgColor: {
            if (sb.variant === "primary") return win.accentText
            if (sb.variant === "danger") return sbMa.containsMouse ? win.dangerText : win.danger
            if (sb.active) return win.accent
            return win.textPrimary
        }

        RowLayout {
            id: sbRow; anchors.centerIn: parent; spacing: 6
            VectorIcon { visible: sb.iconName.length > 0; name: sb.iconName; iconColor: sb.fgColor; implicitWidth: 14; implicitHeight: 14 }
            Text { visible: sb.text.length > 0; text: sb.text; font.family: win.uiFont; font.pixelSize: sb.fontSize; font.bold: sb.variant === "primary" || sb.variant === "danger" || sb.active; color: sb.fgColor }
        }

        MouseArea {
            id: sbMa; anchors.fill: parent; hoverEnabled: true; enabled: sb.enabled
            cursorShape: sb.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: sb.clicked()
        }
    }

    component StudioSwitch: Item {
        id: sw
        property bool checked: false
        signal toggled(bool checked)
        implicitWidth: 40; implicitHeight: 22; opacity: enabled ? 1.0 : 0.4

        Rectangle {
            anchors.fill: parent; radius: height / 2
            color: sw.checked ? win.accent : win.bgCard
            border.width: 1; border.color: sw.checked ? win.accent : (swMa.containsMouse ? win.borderStrong : win.borderSubtle)
            Rectangle {
                width: 16; height: 16; radius: 8; anchors.verticalCenter: parent.verticalCenter
                x: sw.checked ? parent.width - width - 3 : 3
                color: sw.checked ? win.accentText : win.textMuted
                Behavior on x { NumberAnimation { duration: 120; easing.type: Easing.OutCubic } }
            }
        }
        MouseArea { id: swMa; anchors.fill: parent; hoverEnabled: true; enabled: sw.enabled; cursorShape: sw.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: sw.toggled(!sw.checked) }
    }

    component StudioSlider: Slider {
        id: sl
        implicitHeight: 20
        HoverHandler { cursorShape: Qt.PointingHandCursor }
        background: Rectangle {
            x: sl.leftPadding; y: sl.topPadding + sl.availableHeight / 2 - height / 2
            width: sl.availableWidth; height: 4; radius: 2
            color: win.bgBase; border.color: win.borderSubtle; border.width: 1
            Rectangle { width: sl.visualPosition * parent.width; height: parent.height; radius: 2; color: win.accent }
        }
        handle: Rectangle {
            x: sl.leftPadding + sl.visualPosition * (sl.availableWidth - width)
            y: sl.topPadding + sl.availableHeight / 2 - height / 2
            width: 12; height: 12; radius: 6
            color: sl.pressed ? win.accentHover : win.accent
            border.color: win.bgBase; border.width: 2
        }
    }

    component StudioStepper: Rectangle {
        id: stp
        property int value: 60; property int from: 0; property int to: 900; property int stepSize: 15; property string suffix: "s"
        implicitWidth: 148; implicitHeight: 32; radius: 8
        color: win.bgCard; border.color: win.borderSubtle; border.width: 1
        RowLayout {
            anchors.fill: parent; spacing: 0
            Rectangle {
                Layout.preferredWidth: 34; Layout.fillHeight: true; radius: 7
                color: decMa.containsMouse ? win.bgCardHover : "transparent"
                Text { anchors.centerIn: parent; text: "−"; color: win.textPrimary; font.pixelSize: 15; font.bold: true }
                MouseArea { id: decMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: stp.value = Math.max(stp.from, stp.value - stp.stepSize) }
            }
            Rectangle { Layout.preferredWidth: 1; Layout.fillHeight: true; color: win.borderSubtle }
            Text { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: stp.value + stp.suffix; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 12; font.bold: true }
            Rectangle { Layout.preferredWidth: 1; Layout.fillHeight: true; color: win.borderSubtle }
            Rectangle {
                Layout.preferredWidth: 34; Layout.fillHeight: true; radius: 7
                color: incMa.containsMouse ? win.bgCardHover : "transparent"
                Text { anchors.centerIn: parent; text: "+"; color: win.textPrimary; font.pixelSize: 15; font.bold: true }
                MouseArea { id: incMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: stp.value = Math.min(stp.to, stp.value + stp.stepSize) }
            }
        }
    }

    // ==================== STATE ====================
    property string activeView: "editor"
    property string libraryFilter: "all"
    property string timelineMode: "result"  // "result" | "trim" | "cut" | "original"
    property bool filmstripOpen: true
    property bool draggingCanvasItem: false
    property bool showCenterVGuide: false
    property bool showCenterHGuide: false
    property real lastCutJumpMs: 0
    property real cutSkipTarget: -1
    property string lastExportPath: ""
    property string toastMsg: ""
    property bool toastError: false
    property var pendingDeleteClip: null
    property string selectedExportPreset: "high_quality"
    property string auditionTrackId: ""
    property string musicBrowserTab: "search"   // "search" | "downloaded"
    property string musicLicenseFilter: "all"   // "all" | "commercial" | "cc0"
    property string musicLastQuery: ""

    readonly property var proj: studio.project || ({})
    readonly property var activeClip: studio.currentClip || ({})
    readonly property bool hasActiveClip: Boolean(activeClip && activeClip.clip_id && String(activeClip.clip_id).length > 0)
    readonly property real clipDuration: Number(activeClip.duration_seconds || 0)
    readonly property real trimStart: Number(proj.trim_start !== undefined ? proj.trim_start : 0)
    readonly property real trimEnd: Number(proj.trim_end !== undefined && proj.trim_end > 0 ? proj.trim_end : clipDuration)
    readonly property var cutsList: proj.cuts || []
    readonly property string aspectRatio: proj.aspect_ratio || "9:16"
    readonly property bool gridSnap: proj.grid_snap !== false
    readonly property string videoThemeId: proj.video_theme || "minimal"
    readonly property var cropCfg: proj.crop || ({x: 0.5, y: 0.5, zoom: 1.0})
    readonly property var wcCfg: proj.webcam || ({enabled: false, mode: "floating", shape: "circle", corner_radius: 0.16, border_mode: "none", border_color: "#FFFFFF", x: 0.08, y: 0.05, width: 0.30, split_ratio: 0.35, sync_offset: 0.0})
    readonly property var audioCfg: proj.audio || ({tracks: {mix: false, mic: true, discord: true, apps: true}, volumes: {}, auto_level: true})
    readonly property var musicCfg: proj.music || ({enabled: false, track_id: "", title: "", artist: "", license: "", attribution: "", file_path: "", track_duration: 0, offset: 0, trim_start: 0, trim_end: 0, volume: 0.35, fade_in: 0.5, fade_out: 1.0, loop: false})
    readonly property bool hasMusic: Boolean(musicCfg && musicCfg.file_path && String(musicCfg.file_path).length > 0)
    readonly property bool musicEnabled: hasMusic && Boolean(musicCfg.enabled)
    readonly property bool musicLoop: Boolean(musicCfg && musicCfg.loop)
    readonly property real musicTrackDur: Math.max(0.1, Number(musicCfg.track_duration || 0))
    readonly property real musicOffset: Math.max(0, Number(musicCfg.offset || 0))
    readonly property real musicTrimStart: Math.max(0, Number(musicCfg.trim_start || 0))
    readonly property real musicTrimEnd: Math.max(musicTrimStart + 0.1, Number(musicCfg.trim_end > 0 ? musicCfg.trim_end : Math.min(musicTrackDur, Math.max(0.5, trimEnd - trimStart))))
    readonly property real musicClipLen: Math.max(0.1, musicTrimEnd - musicTrimStart)
    readonly property var capCfg: proj.captions || ({enabled: false, source: "mic", font_family: "Noto Sans", bold: true, x: 0.5, y: 0.78, font_size: 68, highlight_color: "#FFE600", text_color: "#FFFFFF", words_per_line: 3, segments: []})

    readonly property bool screenVisible: cropCfg.enabled !== false
    readonly property bool hasWebcam: Boolean(activeClip.webcam_path && String(activeClip.webcam_path).length > 0)
    readonly property bool webcamVisible: hasWebcam && Boolean(wcCfg.enabled)
    readonly property string webcamTileState: {
        if (!webcamVisible) return "off"
        if ((wcCfg.mode || "floating") === "split") return "split"
        var sh = wcCfg.shape || "circle"
        if (sh === "circle") return "circle"
        if (sh === "square") return "square"
        return "rounded"
    }

    function fillWebcamWidth() {
        var cw = Math.max(1, canvasFrame.width)
        var ch = Math.max(1, canvasFrame.height)
        var isCirc = (wcCfg.shape || "circle") === "circle"
        var camH = isCirc ? cw : (cw * 9.0 / 16.0)
        var ny = (ch - camH) / (2.0 * ch)
        win.patchProject({webcam: {x: 0.0, y: Number(ny.toFixed(4)), width: 1.0}})
    }

    function fillWebcamHeight() {
        var cw = Math.max(1, canvasFrame.width)
        var ch = Math.max(1, canvasFrame.height)
        var isCirc = (wcCfg.shape || "circle") === "circle"
        var targetW = isCirc ? ch : (ch * 16.0 / 9.0)
        var wFrac = Math.min(3.8, targetW / cw)
        var nx = (1.0 - wFrac) / 2.0
        win.patchProject({webcam: {x: Number(nx.toFixed(4)), y: 0.0, width: Number(wFrac.toFixed(4))}})
    }

    // Uniform square grid snapping in canvas pixels (plus magnetic snap to 0, center, and maxEdge)
    function snapPx(px, maxPx, stepPx) {
        if (!win.gridSnap) return px
        var tol = Math.max(6, stepPx * 0.28)
        if (Math.abs(px) < tol) return 0
        if (Math.abs(px - maxPx) < tol) return maxPx
        if (Math.abs(px - maxPx / 2) < tol) return maxPx / 2
        return Math.round(px / stepPx) * stepPx
    }

    function snapFine(v, maxEdge) {
        if (!win.gridSnap) return v
        if (Math.abs(v) < 0.018) return 0.0
        if (Math.abs(v - maxEdge) < 0.018) return maxEdge
        if (Math.abs(v - maxEdge / 2) < 0.018) return maxEdge / 2
        return Math.round(v / 0.025) * 0.025
    }

    function liveFaceCenter(posSec) {
        if (!wcCfg.face_center) return {cx: 0.5, cy: 0.5}
        var pts = wcCfg.face_track || []
        if (pts.length === 0) return {cx: Number(wcCfg.face_cx !== undefined ? wcCfg.face_cx : 0.5), cy: Number(wcCfg.face_cy !== undefined ? wcCfg.face_cy : 0.45)}
        var offset = Number(wcCfg.sync_offset || 0)
        var t = Math.max(0, posSec - offset)
        if (t <= pts[0].t) return {cx: Number(pts[0].cx), cy: Number(pts[0].cy)}
        for (var i = 0; i < pts.length - 1; i++) {
            var a = pts[i], b = pts[i + 1]
            if (t >= a.t && t <= b.t) {
                var span = Math.max(0.001, b.t - a.t)
                var f = (t - a.t) / span
                return {cx: a.cx + (b.cx - a.cx) * f, cy: a.cy + (b.cy - a.cy) * f}
            }
        }
        var last = pts[pts.length - 1]
        return {cx: Number(last.cx), cy: Number(last.cy)}
    }

    function fitWidthZoom() {
        var panelAr = (gamePanel.width > 10 && gamePanel.height > 10)
            ? (gamePanel.width / gamePanel.height)
            : (win.aspectRatio === "9:16" ? (9.0 / 16.0) : (win.aspectRatio === "16:9" ? (16.0 / 9.0) : (3440.0 / 1440.0)))
        var srcAr = 3440.0 / 1440.0
        return Number(Math.max(0.15, Math.min(1.0, panelAr / srcAr)).toFixed(3))
    }

    function patchProject(obj) { studio.patchCurrentProject(JSON.stringify(obj)) }

    function fmtClock(sec) {
        var s = Math.max(0, Math.floor(Number(sec || 0)))
        var m = Math.floor(s / 60); var r = s - m * 60
        return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r
    }

    function fmtTime(sec) {
        var s = Math.max(0, Number(sec || 0))
        var m = Math.floor(s / 60); var r = s - m * 60
        return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r.toFixed(1)
    }

    function syncMusicPlayer(forceSeek) {
        if (!win.musicEnabled || win.timelineMode === "original") {
            if (musicPreviewPlayer.playbackState === MediaPlayer.PlayingState) musicPreviewPlayer.pause()
            return
        }
        var targetSrc = "file://" + String(musicCfg.file_path || "")
        if (String(musicPreviewPlayer.source) !== targetSrc) {
            musicPreviewPlayer.stop()
            musicPreviewPlayer.source = targetSrc
        }
        var resSec = win.sourceToResultTime(mainPlayer.position / 1000.0)
        var localT = resSec - win.musicOffset
        var mLen = win.musicClipLen
        if (localT >= -0.04 && localT < mLen - 0.02) {
            var baseVol = Math.max(0.0, Math.min(1.5, Number(musicCfg.volume !== undefined ? musicCfg.volume : 0.35)))
            var fi = Math.min(Number(musicCfg.fade_in !== undefined ? musicCfg.fade_in : 0.5), mLen * 0.45)
            var fo = Math.min(Number(musicCfg.fade_out !== undefined ? musicCfg.fade_out : 1.0), mLen * 0.45)
            var gain = 1.0
            if (fi > 0.02 && localT < fi) gain *= Math.max(0.0, localT / fi)
            if (fo > 0.02 && (mLen - localT) < fo) gain *= Math.max(0.0, (mLen - localT) / fo)
            musicPreviewAudioOut.volume = baseVol * gain

            var songSpan = Math.max(0.2, win.musicTrackDur - win.musicTrimStart)
            var songPos = win.musicLoop
                ? (win.musicTrimStart + (Math.max(0, localT) % songSpan))
                : (win.musicTrimStart + Math.max(0, localT))
            var targetMs = Math.max(0, Math.round(songPos * 1000))
            if (mainPlayer.playbackState === MediaPlayer.PlayingState) {
                if (musicPreviewPlayer.playbackState !== MediaPlayer.PlayingState) {
                    musicPreviewPlayer.position = targetMs
                    musicPreviewPlayer.play()
                } else if (forceSeek || Math.abs(musicPreviewPlayer.position - targetMs) > 450) {
                    musicPreviewPlayer.position = targetMs
                }
            } else {
                if (musicPreviewPlayer.playbackState === MediaPlayer.PlayingState) musicPreviewPlayer.pause()
                if (forceSeek) musicPreviewPlayer.position = targetMs
            }
        } else {
            if (musicPreviewPlayer.playbackState === MediaPlayer.PlayingState) musicPreviewPlayer.pause()
        }
    }

    function stopMusicAudition() {
        musicAuditionPlayer.stop()
        win.auditionTrackId = ""
    }

    function toggleMusicAudition(track) {
        if (!track) return
        var tid = String(track.id || "")
        if (win.auditionTrackId === tid && musicAuditionPlayer.playbackState === MediaPlayer.PlayingState) {
            win.stopMusicAudition()
            return
        }
        win.pauseAllPlayers()
        var src = (track.downloaded && track.file_path) ? ("file://" + track.file_path) : String(track.stream_url || "")
        if (!src) return
        musicAuditionPlayer.stop()
        musicAuditionPlayer.source = src
        win.auditionTrackId = tid
        musicAuditionPlayer.play()
    }

    function openMusicBrowser() {
        win.pauseAllPlayers()
        studio.refreshDownloadedMusic()
        musicDialog.open()
        if (win.musicBrowserTab === "search" && (studio.musicResults || []).length === 0 && !studio.musicSearching) {
            var q = win.musicLastQuery || "lofi"
            musicSearchField.text = q
            studio.searchMusic(q, win.musicLicenseFilter, 1)
        }
    }

    function syncSecondaryPlayers(forceAudio) {
        var posMs = mainPlayer.position
        if (webcamVisible && webcamPlayer.playbackState !== MediaPlayer.StoppedState) {
            var offset = Number(wcCfg.sync_offset || 0)
            var targetMs = Math.max(0, Math.round((posMs / 1000.0 - offset) * 1000))
            if (Math.abs(webcamPlayer.position - targetMs) > 160) webcamPlayer.position = targetMs
        }
        // Only re-seek audio on explicit play/scrub or large drift (>600ms) so audio never crackles!
        if (studio.previewAudioUrl.length > 0 && audioPreviewPlayer.playbackState !== MediaPlayer.StoppedState) {
            if (forceAudio || Math.abs(audioPreviewPlayer.position - posMs) > 600) {
                audioPreviewPlayer.position = posMs
            }
        }
        syncMusicPlayer(forceAudio)
    }

    function keptSegments() {
        var ts = trimStart, te = trimEnd
        if (te <= ts) return [{start: ts, end: te, outStart: 0, outEnd: 0}]
        var cuts = (cutsList || []).slice().sort(function(a, b) { return a.start - b.start })
        var merged = []
        for (var i = 0; i < cuts.length; i++) {
            var s = Math.max(ts, Math.min(te, Number(cuts[i].start || 0)))
            var e = Math.max(ts, Math.min(te, Number(cuts[i].end || 0)))
            if (e - s >= 0.05) {
                if (merged.length > 0 && s <= merged[merged.length - 1].end + 0.01) {
                    merged[merged.length - 1].end = Math.max(merged[merged.length - 1].end, e)
                } else {
                    merged.push({start: s, end: e})
                }
            }
        }
        var kept = []
        var cur = ts, outCur = 0
        for (var j = 0; j < merged.length; j++) {
            if (merged[j].start - cur >= 0.05) {
                var d = merged[j].start - cur
                kept.push({start: cur, end: merged[j].start, outStart: outCur, outEnd: outCur + d})
                outCur += d
            }
            cur = Math.max(cur, merged[j].end)
        }
        if (te - cur >= 0.05) {
            var d2 = te - cur
            kept.push({start: cur, end: te, outStart: outCur, outEnd: outCur + d2})
        }
        return kept.length > 0 ? kept : [{start: ts, end: te, outStart: 0, outEnd: Math.max(0.1, te - ts)}]
    }

    function effectiveDuration() {
        var ks = keptSegments()
        return Math.max(0.1, ks[ks.length - 1].outEnd)
    }

    function sourceToResultTime(srcSec) {
        var ks = keptSegments()
        for (var i = 0; i < ks.length; i++) {
            if (srcSec <= ks[i].end) {
                if (srcSec < ks[i].start) return ks[i].outStart
                return ks[i].outStart + (srcSec - ks[i].start)
            }
        }
        return ks[ks.length - 1].outEnd
    }

    function resultToSourceTime(resSec) {
        var ks = keptSegments()
        var r = Math.max(0, resSec)
        for (var i = 0; i < ks.length; i++) {
            if (r <= ks[i].outEnd + 0.0001) {
                return ks[i].start + Math.max(0, r - ks[i].outStart)
            }
        }
        return ks[ks.length - 1].end
    }

    function nextPlayablePos(sec) {
        if (timelineMode === "original") return Math.max(0, Math.min(clipDuration, sec))
        var p = Math.max(trimStart, Math.min(trimEnd, sec))
        var cuts = (cutsList || []).slice().sort(function(a, b) { return a.start - b.start })
        for (var i = 0; i < cuts.length; i++) {
            var cs = Number(cuts[i].start || 0), ce = Number(cuts[i].end || 0)
            if (p >= cs - 0.02 && p < ce - 0.02) p = ce
        }
        return Math.min(trimEnd, p)
    }

    function addCutAtPlayhead() {
        if (!hasActiveClip || trimEnd - trimStart < 0.8) return
        var cur = Math.max(trimStart, Math.min(trimEnd, mainPlayer.position / 1000.0))
        var span = Math.min(4.0, Math.max(0.8, (trimEnd - trimStart) * 0.12))
        var s = Math.max(trimStart + 0.05, Math.min(trimEnd - span - 0.05, cur))
        var e = Math.min(trimEnd - 0.05, s + span)
        if (e - s < 0.25) return
        var next = (cutsList || []).slice()
        next.push({start: Number(s.toFixed(2)), end: Number(e.toFixed(2))})
        next.sort(function(a, b) { return a.start - b.start })
        win.patchProject({cuts: next})
    }

    function updateCut(idx, newStart, newEnd) {
        var next = (cutsList || []).slice()
        if (idx < 0 || idx >= next.length) return
        var s = Math.max(trimStart, Math.min(trimEnd - 0.2, newStart))
        var e = Math.max(s + 0.2, Math.min(trimEnd, newEnd))
        next[idx] = {start: Number(s.toFixed(2)), end: Number(e.toFixed(2))}
        next.sort(function(a, b) { return a.start - b.start })
        win.patchProject({cuts: next})
    }

    function removeCut(idx) {
        var next = (cutsList || []).slice()
        if (idx < 0 || idx >= next.length) return
        next.splice(idx, 1)
        win.patchProject({cuts: next})
    }

    function pauseAllPlayers() {
        cutResumeTimer.stop()
        mainPlayer.playbackRate = 1.0
        mainPlayer.pause(); webcamPlayer.pause(); audioPreviewPlayer.pause(); musicPreviewPlayer.pause()
        win.cutSkipTarget = -1
    }

    function togglePlay() {
        if (!hasActiveClip) return
        if (mainPlayer.playbackState === MediaPlayer.PlayingState) {
            pauseAllPlayers()
        } else {
            win.stopMusicAudition()
            var cur = mainPlayer.position / 1000.0
            if (timelineMode === "original") {
                if (cur >= clipDuration - 0.06) cur = 0
            } else {
                if (cur < trimStart - 0.02 || cur >= trimEnd - 0.06) cur = trimStart
                cur = nextPlayablePos(cur)
                if (cur >= trimEnd - 0.06) cur = nextPlayablePos(trimStart)
            }
            win.cutSkipTarget = -1
            win.lastCutJumpMs = Date.now()
            mainPlayer.position = Math.round(cur * 1000)
            syncSecondaryPlayers(true)
            mainPlayer.play()
            if (webcamVisible) webcamPlayer.play()
            if (studio.previewAudioUrl.length > 0) audioPreviewPlayer.play()
            syncMusicPlayer(true)
        }
    }

    function seekTo(seconds, allowOutsideTrim) {
        var allowOut = Boolean(allowOutsideTrim) || timelineMode === "original"
        var lo = allowOut ? 0 : trimStart
        var hi = allowOut ? clipDuration : trimEnd
        var clamped = Math.max(lo, Math.min(hi, seconds))
        win.cutSkipTarget = -1
        mainPlayer.position = Math.round(clamped * 1000)
        syncSecondaryPlayers(true)
    }

    function formatCaptionSegmentHtml(seg, rel) {
        var words = seg.words || []
        if (words.length === 0) return (seg.text || "").toUpperCase()
        var out = []
        for (var j = 0; j < words.length; j++) {
            var w = words[j]
            var txt = String(w.word || "").toUpperCase()
            var isHit = (rel !== null) ? (rel >= w.start && rel <= w.end + 0.05) : (j === Math.min(1, words.length - 1))
            if (isHit) {
                out.push("<span style='color:" + (capCfg.highlight_color || "#FFE600") + ";'>" + txt + "</span>")
            } else {
                out.push(txt)
            }
        }
        return out.join(" ")
    }

    function activeCaptionHtml(posSec) {
        if (!capCfg.enabled || !capCfg.segments || capCfg.segments.length === 0) return ""
        var isAbs = capCfg.timebase === "absolute"
        var t = isAbs ? posSec : (posSec - trimStart)
        var segs = capCfg.segments
        for (var i = 0; i < segs.length; i++) {
            var seg = segs[i]
            if (t >= seg.start && t <= seg.end + 0.08) {
                return formatCaptionSegmentHtml(seg, t)
            }
        }
        // Only preview the first caption when paused/stopped so you can position it; stay blank during silent gaps while playing!
        if (mainPlayer.playbackState === MediaPlayer.PlayingState) return ""
        return formatCaptionSegmentHtml(segs[0], null)
    }

    function displayAudioTracks() {
        var raw = activeClip.audio_tracks || [
            {id: "mic", label: "Mic"},
            {id: "discord", label: "Discord"},
            {id: "apps", label: "Game / Other"}
        ]
        var filtered = []
        for (var i = 0; i < raw.length; i++) {
            if (raw[i].id !== "mix") filtered.push(raw[i])
        }
        return filtered.length > 0 ? filtered : raw
    }

    function enabledAudioSummary() {
        var t = audioCfg.tracks || {}
        var list = displayAudioTracks()
        var names = []
        for (var i = 0; i < list.length; i++) if (t[list[i].id]) names.push(list[i].label)
        if (win.musicEnabled) names.push("Music")
        return names.length > 0 ? names.join(" + ") : "Muted"
    }

    function iconForTrack(trackId) {
        if (trackId === "mic") return "mic"
        if (trackId === "discord") return "headphones"
        return "speaker"
    }

    Shortcut { sequence: "Space"; onActivated: if (win.activeView === "editor") win.togglePlay() }
    Shortcut { sequence: "Left"; onActivated: if (win.activeView === "editor") win.seekTo(mainPlayer.position / 1000.0 - 0.1) }
    Shortcut { sequence: "Right"; onActivated: if (win.activeView === "editor") win.seekTo(mainPlayer.position / 1000.0 + 0.1) }
    Shortcut { sequence: "I"; onActivated: if (win.activeView === "editor") win.patchProject({trim_start: Number((mainPlayer.position / 1000.0).toFixed(2))}) }
    Shortcut { sequence: "O"; onActivated: if (win.activeView === "editor") win.patchProject({trim_end: Number((mainPlayer.position / 1000.0).toFixed(2))}) }

    function loadActiveClipMedia() {
        mainPlayer.stop(); webcamPlayer.stop(); audioPreviewPlayer.stop(); musicPreviewPlayer.stop()
        mainPlayer.source = activeClip.screen_path ? ("file://" + activeClip.screen_path) : ""
        if (activeClip.screen_path) {
            mainPlayer.pause()
            mainPlayer.position = Math.round(win.trimStart * 1000)
        }
        webcamPlayer.source = activeClip.webcam_path ? ("file://" + activeClip.webcam_path) : ""
        if (activeClip.webcam_path) webcamPlayer.pause()
        if (studio.previewAudioUrl.length > 0) {
            audioPreviewPlayer.source = studio.previewAudioUrl
            audioPreviewPlayer.position = Math.round(win.trimStart * 1000)
            audioPreviewPlayer.pause()
        }
        if (win.musicEnabled && musicCfg.file_path) {
            musicPreviewPlayer.source = "file://" + musicCfg.file_path
            musicPreviewPlayer.pause()
        } else {
            musicPreviewPlayer.source = ""
        }
    }

    function syncSettingsForm() {
        var s = studio.settings || ({})
        var wc = s.webcam || ({})
        var hk = s.hotkeys || ({})
        spQuick.value = Number(s.quick_clip_seconds || 60)
        spExt.value = Number(s.extended_clip_seconds || 300)
        spRetro.value = Number(s.retro_lookback_seconds || 120)
        spBuf.value = Number(s.replay_seconds || 600)
        swAutoLogin.checked = s.auto_replay_on_login !== false
        settingsView.selMonitor = String(s.monitor || "")
        settingsView.selFps = Number(s.fps || 60)
        settingsView.selCodec = String(s.codec || "hevc")
        settingsView.selQuality = String(s.quality || "very_high")
        fldStorageRoot.text = String((s.disk_uuid ? studio.recordingsRoot : (s.recordings_root || studio.recordingsRoot)) || "")
        spMinFree.value = Number(s.minimum_free_gib || 20)
        settingsView.selMic = String(s.microphone || "screen_studio_mic")
        slAtt.value = Number(s.mic_attenuation_db !== undefined ? s.mic_attenuation_db : 80)
        slVadGate.value = Number(s.mic_vad_threshold !== undefined ? s.mic_vad_threshold : 85)
        swCam.checked = Boolean(wc.enabled)
        settingsView.selWebcam = String(wc.device || "/dev/video0")
        settingsView.selWcSize = String(wc.size || "1920x1080")
        settingsView.selWcFps = Number(wc.fps || 30)
        swCamShare.checked = Boolean(wc.sharing_enabled)
        hkQuick.text = String(hk.clip_quick || "SUPER + Next")
        hkExt.text = String(hk.clip_extended || "SUPER + SHIFT + Next")
        hkRetro.text = String(hk.clip_toggle || "SUPER + Prior")
        hkManual.text = String(hk.record_toggle || "SUPER + Home")
        hkReplay.text = String(hk.replay_toggle || "SUPER + End")
        hkBookmark.text = String(hk.bookmark || "SUPER + Insert")
        hkStudio.text = String(hk.open_studio || "SUPER + SHIFT + R")
        hkStop.text = String(hk.stop || "SUPER + ALT + F12")
    }

    Component.onCompleted: {
        if (win.hasActiveClip) win.loadActiveClipMedia()
        win.syncSettingsForm()
    }

    Connections {
        target: studio
        function onCurrentClipChanged() { win.loadActiveClipMedia() }
        function onPreviewAudioChanged() {
            var wasPlaying = mainPlayer.playbackState === MediaPlayer.PlayingState
            audioPreviewPlayer.stop()
            audioPreviewPlayer.source = studio.previewAudioUrl
            if (studio.previewAudioUrl.length > 0) {
                audioPreviewPlayer.position = mainPlayer.position
                if (wasPlaying) audioPreviewPlayer.play()
                else audioPreviewPlayer.pause()
            }
        }
        function onToastMessage(msg, isErr) { win.toastMsg = msg; win.toastError = isErr; toastTimer.restart() }
        function onExportFinished(outPath, summary) { win.lastExportPath = outPath }
        function onProjectChanged() { win.syncMusicPlayer(true) }
        function onMusicTrackApplied() {
            win.stopMusicAudition()
            musicDialog.close()
            win.timelineMode = "result"
            win.syncMusicPlayer(true)
        }
    }

    Timer { id: toastTimer; interval: 4500; onTriggered: win.toastMsg = "" }

    Timer {
        id: cutResumeTimer
        interval: 60
        repeat: false
        onTriggered: {
            if (win.cutSkipTarget <= 0) return
            mainPlayer.play()
            if (win.webcamVisible) webcamPlayer.play()
            if (studio.previewAudioUrl.length > 0) audioPreviewPlayer.play()
            win.syncMusicPlayer(true)
        }
    }

    MediaDevices { id: mediaDevices }

    // Video player (audio muted — dedicated audioPreviewPlayer plays the live per-channel mix!)
    MediaPlayer {
        id: mainPlayer
        audioOutput: AudioOutput { device: mediaDevices.defaultAudioOutput; volume: 0.0 }
        videoOutput: gameVideoOut
        onPositionChanged: {
            if (playbackState !== MediaPlayer.PlayingState) return
            var posSec = position / 1000.0

            // Original mode plays the full unedited recording cleanly
            if (win.timelineMode === "original") {
                syncSecondaryPlayers(false)
                return
            }

            // If we just completed a pause->seek->resume cut jump, ignore stale positions until past cutSkipTarget
            if (win.cutSkipTarget > 0) {
                if (posSec >= win.cutSkipTarget - 0.06 || (Date.now() - win.lastCutJumpMs > 2500)) {
                    win.cutSkipTarget = -1
                    syncSecondaryPlayers(true)
                }
                return
            }

            // Never play before trimStart
            if (posSec < win.trimStart - 0.08 && (Date.now() - win.lastCutJumpMs > 300)) {
                win.lastCutJumpMs = Date.now()
                position = Math.round(win.trimStart * 1000)
                syncSecondaryPlayers(true)
                return
            }

            // Jump seamlessly over any non-destructive cut region via Pause -> Seek -> Resume
            var cuts = win.cutsList || []
            for (var i = 0; i < cuts.length; i++) {
                var cs = Number(cuts[i].start || 0), ce = Number(cuts[i].end || 0)
                if (posSec >= cs - 0.02 && posSec < ce - 0.05) {
                    if (ce >= win.trimEnd - 0.05) {
                        win.pauseAllPlayers()
                        position = Math.round(win.trimEnd * 1000)
                        syncSecondaryPlayers(true)
                    } else {
                        win.lastCutJumpMs = Date.now()
                        win.cutSkipTarget = ce
                        var targetMs = Math.round((ce + 0.04) * 1000)
                        mainPlayer.pause()
                        webcamPlayer.pause()
                        audioPreviewPlayer.pause()
                        musicPreviewPlayer.pause()
                        mainPlayer.position = targetMs
                        audioPreviewPlayer.position = targetMs
                        if (win.webcamVisible) {
                            var off = Number(wcCfg.sync_offset || 0)
                            webcamPlayer.position = Math.max(0, Math.round((ce + 0.04 - off) * 1000))
                        }
                        cutResumeTimer.restart()
                    }
                    return
                }
            }

            // Stop cleanly at trimEnd (never play past trimmed section)
            if (posSec >= win.trimEnd - 0.04) {
                win.pauseAllPlayers()
                position = Math.round(win.trimEnd * 1000)
                syncSecondaryPlayers(true)
                return
            }
            syncSecondaryPlayers(false)
        }
        onMediaStatusChanged: {
            if (mediaStatus === MediaPlayer.EndOfMedia) {
                win.pauseAllPlayers()
                position = Math.round((win.timelineMode === "original" ? win.clipDuration : win.trimEnd) * 1000)
                syncSecondaryPlayers(true)
            } else if (mediaStatus === MediaPlayer.LoadedMedia && win.timelineMode !== "original" && win.trimStart > 0.05 && position < Math.round(win.trimStart * 1000)) {
                position = Math.round(win.trimStart * 1000)
                syncSecondaryPlayers(true)
            }
        }
    }

    // Dedicated live multi-track mixed audio preview player (follows default output!)
    MediaPlayer {
        id: audioPreviewPlayer
        audioOutput: AudioOutput { device: mediaDevices.defaultAudioOutput; volume: 1.0 }
    }

    // Dedicated live background music preview player (synced to Result timeline!)
    MediaPlayer {
        id: musicPreviewPlayer
        audioOutput: AudioOutput { id: musicPreviewAudioOut; device: mediaDevices.defaultAudioOutput; volume: 0.35 }
        onMediaStatusChanged: {
            if (mediaStatus === MediaPlayer.EndOfMedia && win.musicLoop && win.musicEnabled && mainPlayer.playbackState === MediaPlayer.PlayingState) {
                position = Math.max(0, Math.round(win.musicTrimStart * 1000))
                play()
            }
        }
    }

    // Audition player for previewing songs inside the Royalty-Free Music Library
    MediaPlayer {
        id: musicAuditionPlayer
        audioOutput: AudioOutput { device: mediaDevices.defaultAudioOutput; volume: 0.75 }
        onMediaStatusChanged: {
            if (mediaStatus === MediaPlayer.EndOfMedia) win.auditionTrackId = ""
        }
    }

    MediaPlayer {
        id: webcamPlayer
        videoOutput: wcCfg.mode === "split" ? splitWebcamOut : floatWebcamOut
    }

    ColumnLayout {
        anchors.fill: parent; spacing: 0

        // ==================== TOP HEADER ====================
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 60; color: win.bgBase
            Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: win.borderSubtle }

            Item {
                anchors.fill: parent; anchors.leftMargin: 22; anchors.rightMargin: 22

                RowLayout {
                    anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; spacing: 12
                    Rectangle {
                        width: 24; height: 24; radius: 6; color: "transparent"; border.color: win.accent; border.width: 2.5
                        Rectangle { anchors.centerIn: parent; width: 8; height: 8; radius: 2; color: win.accent }
                    }
                    Text { text: "Screen Studio"; color: win.textPrimary; font.family: win.uiFont; font.pixelSize: 16; font.bold: true }

                    Rectangle {
                        radius: 14; color: capPillMa.containsMouse ? win.bgCardHover : win.bgCard
                        border.color: win.borderSubtle; border.width: 1
                        implicitHeight: 28; implicitWidth: capRow.implicitWidth + 20
                        RowLayout {
                            id: capRow; anchors.centerIn: parent; spacing: 7
                            Rectangle { width: 7; height: 7; radius: 4; color: studio.captureStatus.running ? (studio.captureStatus.mode === "replay" ? win.success : win.danger) : win.textMuted }
                            Text {
                                text: studio.captureStatus.running
                                    ? (studio.captureStatus.mode === "replay" ? ("Buffer Ready · " + Math.round(studio.captureStatus.buffered_seconds || 0) + "s") : "Recording Live")
                                    : "Capture Off · Start"
                                color: win.textMuted; font.family: win.uiFont; font.pixelSize: 12
                            }
                        }
                        MouseArea { id: capPillMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: studio.triggerCaptureAction(studio.captureStatus.running ? "clip-quick" : "buffer-on") }
                    }
                }

                Rectangle {
                    anchors.centerIn: parent; height: 36; width: 288; radius: 10
                    color: win.bgCard; border.color: win.borderSubtle; border.width: 1
                    RowLayout {
                        anchors.fill: parent; anchors.margins: 3; spacing: 3
                        Repeater {
                            model: [
                                {id: "settings", label: "Settings"},
                                {id: "library", label: "Library"},
                                {id: "editor", label: "Editor"}
                            ]
                            delegate: Rectangle {
                                Layout.fillWidth: true; Layout.fillHeight: true; radius: 7
                                readonly property bool isAct: win.activeView === modelData.id
                                color: isAct ? win.bgCardHover : (navMa.containsMouse ? "#12FFFFFF" : "transparent")
                                border.color: isAct ? win.borderStrong : "transparent"; border.width: 1
                                Text { anchors.centerIn: parent; text: modelData.label; color: isAct ? win.textPrimary : win.textMuted; font.family: win.uiFont; font.pixelSize: 13; font.bold: isAct }
                                MouseArea {
                                    id: navMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        win.activeView = modelData.id
                                        if (modelData.id === "library") studio.refreshLibrary()
                                        else if (modelData.id === "settings") {
                                            win.syncSettingsForm()
                                            studio.refreshSystemDevices()
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                RowLayout {
                    anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 10
                    StudioButton {
                        text: studio.busyText ? studio.busyText : "Export MP4"; variant: "primary"
                        enabled: win.hasActiveClip && !studio.busyText; implicitHeight: 36; implicitWidth: 120; fontSize: 13
                        onClicked: {
                            var cp = proj.export_preset || "high_quality"
                            if (cp !== "high_quality" && cp !== "discord_25mb" && cp !== "discord_10mb") cp = "high_quality"
                            win.selectedExportPreset = cp
                            exportNameField.text = activeClip.clip_id + "_" + win.aspectRatio.replace(":", "x") + ".mp4"
                            exportDialog.open()
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: studio.exportProgress > 0 ? 3 : 0
            color: win.bgCard; visible: studio.exportProgress > 0
            Rectangle { height: parent.height; width: parent.width * studio.exportProgress; color: win.accent }
        }

        // ==================== VIEW 0: FULL-PAGE SETTINGS TAB ====================
        ScrollView {
            id: settingsView
            visible: win.activeView === "settings"
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true
            contentWidth: availableWidth
            contentHeight: setPageItem.height
            ScrollBar.vertical.policy: ScrollBar.AsNeeded

            property string selMonitor: ""
            property int selFps: 60
            property string selCodec: "hevc"
            property string selQuality: "very_high"
            property string selMic: "screen_studio_mic"
            property string selWebcam: "/dev/video0"
            property string selWcSize: "1920x1080"
            property int selWcFps: 30

            function labelFor(list, idVal, fallback) {
                var arr = list || []
                for (var i = 0; i < arr.length; i++) {
                    if (arr[i].id === idVal) return arr[i].label
                }
                return fallback || idVal
            }

            Item {
                id: setPageItem
                width: settingsView.availableWidth
                height: setPageCol.implicitHeight + 56

                ColumnLayout {
                    id: setPageCol
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.top: parent.top; anchors.topMargin: 28
                    width: Math.min(parent.width - 56, 1180)
                    spacing: 20

                    // Header row
                    RowLayout {
                        Layout.fillWidth: true; spacing: 10
                        Text { text: "Settings"; color: win.textPrimary; font.family: win.uiFont; font.pixelSize: 22; font.bold: true }
                        Rectangle {
                            radius: 7; color: win.bgCard; border.color: win.borderSubtle; implicitHeight: 26; implicitWidth: thBadge.implicitWidth + 16
                            Text { id: thBadge; anchors.centerIn: parent; text: "Omarchy · " + (th.name || "default"); color: win.textMuted; font.pixelSize: 11 }
                        }
                        Item { Layout.fillWidth: true }
                        StudioButton { iconName: "refresh"; text: "Refresh Devices"; implicitHeight: 34; onClicked: studio.refreshSystemDevices() }
                        StudioButton {
                            text: "Save & Apply"; variant: "primary"; implicitHeight: 34; fontSize: 13
                            onClicked: {
                                studio.updateSettings(JSON.stringify({
                                    quick_clip_seconds: spQuick.value,
                                    extended_clip_seconds: spExt.value,
                                    retro_lookback_seconds: spRetro.value,
                                    replay_seconds: spBuf.value,
                                    auto_replay_on_login: swAutoLogin.checked,
                                    monitor: settingsView.selMonitor,
                                    fps: settingsView.selFps,
                                    codec: settingsView.selCodec,
                                    quality: settingsView.selQuality,
                                    recordings_root: fldStorageRoot.text.trim(),
                                    minimum_free_gib: spMinFree.value,
                                    microphone: settingsView.selMic,
                                    mic_attenuation_db: Math.round(slAtt.value),
                                    mic_vad_threshold: Math.round(slVadGate.value),
                                    webcam: {
                                        enabled: swCam.checked,
                                        device: settingsView.selWebcam,
                                        size: settingsView.selWcSize,
                                        fps: settingsView.selWcFps,
                                        sharing_enabled: swCamShare.checked
                                    }
                                }))
                            }
                        }
                    }

                    // 2-column Bento Settings Grid
                    GridLayout {
                        Layout.fillWidth: true
                        columns: setPageCol.width >= 820 ? 2 : 1
                        rowSpacing: 20; columnSpacing: 20

                        // ---- CARD 1: CLIP & BUFFER TIMING ----
                        Rectangle {
                            Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                            implicitHeight: cTim.implicitHeight + 44
                            radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                            ColumnLayout {
                                id: cTim; anchors.fill: parent; anchors.margins: 22; spacing: 14
                                Text { text: "Clip & Buffer Timing"; color: win.accent; font.pixelSize: 14; font.bold: true }

                                GridLayout {
                                    columns: 2; Layout.fillWidth: true; rowSpacing: 12; columnSpacing: 14
                                    Text { text: "Quick Clip Duration"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    StudioStepper { id: spQuick; from: 15; to: 300; stepSize: 15; value: 60 }
                                    Text { text: "Extended Clip Duration"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    StudioStepper { id: spExt; from: 60; to: 600; stepSize: 30; value: 300 }
                                    Text { text: "Retro + Continue Lookback"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    StudioStepper { id: spRetro; from: 30; to: 600; stepSize: 30; value: 120 }
                                    Text { text: "Replay Buffer Length"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    StudioStepper { id: spBuf; from: 120; to: 900; stepSize: 60; value: 600 }
                                }

                                Rectangle { Layout.fillWidth: true; height: 1; color: win.borderSubtle }
                                RowLayout {
                                    Layout.fillWidth: true
                                    Text { text: "Auto-start Replay Buffer on Login"; color: win.textMuted; font.pixelSize: 12; Layout.fillWidth: true }
                                    StudioSwitch { id: swAutoLogin; checked: true; onToggled: function(v) { checked = v } }
                                }
                            }
                        }

                        // ---- CARD 2: CAPTURE QUALITY & STORAGE ----
                        Rectangle {
                            Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                            implicitHeight: cQual.implicitHeight + 44
                            radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                            ColumnLayout {
                                id: cQual; anchors.fill: parent; anchors.margins: 22; spacing: 14
                                Text { text: "Capture Quality & Storage"; color: win.accent; font.pixelSize: 14; font.bold: true }

                                // Monitor selector dropdown
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 12
                                    Text { text: "Monitor"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 86 }
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: 32; radius: 8
                                        color: monMa.containsMouse ? win.bgCardHover : win.bgCard
                                        border.color: monPop.opened ? win.accent : win.borderSubtle
                                        RowLayout {
                                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 8
                                            Text { text: settingsView.labelFor(studio.availableMonitors, settingsView.selMonitor, settingsView.selMonitor || "Auto (Primary Monitor)"); color: win.textPrimary; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                            VectorIcon { name: "chev_down"; iconColor: win.textMuted; implicitWidth: 12; implicitHeight: 12 }
                                        }
                                        MouseArea { id: monMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (monPop.opened) monPop.close(); else monPop.open() }
                                        Popup {
                                            id: monPop; y: parent.height + 4; width: parent.width; padding: 4
                                            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                                            implicitHeight: Math.min(200, monCol.implicitHeight + 8)
                                            background: Rectangle { radius: 8; color: win.bgPanel; border.color: win.accent; border.width: 1 }
                                            ColumnLayout {
                                                id: monCol; width: parent.width; spacing: 2
                                                Repeater {
                                                    model: studio.availableMonitors
                                                    delegate: Rectangle {
                                                        Layout.fillWidth: true; implicitHeight: 28; radius: 5
                                                        color: mmMa.containsMouse ? win.accentSoft : "transparent"
                                                        Text { anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.leftMargin: 8; anchors.right: parent.right; anchors.rightMargin: 8; elide: Text.ElideRight; text: modelData.label; color: settingsView.selMonitor === modelData.id ? win.accent : win.textPrimary; font.pixelSize: 11 }
                                                        MouseArea { id: mmMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { settingsView.selMonitor = modelData.id; monPop.close() } }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                // FPS & Codec
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    Text { text: "FPS"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 86 }
                                    Repeater {
                                        model: [30, 60, 120]
                                        delegate: StudioButton { text: modelData + " fps"; implicitHeight: 28; fontSize: 11; active: settingsView.selFps === modelData; onClicked: settingsView.selFps = modelData }
                                    }
                                    Item { Layout.fillWidth: true }
                                    Repeater {
                                        model: [{id: "hevc", label: "HEVC"}, {id: "h264", label: "H.264"}]
                                        delegate: StudioButton { text: modelData.label; implicitHeight: 28; fontSize: 11; active: settingsView.selCodec === modelData.id; onClicked: settingsView.selCodec = modelData.id }
                                    }
                                }

                                // Quality
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    Text { text: "Quality"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 86 }
                                    Repeater {
                                        model: [{id: "medium", label: "Medium"}, {id: "high", label: "High"}, {id: "very_high", label: "Very High"}]
                                        delegate: StudioButton { text: modelData.label; implicitHeight: 28; fontSize: 11; active: settingsView.selQuality === modelData.id; onClicked: settingsView.selQuality = modelData.id }
                                    }
                                }

                                Rectangle { Layout.fillWidth: true; height: 1; color: win.borderSubtle }

                                // Storage Root
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    Text { text: "Storage"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 86 }
                                    TextField {
                                        id: fldStorageRoot; Layout.fillWidth: true; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11
                                        enabled: !(studio.settings.disk_uuid && String(studio.settings.disk_uuid).length > 0)
                                        selectionColor: win.accent; selectedTextColor: win.accentText
                                        background: Rectangle { radius: 8; color: win.bgCard; border.color: fldStorageRoot.activeFocus ? win.accent : win.borderSubtle }
                                        HoverHandler { cursorShape: Qt.IBeamCursor }
                                    }
                                    StudioButton { text: "Open"; implicitHeight: 32; fontSize: 11; onClicked: studio.openFolder(studio.storageInfo.root || studio.recordingsRoot) }
                                }

                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    Text {
                                        text: (studio.storageInfo.free_gib ? (studio.storageInfo.free_gib + " GiB free") : "Storage ready")
                                            + (studio.settings.disk_uuid ? " · Pinned HDD" : "")
                                        color: win.textMuted; font.pixelSize: 11; Layout.fillWidth: true
                                    }
                                    Text { text: "Min Free"; color: win.textMuted; font.pixelSize: 11 }
                                    StudioStepper { id: spMinFree; from: 5; to: 100; stepSize: 5; suffix: " GiB"; implicitWidth: 124; implicitHeight: 28; value: 20 }
                                }
                            }
                        }

                        // ---- CARD 3: MICROPHONE & WEBCAM ----
                        Rectangle {
                            Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                            implicitHeight: cDev.implicitHeight + 44
                            radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                            ColumnLayout {
                                id: cDev; anchors.fill: parent; anchors.margins: 22; spacing: 14
                                Text { text: "Microphone & Webcam"; color: win.accent; font.pixelSize: 14; font.bold: true }

                                // Mic picker
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 12
                                    Text { text: "Microphone"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 86 }
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: 32; radius: 8
                                        color: micMa.containsMouse ? win.bgCardHover : win.bgCard
                                        border.color: micPop.opened ? win.accent : win.borderSubtle
                                        RowLayout {
                                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 8
                                            Text { text: settingsView.labelFor(studio.availableMics, settingsView.selMic, settingsView.selMic); color: win.textPrimary; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                            VectorIcon { name: "chev_down"; iconColor: win.textMuted; implicitWidth: 12; implicitHeight: 12 }
                                        }
                                        MouseArea { id: micMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (micPop.opened) micPop.close(); else micPop.open() }
                                        Popup {
                                            id: micPop; y: parent.height + 4; width: parent.width; padding: 4
                                            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                                            implicitHeight: Math.min(200, micCol.implicitHeight + 8)
                                            background: Rectangle { radius: 8; color: win.bgPanel; border.color: win.accent; border.width: 1 }
                                            ColumnLayout {
                                                id: micCol; width: parent.width; spacing: 2
                                                Repeater {
                                                    model: studio.availableMics
                                                    delegate: Rectangle {
                                                        Layout.fillWidth: true; implicitHeight: 28; radius: 5
                                                        color: miMa.containsMouse ? win.accentSoft : "transparent"
                                                        Text { anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.leftMargin: 8; anchors.right: parent.right; anchors.rightMargin: 8; elide: Text.ElideRight; text: modelData.label; color: settingsView.selMic === modelData.id ? win.accent : win.textPrimary; font.pixelSize: 11 }
                                                        MouseArea { id: miMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { settingsView.selMic = modelData.id; micPop.close() } }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true; spacing: 10
                                    Text { text: "Noise Filter (" + Math.round(slAtt.value) + " dB)"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 145 }
                                    StudioSlider { id: slAtt; Layout.fillWidth: true; from: 12; to: 100; stepSize: 4; value: 80 }
                                }

                                RowLayout {
                                    Layout.fillWidth: true; spacing: 10
                                    Text { text: "Noise Gate VAD (" + Math.round(slVadGate.value) + "%)"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 145 }
                                    StudioSlider { id: slVadGate; Layout.fillWidth: true; from: 0; to: 99; stepSize: 1; value: 85 }
                                }

                                Rectangle { Layout.fillWidth: true; height: 1; color: win.borderSubtle }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Text { text: "Webcam Always-On with Replay Buffer"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    StudioSwitch { id: swCam; checked: true; onToggled: function(v) { checked = v } }
                                }

                                // Physical webcam picker (metadata & virtual loopback outputs filtered out)
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 12
                                    Text { text: "Physical Cam"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 86 }
                                    Rectangle {
                                        Layout.fillWidth: true; implicitHeight: 32; radius: 8
                                        color: wcmMa.containsMouse ? win.bgCardHover : win.bgCard
                                        border.color: wcmPop.opened ? win.accent : win.borderSubtle
                                        RowLayout {
                                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 8
                                            Text { text: settingsView.labelFor(studio.availableWebcams, settingsView.selWebcam, settingsView.selWebcam); color: win.textPrimary; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                            VectorIcon { name: "chev_down"; iconColor: win.textMuted; implicitWidth: 12; implicitHeight: 12 }
                                        }
                                        MouseArea { id: wcmMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (wcmPop.opened) wcmPop.close(); else wcmPop.open() }
                                        Popup {
                                            id: wcmPop; y: parent.height + 4; width: parent.width; padding: 4
                                            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                                            implicitHeight: Math.min(200, wcmCol.implicitHeight + 8)
                                            background: Rectangle { radius: 8; color: win.bgPanel; border.color: win.accent; border.width: 1 }
                                            ColumnLayout {
                                                id: wcmCol; width: parent.width; spacing: 2
                                                Repeater {
                                                    model: studio.availableWebcams
                                                    delegate: Rectangle {
                                                        Layout.fillWidth: true; implicitHeight: 28; radius: 5
                                                        color: wcItemMa.containsMouse ? win.accentSoft : "transparent"
                                                        Text { anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.leftMargin: 8; anchors.right: parent.right; anchors.rightMargin: 8; elide: Text.ElideRight; text: modelData.label; color: settingsView.selWebcam === modelData.id ? win.accent : win.textPrimary; font.pixelSize: 11 }
                                                        MouseArea { id: wcItemMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { settingsView.selWebcam = modelData.id; wcmPop.close() } }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    Text { text: "Cam Mode"; color: win.textMuted; font.pixelSize: 12; Layout.preferredWidth: 86 }
                                    Repeater {
                                        model: ["1920x1080", "1280x720"]
                                        delegate: StudioButton { text: modelData; implicitHeight: 28; fontSize: 11; active: settingsView.selWcSize === modelData; onClicked: settingsView.selWcSize = modelData }
                                    }
                                    Item { Layout.fillWidth: true }
                                    Repeater {
                                        model: [30, 60]
                                        delegate: StudioButton { text: modelData + " fps"; implicitHeight: 28; fontSize: 11; active: settingsView.selWcFps === modelData; onClicked: settingsView.selWcFps = modelData }
                                    }
                                }

                                // Shared Camera Broker sub-card for clear spacing & hierarchy
                                Rectangle {
                                    Layout.fillWidth: true; Layout.topMargin: 2
                                    implicitHeight: brokerRow.implicitHeight + 24
                                    radius: 10; color: win.bgCard; border.color: win.borderSubtle; border.width: 1

                                    RowLayout {
                                        id: brokerRow; anchors.fill: parent; anchors.margins: 12; spacing: 12
                                        ColumnLayout {
                                            Layout.fillWidth: true; spacing: 4
                                            Text { text: "Shared Camera Broker (v4l2loopback)"; color: win.textPrimary; font.pixelSize: 12; font.bold: true }
                                            Text {
                                                Layout.fillWidth: true; wrapMode: Text.WordWrap
                                                text: {
                                                    var wc = (studio.settings || {}).webcam || {}
                                                    var dDev = String(wc.discord_device || "/dev/video10").replace("/dev/", "")
                                                    var rDev = String(wc.recording_device || "/dev/video11").replace("/dev/", "")
                                                    return swCamShare.checked
                                                        ? ("Splits physical cam → Discord (" + dDev + ") & Recorder (" + rDev + ")")
                                                        : "Records directly from the selected physical webcam"
                                                }
                                                color: win.textMuted; font.pixelSize: 11
                                            }
                                        }
                                        StudioSwitch { id: swCamShare; checked: false; onToggled: function(v) { checked = v } }
                                    }
                                }
                            }
                        }

                        // ---- CARD 4: HYPRLAND HOTKEYS ----
                        Rectangle {
                            Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                            implicitHeight: cHk.implicitHeight + 44
                            radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                            ColumnLayout {
                                id: cHk; anchors.fill: parent; anchors.margins: 22; spacing: 14

                                RowLayout {
                                    Layout.fillWidth: true
                                    Text { text: "Hyprland Hotkeys"; color: win.accent; font.pixelSize: 14; font.bold: true }
                                    Item { Layout.fillWidth: true }
                                    StudioButton {
                                        text: "Apply Hotkeys"; implicitHeight: 28; fontSize: 11; active: true
                                        onClicked: {
                                            studio.saveHotkeys(JSON.stringify({
                                                clip_quick: hkQuick.text.trim(),
                                                clip_extended: hkExt.text.trim(),
                                                clip_toggle: hkRetro.text.trim(),
                                                record_toggle: hkManual.text.trim(),
                                                replay_toggle: hkReplay.text.trim(),
                                                bookmark: hkBookmark.text.trim(),
                                                open_studio: hkStudio.text.trim(),
                                                stop: hkStop.text.trim()
                                            }))
                                        }
                                    }
                                }

                                GridLayout {
                                    columns: 2; Layout.fillWidth: true; rowSpacing: 10; columnSpacing: 12

                                    Text { text: "Quick Clip"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkQuick; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkQuick.activeFocus ? win.accent : win.borderSubtle } }

                                    Text { text: "Extended Clip"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkExt; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkExt.activeFocus ? win.accent : win.borderSubtle } }

                                    Text { text: "Retro + Continue"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkRetro; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkRetro.activeFocus ? win.accent : win.borderSubtle } }

                                    Text { text: "Manual Record"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkManual; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkManual.activeFocus ? win.accent : win.borderSubtle } }

                                    Text { text: "Replay On/Off"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkReplay; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkReplay.activeFocus ? win.accent : win.borderSubtle } }

                                    Text { text: "Drop Bookmark"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkBookmark; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkBookmark.activeFocus ? win.accent : win.borderSubtle } }

                                    Text { text: "Open Studio"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkStudio; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkStudio.activeFocus ? win.accent : win.borderSubtle } }

                                    Text { text: "Stop All Capture"; color: win.textPrimary; font.pixelSize: 12; Layout.fillWidth: true }
                                    TextField { id: hkStop; Layout.preferredWidth: 195; implicitHeight: 32; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 11; selectionColor: win.accent; selectedTextColor: win.accentText; background: Rectangle { radius: 7; color: win.bgCard; border.color: hkStop.activeFocus ? win.accent : win.borderSubtle } }
                                }

                                Text {
                                    text: "Writes ~/.config/hypr/screen-studio-bindings.conf"
                                    color: win.textMuted; font.pixelSize: 10
                                }
                            }
                        }

                        // ---- CARD 5: BACKGROUND SERVICES & AI MCP (FULL WIDTH) ----
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.columnSpan: setPageCol.width >= 820 ? 2 : 1
                            implicitHeight: cSvc.implicitHeight + 44
                            radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                            ColumnLayout {
                                id: cSvc; anchors.fill: parent; anchors.margins: 22; spacing: 14

                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    Text { text: "Background Services & AI MCP"; color: win.accent; font.pixelSize: 14; font.bold: true }
                                    Item { Layout.fillWidth: true }
                                    StudioButton { text: "Copy MCP Config"; implicitHeight: 26; fontSize: 11; onClicked: studio.copyMcpConfig() }
                                    StudioButton { text: "Open Log"; implicitHeight: 26; fontSize: 11; variant: "ghost"; onClicked: studio.openFolder(studio.logPath) }
                                    StudioButton { iconName: "refresh"; text: "Restart All"; implicitHeight: 26; fontSize: 11; onClicked: studio.restartService("all") }
                                }

                                Flow {
                                    Layout.fillWidth: true; spacing: 10
                                    Repeater {
                                        model: studio.serviceStatuses
                                        delegate: Rectangle {
                                            implicitHeight: 38; implicitWidth: svcRow.implicitWidth + 20; radius: 9
                                            color: win.bgCard; border.color: modelData.active ? win.borderStrong : win.borderSubtle
                                            RowLayout {
                                                id: svcRow; anchors.centerIn: parent; spacing: 8
                                                Rectangle { width: 8; height: 8; radius: 4; color: modelData.active ? win.success : win.textMuted }
                                                Text { text: modelData.label; color: win.textPrimary; font.pixelSize: 12; font.bold: true }
                                                Text { text: modelData.state; color: win.textMuted; font.family: win.monoFont; font.pixelSize: 10 }
                                                StudioButton { iconName: "refresh"; implicitWidth: 24; implicitHeight: 24; variant: "ghost"; onClicked: studio.restartService(modelData.unit) }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // ==================== VIEW 1: LIBRARY GRID (NO REDUNDANT QUICK CLIP BUTTON) ====================
        Item {
            visible: win.activeView === "library"
            Layout.fillWidth: true; Layout.fillHeight: true

            ColumnLayout {
                anchors.fill: parent; anchors.margins: 24; spacing: 18

                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    Text { text: "Your Clips & Recordings"; color: win.textPrimary; font.family: win.uiFont; font.pixelSize: 20; font.bold: true }
                    Item { Layout.fillWidth: true }
                    Repeater {
                        model: [{id: "all", label: "All"}, {id: "Clips", label: "Clips"}, {id: "Recordings", label: "Recordings"}]
                        delegate: StudioButton { text: modelData.label; implicitHeight: 30; active: win.libraryFilter === modelData.id; onClicked: win.libraryFilter = modelData.id }
                    }
                    StudioButton { text: "Open Folder"; implicitHeight: 30; onClicked: studio.openFolder(studio.recordingsRoot) }
                    StudioButton { iconName: "refresh"; text: "Refresh"; implicitHeight: 30; onClicked: studio.refreshLibrary() }
                }

                GridView {
                    id: libGrid; Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                    cellWidth: Math.max(280, Math.floor(width / Math.max(1, Math.floor(width / 300))))
                    cellHeight: 224
                    model: {
                        var out = []
                        for (var i = 0; i < studio.clips.length; i++) {
                            var item = studio.clips[i]
                            if (win.libraryFilter === "all" || item.folder === win.libraryFilter) out.push(item)
                        }
                        return out
                    }

                    delegate: Item {
                        width: libGrid.cellWidth; height: libGrid.cellHeight
                        Rectangle {
                            anchors.fill: parent; anchors.margins: 8; radius: 12
                            readonly property bool selected: activeClip.clip_id === modelData.clip_id
                            color: libCardMa.containsMouse ? win.bgCardHover : win.bgCard
                            border.color: selected ? win.accent : (libCardMa.containsMouse ? win.borderStrong : win.borderSubtle)
                            border.width: selected ? 2 : 1

                            ColumnLayout {
                                anchors.fill: parent; anchors.margins: 10; spacing: 8
                                Rectangle {
                                    Layout.fillWidth: true; Layout.fillHeight: true; radius: 8; color: win.bgBase; clip: true
                                    Image { anchors.fill: parent; source: modelData.thumbnail ? ("file://" + modelData.thumbnail) : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true }
                                    Rectangle {
                                        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 6
                                        radius: 5; color: "#CC000000"; width: lDur.implicitWidth + 10; height: 20
                                        Text { id: lDur; anchors.centerIn: parent; text: win.fmtClock(modelData.duration_seconds); color: "#FFFFFF"; font.family: win.monoFont; font.pixelSize: 11; font.bold: true }
                                    }
                                    RowLayout {
                                        anchors.left: parent.left; anchors.top: parent.top; anchors.margins: 6; spacing: 4
                                        Rectangle { radius: 4; color: "#CC000000"; width: lt1.implicitWidth + 10; height: 19; Text { id: lt1; anchors.centerIn: parent; text: modelData.folder === "Clips" ? "CLIP" : "REC"; color: win.accent; font.pixelSize: 9; font.bold: true } }
                                        Rectangle { visible: Boolean(modelData.webcam_path); radius: 4; color: "#CC000000"; width: lt2.implicitWidth + 10; height: 19; Text { id: lt2; anchors.centerIn: parent; text: "CAM"; color: win.success; font.pixelSize: 9; font.bold: true } }
                                    }
                                }
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 6
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: 2
                                        Text { Layout.fillWidth: true; text: modelData.clip_id; color: win.textPrimary; font.pixelSize: 12; font.bold: true; elide: Text.ElideMiddle }
                                        Text { text: (modelData.size_bytes / (1024 * 1024)).toFixed(1) + " MB"; color: win.textMuted; font.pixelSize: 11 }
                                    }
                                    Rectangle {
                                        width: 26; height: 26; radius: 6; color: libDelMa.containsMouse ? win.dangerSoft : "transparent"
                                        VectorIcon { anchors.centerIn: parent; name: "close"; iconColor: libDelMa.containsMouse ? win.danger : win.textMuted; implicitWidth: 12; implicitHeight: 12 }
                                        MouseArea { id: libDelMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { win.pendingDeleteClip = modelData; deleteDialog.open() } }
                                    }
                                }
                            }
                            MouseArea { id: libCardMa; anchors.fill: parent; hoverEnabled: true; z: -1; cursorShape: Qt.PointingHandCursor; onClicked: { studio.selectClip(modelData.clip_id); win.activeView = "editor" } }
                        }
                    }
                }
            }
        }

        // ==================== VIEW 2: EDITOR ====================
        ColumnLayout {
            visible: win.activeView === "editor"
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 0

            Item {
                id: editorSplit
                Layout.fillWidth: true; Layout.fillHeight: true
                property real splitFraction: 0.58

                // ---------- LEFT PANE (RESIZABLE): PREVIEW STAGE + TRIM PILL ----------
                Item {
                    id: leftPane
                    anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                    width: Math.max(300, Math.min(parent.width - 380, Math.floor(parent.width * editorSplit.splitFraction)))

                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 18; spacing: 18

                        Item {
                            id: stageArea
                            Layout.fillWidth: true; Layout.fillHeight: true

                            readonly property real targetAr: win.aspectRatio === "9:16" ? (9.0 / 16.0) : (win.aspectRatio === "16:9" ? (16.0 / 9.0) : (3440.0 / 1440.0))
                            readonly property real maxW: Math.max(180, width - 12)
                            readonly property real maxH: Math.max(180, height - 4)
                            readonly property real canvasW: (maxW / maxH > targetAr) ? (maxH * targetAr) : maxW
                            readonly property real canvasH: (maxW / maxH > targetAr) ? maxH : (maxW / targetAr)

                            // Rounded mask for the editor preview canvas (visual only — exported video is always sharp 90°!)
                            Item {
                                id: canvasRoundedMask
                                anchors.fill: canvasFrame
                                layer.enabled: true
                                visible: false
                                Rectangle { anchors.fill: parent; radius: 14; color: "#FFFFFF" }
                            }

                            // Omarchy-themed rounded outer border frame around the canvas (never rendered in export)
                            Rectangle {
                                anchors.fill: canvasFrame
                                anchors.margins: -2
                                radius: 16
                                color: "transparent"
                                border.color: win.accent
                                border.width: 2
                                opacity: 0.72
                                z: 50
                            }

                            Rectangle {
                                id: canvasFrame
                                anchors.centerIn: parent
                                width: stageArea.canvasW; height: stageArea.canvasH
                                radius: 14; color: "#000000"
                                clip: true
                                layer.enabled: true
                                layer.effect: MultiEffect {
                                    maskEnabled: true
                                    maskSource: canvasRoundedMask
                                }

                                readonly property bool isSplit: win.webcamVisible && wcCfg.mode === "split"
                                readonly property real splitRatio: Math.max(0.15, Math.min(0.65, Number(wcCfg.split_ratio || 0.35)))
                                readonly property real splitTopH: isSplit ? height * splitRatio : 0
                                readonly property real squareGridPx: Math.max(14, Math.round(Math.min(width, height) / 13.5))

                                // Split-Screen Top Webcam
                                Rectangle {
                                    id: splitWebcamPanel
                                    visible: canvasFrame.isSplit
                                    anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
                                    height: canvasFrame.splitTopH
                                    color: "#000000"; clip: true
                                    VideoOutput { id: splitWebcamOut; anchors.fill: parent; fillMode: VideoOutput.PreserveAspectCrop }
                                }

                                // Gameplay Panel (Zero-jitter local drag + zoom down to 0.15x, or hidden in Webcam-Only mode!)
                                Item {
                                    id: gamePanel
                                    visible: win.screenVisible
                                    anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                                    anchors.top: canvasFrame.isSplit ? splitWebcamPanel.bottom : parent.top
                                    clip: true

                                    property bool dragActive: false
                                    property real liveX: 0.5
                                    property real liveY: 0.5

                                    readonly property real srcAr: 3440.0 / 1440.0
                                    readonly property real panelAr: width / Math.max(1, height)
                                    readonly property real zoom: Math.max(0.15, Math.min(3.5, Number(cropCfg.zoom || 1.0)))
                                    readonly property real baseH: (srcAr >= panelAr) ? height : (width / srcAr)
                                    readonly property real baseW: baseH * srcAr
                                    readonly property real vidW: baseW * zoom
                                    readonly property real vidH: baseH * zoom
                                    readonly property real panX: dragActive ? liveX : Math.max(0, Math.min(1, Number(cropCfg.x !== undefined ? cropCfg.x : 0.5)))
                                    readonly property real panY: dragActive ? liveY : Math.max(0, Math.min(1, Number(cropCfg.y !== undefined ? cropCfg.y : 0.5)))

                                    VideoOutput {
                                        id: gameVideoOut
                                        width: gamePanel.vidW; height: gamePanel.vidH
                                        x: (gamePanel.width - width) * gamePanel.panX
                                        y: (gamePanel.height - height) * gamePanel.panY
                                        fillMode: VideoOutput.Stretch
                                    }

                                    MouseArea {
                                        anchors.fill: parent; hoverEnabled: true
                                        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                                        property real sx: 0; property real sy: 0; property real ix: 0.5; property real iy: 0.5
                                        onPressed: function(m) {
                                            win.draggingCanvasItem = true
                                            gamePanel.dragActive = true
                                            sx = m.x; sy = m.y
                                            ix = Math.max(0, Math.min(1, Number(cropCfg.x !== undefined ? cropCfg.x : 0.5)))
                                            iy = Math.max(0, Math.min(1, Number(cropCfg.y !== undefined ? cropCfg.y : 0.5)))
                                            gamePanel.liveX = ix; gamePanel.liveY = iy
                                        }
                                        onPositionChanged: function(m) {
                                            if (!pressed) return
                                            var spanX = gamePanel.width - gamePanel.vidW
                                            var spanY = gamePanel.height - gamePanel.vidH
                                            var rawX = Math.abs(spanX) > 2 ? (ix * spanX + (m.x - sx)) : 0
                                            var rawY = Math.abs(spanY) > 2 ? (iy * spanY + (m.y - sy)) : 0
                                            var minX = Math.min(0, spanX), maxX = Math.max(0, spanX)
                                            var minY = Math.min(0, spanY), maxY = Math.max(0, spanY)
                                            rawX = Math.max(minX, Math.min(maxX, rawX))
                                            rawY = Math.max(minY, Math.min(maxY, rawY))
                                            var centerX = spanX / 2.0, centerY = spanY / 2.0
                                            if (win.gridSnap) {
                                                var step = canvasFrame.squareGridPx
                                                var tol = Math.max(7, step * 0.3)
                                                if (Math.abs(rawX - centerX) < tol) rawX = centerX
                                                else rawX = Math.round(rawX / step) * step
                                                if (Math.abs(rawY - centerY) < tol) rawY = centerY
                                                else rawY = Math.round(rawY / step) * step
                                            }
                                            gamePanel.liveX = Math.abs(spanX) > 2 ? Math.max(0, Math.min(1, rawX / spanX)) : 0.5
                                            gamePanel.liveY = Math.abs(spanY) > 2 ? Math.max(0, Math.min(1, rawY / spanY)) : 0.5
                                            win.showCenterVGuide = Math.abs(gamePanel.liveX - 0.5) < 0.015
                                            win.showCenterHGuide = Math.abs(gamePanel.liveY - 0.5) < 0.015
                                        }
                                        onReleased: {
                                            win.draggingCanvasItem = false
                                            win.showCenterVGuide = false
                                            win.showCenterHGuide = false
                                            gamePanel.dragActive = false
                                            win.patchProject({crop: {x: Number(gamePanel.liveX.toFixed(4)), y: Number(gamePanel.liveY.toFixed(4))}})
                                        }
                                        onWheel: function(w) {
                                            var nz = Math.max(0.15, Math.min(3.5, gamePanel.zoom + (w.angleDelta.y > 0 ? 0.06 : -0.06)))
                                            win.patchProject({crop: {zoom: Number(nz.toFixed(2))}})
                                        }
                                    }
                                }

                                // Uniform Square Grid Guide (equal horizontal & vertical cell spacing!)
                                Canvas {
                                    anchors.fill: parent
                                    visible: win.gridSnap && win.draggingCanvasItem
                                    opacity: 0.25
                                    onVisibleChanged: if (visible) requestPaint()
                                    onWidthChanged: if (visible) requestPaint()
                                    onHeightChanged: if (visible) requestPaint()
                                    onPaint: {
                                        var ctx = getContext("2d")
                                        ctx.reset()
                                        ctx.strokeStyle = "#FFFFFF"
                                        ctx.lineWidth = 1
                                        var step = canvasFrame.squareGridPx
                                        for (var gx = step; gx < width; gx += step) {
                                            ctx.globalAlpha = Math.abs(gx - width / 2) < step * 0.4 ? 0.6 : 0.24
                                            ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, height); ctx.stroke()
                                        }
                                        for (var gy = step; gy < height; gy += step) {
                                            ctx.globalAlpha = Math.abs(gy - height / 2) < step * 0.4 ? 0.6 : 0.24
                                            ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(width, gy); ctx.stroke()
                                        }
                                    }
                                }

                                // Centering highlight guides (glow when gameplay or captions lock onto exact center!)
                                Rectangle {
                                    visible: win.draggingCanvasItem && win.showCenterVGuide
                                    x: Math.round(parent.width / 2) - 1; y: 0; width: 2; height: parent.height
                                    color: win.accent; opacity: 0.85; z: 30
                                }
                                Rectangle {
                                    visible: win.draggingCanvasItem && win.showCenterHGuide
                                    x: 0; y: Math.round(parent.height / 2) - 1; width: parent.width; height: 2
                                    color: win.accent; opacity: 0.85; z: 30
                                }

                                // Ultra-subtle Split-Screen Divider (invisible idle, 1px hairline on hover, never rendered)
                                Item {
                                    visible: canvasFrame.isSplit
                                    anchors.left: parent.left; anchors.right: parent.right
                                    y: canvasFrame.splitTopH - 6; height: 12
                                    Rectangle {
                                        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                                        height: splitMa.pressed ? 2 : 1; color: "#FFFFFF"
                                        opacity: splitMa.pressed ? 0.9 : (splitMa.containsMouse ? 0.45 : 0.0)
                                        Behavior on opacity { NumberAnimation { duration: 120 } }
                                    }
                                    MouseArea {
                                        id: splitMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.SplitVCursor
                                        onPressed: win.draggingCanvasItem = true
                                        onReleased: win.draggingCanvasItem = false
                                        onPositionChanged: function(m) {
                                            if (!pressed) return
                                            var pt = mapToItem(canvasFrame, m.x, m.y)
                                            var r = win.snapFine(Math.max(0.15, Math.min(0.65, pt.y / canvasFrame.height)), 0.65)
                                            win.patchProject({webcam: {split_ratio: Number(r.toFixed(3))}})
                                        }
                                    }
                                }

                                // Floating Webcam Overlay (Zero-jitter drag, zero edge margin, Video Theme border!)
                                Item {
                                    id: floatCamBox
                                    visible: win.webcamVisible && wcCfg.mode !== "split"
                                    property bool dragActive: false
                                    property bool resizeActive: false
                                    property real liveX: 0.08
                                    property real liveY: 0.05
                                    property real liveW: 0.30

                                    readonly property bool isCircle: (wcCfg.shape || "circle") === "circle"
                                    readonly property bool isSquare: (wcCfg.shape || "circle") === "square"
                                    readonly property real cornerFrac: isSquare ? 0.0 : Number(wcCfg.corner_radius !== undefined ? wcCfg.corner_radius : 0.16)
                                    readonly property string bMode: wcCfg.border_mode || "none"
                                    readonly property color bColor: wcCfg.border_color || "#FFFFFF"
                                    property real animPhase: 0.0
                                    property real smoothAudio: 0.0

                                    Timer {
                                        interval: 16; repeat: true
                                        running: floatCamBox.visible && (floatCamBox.bMode === "pulse" || floatCamBox.bMode === "neon" || floatCamBox.bMode === "wave" || floatCamBox.bMode === "spin" || floatCamBox.bMode === "rainbow" || floatCamBox.bMode === "audio")
                                        onTriggered: {
                                            // Silky 60fps slow, calm phase progression
                                            floatCamBox.animPhase = (floatCamBox.animPhase + 0.011) % (Math.PI * 200)
                                            if (floatCamBox.bMode === "audio") {
                                                var target = 0.0
                                                if (mainPlayer.playbackState === MediaPlayer.PlayingState) {
                                                    var env = studio.audioEnvelope || []
                                                    if (env.length > 0) {
                                                        var fIdx = (mainPlayer.position / 1000.0) * 20.0
                                                        var i0 = Math.max(0, Math.min(env.length - 1, Math.floor(fIdx)))
                                                        var i1 = Math.max(0, Math.min(env.length - 1, i0 + 1))
                                                        var frac = fIdx - i0
                                                        target = Number(env[i0]) * (1.0 - frac) + Number(env[i1]) * frac
                                                    }
                                                }
                                                var alpha = target > floatCamBox.smoothAudio ? 0.32 : 0.10
                                                floatCamBox.smoothAudio += (target - floatCamBox.smoothAudio) * alpha
                                            }
                                            camAnimBorder.requestPaint()
                                        }
                                    }

                                    width: Math.max(56, canvasFrame.width * (resizeActive ? liveW : (wcCfg.width !== undefined ? Number(wcCfg.width) : 0.30)))
                                    height: isCircle ? width : (width * 9.0 / 16.0)
                                    x: canvasFrame.width * (dragActive ? liveX : (wcCfg.x !== undefined ? Number(wcCfg.x) : 0.08))
                                    y: canvasFrame.height * (dragActive ? liveY : (wcCfg.y !== undefined ? Number(wcCfg.y) : 0.05))

                                    Item {
                                        id: camMask; anchors.fill: parent; layer.enabled: true; visible: false
                                        Rectangle { anchors.fill: parent; radius: floatCamBox.isCircle ? (width / 2) : (Math.min(width, height) * floatCamBox.cornerFrac); color: "#FFFFFF" }
                                    }
                                    Item {
                                        id: camSource; anchors.fill: parent; layer.enabled: true; visible: false; clip: true
                                        readonly property var fc: win.liveFaceCenter(mainPlayer.position / 1000.0)
                                        readonly property real camAr: 16.0 / 9.0
                                        readonly property real boxAr: width / Math.max(1, height)
                                        readonly property real scaleW: (camAr >= boxAr) ? (height * camAr) : width
                                        readonly property real scaleH: (camAr >= boxAr) ? height : (width / camAr)
                                        VideoOutput {
                                            id: floatWebcamOut
                                            width: camSource.scaleW
                                            height: camSource.scaleH
                                            x: Math.min(0, Math.max(camSource.width - width, camSource.width / 2 - width * camSource.fc.cx))
                                            y: Math.min(0, Math.max(camSource.height - height, camSource.height / 2 - height * camSource.fc.cy))
                                            fillMode: VideoOutput.Stretch
                                            Behavior on x { NumberAnimation { duration: 200; easing.type: Easing.OutQuad } }
                                            Behavior on y { NumberAnimation { duration: 200; easing.type: Easing.OutQuad } }
                                        }
                                    }
                                    MultiEffect { anchors.fill: parent; source: camSource; maskEnabled: true; maskSource: camMask }

                                    // Rich Animated Webcam Border Canvas (Solid / Pulse / Neon Sign / Visualizer Wave / Spin / Rainbow)
                                    Canvas {
                                        id: camAnimBorder
                                        visible: floatCamBox.bMode !== "none"
                                        anchors.fill: parent
                                        anchors.margins: -12
                                        onVisibleChanged: if (visible) requestPaint()
                                        onWidthChanged: requestPaint()
                                        onHeightChanged: requestPaint()

                                        Connections {
                                            target: floatCamBox
                                            function onBModeChanged() { camAnimBorder.requestPaint() }
                                            function onBColorChanged() { camAnimBorder.requestPaint() }
                                            function onIsCircleChanged() { camAnimBorder.requestPaint() }
                                            function onCornerFracChanged() { camAnimBorder.requestPaint() }
                                        }

                                        onPaint: {
                                            var ctx = getContext("2d")
                                            ctx.reset()
                                            var mode = floatCamBox.bMode
                                            if (mode === "none") return
                                            var pad = 12
                                            var bw = width - pad * 2, bh = height - pad * 2
                                            var cx = width / 2, cy = height / 2
                                            var phase = floatCamBox.animPhase
                                            var col = floatCamBox.bColor.toString()
                                            var isCirc = floatCamBox.isCircle
                                            var rad = isCirc ? (bw / 2) : (Math.min(bw, bh) * floatCamBox.cornerFrac)

                                            function traceShape(expand) {
                                                ctx.beginPath()
                                                if (isCirc) {
                                                    ctx.arc(cx, cy, rad + expand, 0, Math.PI * 2)
                                                } else {
                                                    var r = Math.max(0, rad + expand)
                                                    ctx.roundedRect(pad - expand, pad - expand, bw + expand * 2, bh + expand * 2, r, r)
                                                }
                                            }

                                            if (mode === "solid") {
                                                traceShape(0)
                                                ctx.strokeStyle = col; ctx.lineWidth = 2.5; ctx.stroke()
                                            } else if (mode === "pulse") {
                                                var p = 0.5 + 0.5 * Math.sin(phase * 0.75)
                                                ctx.save(); ctx.globalAlpha = 0.22 + 0.35 * p
                                                traceShape(1.5 + p * 3.5); ctx.strokeStyle = col; ctx.lineWidth = 5; ctx.stroke()
                                                ctx.restore()
                                                traceShape(0); ctx.strokeStyle = col; ctx.lineWidth = 2.5; ctx.stroke()
                                            } else if (mode === "neon") {
                                                // Calm neon sign glow with subtle slow hum
                                                var flick = 0.92 + 0.08 * Math.sin(phase * 1.1) * Math.cos(phase * 2.3)
                                                ctx.save(); ctx.globalAlpha = 0.22 * flick
                                                traceShape(3); ctx.strokeStyle = col; ctx.lineWidth = 10; ctx.stroke()
                                                ctx.globalAlpha = 0.55 * flick
                                                traceShape(1); ctx.strokeStyle = col; ctx.lineWidth = 5; ctx.stroke()
                                                ctx.globalAlpha = 0.95 * flick
                                                traceShape(0); ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 1.8; ctx.stroke()
                                                ctx.restore()
                                            } else if (mode === "wave") {
                                                // Smooth, slow-flowing harmonic wave ring
                                                var steps = 96
                                                ctx.save()
                                                for (var layer = 0; layer < 2; layer++) {
                                                    ctx.beginPath()
                                                    for (var s = 0; s <= steps; s++) {
                                                        var a = (s / steps) * Math.PI * 2
                                                        var amp = (layer === 0 ? 4.8 : 2.8) * (0.65 + 0.35 * Math.sin(phase * 0.7 + layer))
                                                        var wave = Math.sin(a * 7 + phase * (layer === 0 ? 0.95 : -0.75)) * amp + Math.cos(a * 4 - phase * 0.55) * (amp * 0.45)
                                                        var px, py
                                                        if (isCirc) {
                                                            px = cx + Math.cos(a) * (rad + 2 + wave)
                                                            py = cy + Math.sin(a) * (rad + 2 + wave)
                                                        } else {
                                                            var ca = Math.cos(a), sa = Math.sin(a)
                                                            var ex = (bw / 2 + 2 + wave) * Math.sign(ca) * Math.pow(Math.abs(ca), 0.35)
                                                            var ey = (bh / 2 + 2 + wave) * Math.sign(sa) * Math.pow(Math.abs(sa), 0.35)
                                                            px = cx + ex; py = cy + ey
                                                        }
                                                        if (s === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py)
                                                    }
                                                    ctx.closePath()
                                                    ctx.strokeStyle = col
                                                    ctx.globalAlpha = layer === 0 ? 0.40 : 0.90
                                                    ctx.lineWidth = layer === 0 ? 4.2 : 2.0
                                                    ctx.stroke()
                                                }
                                                ctx.restore()
                                            } else if (mode === "audio") {
                                                // Real-time audio-reactive visualizer glow & harmonic bloom driven by clip audio
                                                var lvl = Math.max(0.0, Math.min(1.0, floatCamBox.smoothAudio))
                                                ctx.save()
                                                // Outer reactive bloom halo
                                                ctx.globalAlpha = 0.14 + 0.48 * lvl
                                                traceShape(1.5 + lvl * 7.0)
                                                ctx.strokeStyle = col; ctx.lineWidth = 3.0 + lvl * 6.5; ctx.stroke()
                                                // Audio-driven organic perimeter wave (calm when quiet, blooms on voice/beats)
                                                if (lvl > 0.03) {
                                                    var aSteps = 96
                                                    ctx.beginPath()
                                                    for (var k = 0; k <= aSteps; k++) {
                                                        var ang = (k / aSteps) * Math.PI * 2
                                                        var wv = (Math.sin(ang * 9 + phase * 1.4) * 0.65 + Math.cos(ang * 5 - phase * 0.9) * 0.35) * (lvl * 6.5)
                                                        var rx, ry
                                                        if (isCirc) {
                                                            rx = cx + Math.cos(ang) * (rad + 1.5 + lvl * 3.0 + wv)
                                                            ry = cy + Math.sin(ang) * (rad + 1.5 + lvl * 3.0 + wv)
                                                        } else {
                                                            var c2 = Math.cos(ang), s2 = Math.sin(ang)
                                                            rx = cx + (bw / 2 + 1.5 + lvl * 3.0 + wv) * Math.sign(c2) * Math.pow(Math.abs(c2), 0.35)
                                                            ry = cy + (bh / 2 + 1.5 + lvl * 3.0 + wv) * Math.sign(s2) * Math.pow(Math.abs(s2), 0.35)
                                                        }
                                                        if (k === 0) ctx.moveTo(rx, ry); else ctx.lineTo(rx, ry)
                                                    }
                                                    ctx.closePath()
                                                    ctx.globalAlpha = 0.35 + 0.6 * lvl
                                                    ctx.strokeStyle = col; ctx.lineWidth = 2.0 + lvl * 2.0; ctx.stroke()
                                                }
                                                // Crisp inner core ring
                                                ctx.globalAlpha = 0.85 + 0.15 * lvl
                                                traceShape(0)
                                                ctx.strokeStyle = lvl > 0.65 ? "#FFFFFF" : col; ctx.lineWidth = 2.2 + lvl * 1.0; ctx.stroke()
                                                ctx.restore()
                                            } else if (mode === "spin" || mode === "rainbow") {
                                                // Note: Qt Context2D.createConicalGradient takes angle in RADIANS!
                                                var grad = ctx.createConicalGradient(cx, cy, (phase * 0.55) % (Math.PI * 2))
                                                if (mode === "rainbow") {
                                                    grad.addColorStop(0.0, "#FF2E93"); grad.addColorStop(0.2, "#FFE600")
                                                    grad.addColorStop(0.4, "#4ADE80"); grad.addColorStop(0.6, "#22D3EE")
                                                    grad.addColorStop(0.8, "#A855F7"); grad.addColorStop(1.0, "#FF2E93")
                                                } else {
                                                    grad.addColorStop(0.0, col); grad.addColorStop(0.35, "#FFFFFF")
                                                    grad.addColorStop(0.65, col); grad.addColorStop(1.0, "#22000000")
                                                }
                                                ctx.save(); ctx.globalAlpha = 0.35
                                                traceShape(2); ctx.strokeStyle = grad; ctx.lineWidth = 7; ctx.stroke()
                                                ctx.globalAlpha = 1.0
                                                traceShape(0); ctx.strokeStyle = grad; ctx.lineWidth = 3; ctx.stroke()
                                                ctx.restore()
                                            }
                                        }
                                    }

                                    MouseArea {
                                        id: camDragMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.SizeAllCursor
                                        property real sx: 0; property real sy: 0; property real ix: 0; property real iy: 0
                                        onPressed: function(m) {
                                            var pt = mapToItem(canvasFrame, m.x, m.y)
                                            win.draggingCanvasItem = true; floatCamBox.dragActive = true
                                            sx = pt.x; sy = pt.y; ix = floatCamBox.x; iy = floatCamBox.y
                                            floatCamBox.liveX = ix / canvasFrame.width; floatCamBox.liveY = iy / canvasFrame.height
                                        }
                                        onPositionChanged: function(m) {
                                            if (!pressed) return
                                            var pt = mapToItem(canvasFrame, m.x, m.y)
                                            var halfW = floatCamBox.width * 0.5
                                            var halfH = floatCamBox.height * 0.5
                                            var rawX = Math.max(-halfW, Math.min(canvasFrame.width - halfW, ix + (pt.x - sx)))
                                            var rawY = Math.max(-halfH, Math.min(canvasFrame.height - halfH, iy + (pt.y - sy)))
                                            var snappedX = win.snapPx(rawX, canvasFrame.width - floatCamBox.width, canvasFrame.squareGridPx)
                                            var snappedY = win.snapPx(rawY, canvasFrame.height - floatCamBox.height, canvasFrame.squareGridPx)
                                            floatCamBox.liveX = snappedX / canvasFrame.width
                                            floatCamBox.liveY = snappedY / canvasFrame.height
                                            win.showCenterVGuide = Math.abs((snappedX + floatCamBox.width / 2.0) - canvasFrame.width / 2.0) < 3.0
                                            win.showCenterHGuide = Math.abs((snappedY + floatCamBox.height / 2.0) - canvasFrame.height / 2.0) < 3.0
                                        }
                                        onReleased: {
                                            win.draggingCanvasItem = false
                                            win.showCenterVGuide = false
                                            win.showCenterHGuide = false
                                            floatCamBox.dragActive = false
                                            win.patchProject({webcam: {x: Number(floatCamBox.liveX.toFixed(4)), y: Number(floatCamBox.liveY.toFixed(4))}})
                                        }
                                    }

                                    Rectangle {
                                        width: 14; height: 14; radius: 7
                                        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 2
                                        color: floatCamBox.bColor
                                        opacity: camDragMa.containsMouse || camResizeMa.containsMouse || camResizeMa.pressed ? 1.0 : 0.0
                                        Behavior on opacity { NumberAnimation { duration: 100 } }
                                        MouseArea {
                                            id: camResizeMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.SizeFDiagCursor
                                            property real sx: 0; property real iw: 0
                                            onPressed: function(m) {
                                                var pt = mapToItem(canvasFrame, m.x, m.y)
                                                win.draggingCanvasItem = true; floatCamBox.resizeActive = true
                                                sx = pt.x; iw = floatCamBox.width; floatCamBox.liveW = iw / canvasFrame.width
                                            }
                                            onPositionChanged: function(m) {
                                                if (!pressed) return
                                                var pt = mapToItem(canvasFrame, m.x, m.y)
                                                var nw = Math.max(0.14, Math.min(3.8, (iw + (pt.x - sx)) / canvasFrame.width))
                                                floatCamBox.liveW = win.gridSnap ? Math.round(nw / 0.02) * 0.02 : nw
                                            }
                                            onReleased: {
                                                win.draggingCanvasItem = false; floatCamBox.resizeActive = false
                                                win.patchProject({webcam: {width: Number(floatCamBox.liveW.toFixed(4))}})
                                            }
                                        }
                                    }
                                }

                                // Draggable Live Captions Layer (Zero-jitter local drag + zero edge margin)
                                Item {
                                    id: capLayer
                                    visible: Boolean(capCfg.enabled)
                                    property bool dragActive: false
                                    property real liveX: 0.5
                                    property real liveY: 0.78
                                    width: canvasFrame.width * 0.92
                                    height: capPreviewTxt.implicitHeight + 16
                                    x: Math.max(0, Math.min(canvasFrame.width - width, canvasFrame.width * (dragActive ? liveX : Number(capCfg.x !== undefined ? capCfg.x : 0.5)) - width / 2))
                                    y: Math.max(0, Math.min(canvasFrame.height - height, canvasFrame.height * (dragActive ? liveY : Number(capCfg.y !== undefined ? capCfg.y : 0.78)) - height / 2))

                                    Rectangle {
                                        anchors.fill: parent; radius: 6
                                        color: capDragMa.containsMouse ? "#44000000" : "transparent"
                                        border.color: capDragMa.containsMouse ? "#AAFFFFFF" : "transparent"
                                    }

                                    Text {
                                        id: capPreviewTxt
                                        anchors.centerIn: parent; width: parent.width - 12
                                        horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; textFormat: Text.RichText
                                        text: {
                                            var hasSegs = Boolean(capCfg.segments && capCfg.segments.length > 0)
                                            if (hasSegs) return win.activeCaptionHtml(mainPlayer.position / 1000.0)
                                            return "<span style='color:#AAFFFFFF;'>DRAG CAPTIONS HERE</span>"
                                        }
                                        color: capCfg.text_color || "#FFFFFF"
                                        font.family: capCfg.font_family || "Noto Sans"
                                        font.pixelSize: Math.max(14, Math.round(Number(capCfg.font_size || 68) * (canvasFrame.height / 1920.0)))
                                        font.bold: capCfg.bold !== false
                                        style: Text.Outline; styleColor: "#000000"
                                    }

                                    MouseArea {
                                        id: capDragMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.SizeAllCursor
                                        onPressed: {
                                            win.draggingCanvasItem = true; capLayer.dragActive = true
                                            capLayer.liveX = Number(capCfg.x !== undefined ? capCfg.x : 0.5)
                                            capLayer.liveY = Number(capCfg.y !== undefined ? capCfg.y : 0.78)
                                        }
                                        onPositionChanged: function(m) {
                                            if (!pressed) return
                                            var pt = mapToItem(canvasFrame, m.x, m.y)
                                            var sx = win.snapPx(Math.max(0, Math.min(canvasFrame.width, pt.x)), canvasFrame.width, canvasFrame.squareGridPx)
                                            var sy = win.snapPx(Math.max(0, Math.min(canvasFrame.height, pt.y)), canvasFrame.height, canvasFrame.squareGridPx)
                                            capLayer.liveX = Math.max(0.04, Math.min(0.96, sx / canvasFrame.width))
                                            capLayer.liveY = Math.max(0.04, Math.min(0.96, sy / canvasFrame.height))
                                            win.showCenterVGuide = Math.abs(capLayer.liveX - 0.5) < 0.015
                                            win.showCenterHGuide = Math.abs(capLayer.liveY - 0.5) < 0.015
                                        }
                                        onReleased: {
                                            win.draggingCanvasItem = false; capLayer.dragActive = false
                                            win.showCenterVGuide = false; win.showCenterHGuide = false
                                            win.patchProject({captions: {x: Number(capLayer.liveX.toFixed(4)), y: Number(capLayer.liveY.toFixed(4))}})
                                        }
                                    }
                                }

                                Text {
                                    visible: !win.hasActiveClip
                                    anchors.centerIn: parent
                                    text: "Pick a clip from the filmstrip or Library"
                                    color: win.textMuted; font.family: win.uiFont; font.pixelSize: 14
                                }
                            }
                        }

                        // Redesigned 4-Mode Waveform Timeline Dock (Track on Top, Optional Music Track, Transport + Mode Bar Underneath)
                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: (win.hasMusic && win.timelineMode === "result") ? 158 : 112
                            radius: 14
                            color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                            ColumnLayout {
                                anchors.fill: parent; anchors.leftMargin: 14; anchors.rightMargin: 14; anchors.topMargin: 10; anchors.bottomMargin: 10; spacing: 7

                                // TOP: Mode-Aware Waveform + Trim / Cut Interactive Track
                                Item {
                                    id: timelineTrack
                                    Layout.fillWidth: true; Layout.fillHeight: true
                                    property bool dragStartActive: false
                                    property bool dragEndActive: false
                                    property real liveStart: 0.0
                                    property real liveEnd: 0.0

                                    readonly property real dur: Math.max(0.1, win.clipDuration)
                                    readonly property real effStart: dragStartActive ? liveStart : win.trimStart
                                    readonly property real effEnd: dragEndActive ? liveEnd : win.trimEnd
                                    readonly property real cutSpan: Math.max(0.1, effEnd - effStart)
                                    readonly property real resDur: Math.max(0.1, win.effectiveDuration())

                                    // Visible time window depends on active mode:
                                    // result -> 0..effectiveDuration (spliced)
                                    // trim / original -> 0..clipDuration
                                    // cut -> trimStart..trimEnd (zoomed into trimmed range!)
                                    readonly property real startPx: (effStart / dur) * width
                                    readonly property real endPx: (effEnd / dur) * width
                                    readonly property real playPx: {
                                        var posSec = mainPlayer.position / 1000.0
                                        if (win.timelineMode === "result") {
                                            return (win.sourceToResultTime(posSec) / resDur) * width
                                        }
                                        if (win.timelineMode === "cut") {
                                            return ((posSec - effStart) / cutSpan) * width
                                        }
                                        return (posSec / dur) * width
                                    }

                                    // Track base
                                    Rectangle {
                                        anchors.fill: parent; radius: 8
                                        color: win.bgBase; border.color: win.borderSubtle; border.width: 1
                                    }

                                    // Live Mirrored Mic + Discord Audio Waveform Canvas
                                    Canvas {
                                        id: waveformCanvas
                                        anchors.fill: parent; anchors.margins: 2
                                        onWidthChanged: requestPaint()
                                        onHeightChanged: requestPaint()
                                        Connections {
                                            target: studio
                                            function onWaveformEnvelopeChanged() { waveformCanvas.requestPaint() }
                                            function onThemeChanged() { waveformCanvas.requestPaint() }
                                        }
                                        Connections {
                                            target: win
                                            function onTrimStartChanged() { waveformCanvas.requestPaint() }
                                            function onTrimEndChanged() { waveformCanvas.requestPaint() }
                                            function onCutsListChanged() { waveformCanvas.requestPaint() }
                                            function onTimelineModeChanged() { waveformCanvas.requestPaint() }
                                        }
                                        Connections {
                                            target: timelineTrack
                                            function onLiveStartChanged() { waveformCanvas.requestPaint() }
                                            function onLiveEndChanged() { waveformCanvas.requestPaint() }
                                        }
                                        onPaint: {
                                            var ctx = getContext("2d")
                                            ctx.reset()
                                            var env = studio.waveformEnvelope || []
                                            var w = width, h = height, mid = h / 2
                                            var barW = 2, gap = 2, stride = barW + gap
                                            var nBars = Math.max(1, Math.floor(w / stride))
                                            var mode = win.timelineMode
                                            var cuts = win.cutsList || []
                                            var sFrac = timelineTrack.effStart / timelineTrack.dur
                                            var eFrac = timelineTrack.effEnd / timelineTrack.dur

                                            for (var i = 0; i < nBars; i++) {
                                                var f = (i + 0.5) / nBars
                                                var srcSec = 0
                                                if (mode === "result") {
                                                    srcSec = win.resultToSourceTime(f * timelineTrack.resDur)
                                                } else if (mode === "cut") {
                                                    srcSec = timelineTrack.effStart + f * timelineTrack.cutSpan
                                                } else {
                                                    srcSec = f * timelineTrack.dur
                                                }
                                                var srcFrac = Math.max(0, Math.min(0.9999, srcSec / timelineTrack.dur))
                                                var amp = 0.06
                                                if (env.length > 0) {
                                                    var eIdx = Math.min(env.length - 1, Math.floor(srcFrac * env.length))
                                                    amp = Math.max(0.05, Number(env[eIdx] || 0))
                                                }
                                                var bh = Math.max(3, amp * (h - 10))
                                                if (mode === "result" || mode === "original") {
                                                    ctx.fillStyle = win.accent.toString()
                                                    ctx.globalAlpha = mode === "result" ? 0.78 : 0.62
                                                } else if (mode === "trim") {
                                                    var inTrim = (f >= sFrac && f <= eFrac)
                                                    ctx.fillStyle = inTrim ? win.accent.toString() : win.textMuted.toString()
                                                    ctx.globalAlpha = inTrim ? 0.75 : 0.22
                                                } else {
                                                    var inCut = false
                                                    for (var c = 0; c < cuts.length; c++) {
                                                        if (srcSec >= cuts[c].start && srcSec <= cuts[c].end) { inCut = true; break }
                                                    }
                                                    ctx.fillStyle = inCut ? win.danger.toString() : win.accent.toString()
                                                    ctx.globalAlpha = inCut ? 0.35 : 0.75
                                                }
                                                ctx.fillRect(i * stride, mid - bh / 2, barW, bh)
                                            }

                                            // In Result mode, draw subtle vertical seam markers where jump cuts join
                                            if (mode === "result") {
                                                var ks = win.keptSegments()
                                                ctx.fillStyle = win.danger.toString()
                                                ctx.globalAlpha = 0.65
                                                for (var k = 0; k < ks.length - 1; k++) {
                                                    var sx = (ks[k].outEnd / timelineTrack.resDur) * w
                                                    ctx.fillRect(sx - 1, 2, 2, h - 4)
                                                }
                                            }

                                            ctx.globalAlpha = 0.12
                                            ctx.fillStyle = "#FFFFFF"
                                            ctx.fillRect(0, mid - 0.5, w, 1)
                                        }
                                    }

                                    // Trim Mode: dimmed scrim outside trim region + accent selection frame
                                    Rectangle { visible: win.timelineMode === "trim"; x: 1; y: 1; width: Math.max(0, timelineTrack.startPx - 1); height: parent.height - 2; radius: 7; color: "#88000000" }
                                    Rectangle { visible: win.timelineMode === "trim"; x: timelineTrack.endPx; y: 1; width: Math.max(0, parent.width - timelineTrack.endPx - 1); height: parent.height - 2; radius: 7; color: "#88000000" }
                                    Rectangle {
                                        visible: win.timelineMode === "trim"
                                        x: timelineTrack.startPx; y: 0
                                        width: Math.max(12, timelineTrack.endPx - timelineTrack.startPx); height: parent.height
                                        radius: 6; color: "transparent"; border.color: win.accent; border.width: 2
                                    }

                                    // Zero-Stutter Scrubbing MouseArea (pauses audio while dragging, resumes cleanly on release!)
                                    MouseArea {
                                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                        property bool wasPlaying: false
                                        function scrubAt(mx) {
                                            var frac = Math.max(0, Math.min(1, mx / Math.max(1, width)))
                                            var targetSec = 0
                                            if (win.timelineMode === "result") {
                                                targetSec = win.resultToSourceTime(frac * timelineTrack.resDur)
                                            } else if (win.timelineMode === "cut") {
                                                targetSec = timelineTrack.effStart + frac * timelineTrack.cutSpan
                                            } else if (win.timelineMode === "trim") {
                                                targetSec = Math.max(win.trimStart, Math.min(win.trimEnd, frac * timelineTrack.dur))
                                            } else {
                                                targetSec = frac * timelineTrack.dur
                                            }
                                            mainPlayer.position = Math.round(targetSec * 1000)
                                        }
                                        onPressed: function(m) {
                                            wasPlaying = (mainPlayer.playbackState === MediaPlayer.PlayingState)
                                            if (wasPlaying) win.pauseAllPlayers()
                                            scrubAt(m.x)
                                        }
                                        onPositionChanged: function(m) {
                                            if (pressed) scrubAt(m.x)
                                        }
                                        onReleased: {
                                            win.syncSecondaryPlayers(true)
                                            if (wasPlaying) {
                                                mainPlayer.play()
                                                if (webcamVisible) webcamPlayer.play()
                                                if (studio.previewAudioUrl.length > 0) audioPreviewPlayer.play()
                                                win.syncMusicPlayer(true)
                                            }
                                        }
                                    }

                                    // Bookmark Markers (in Trim / Original modes)
                                    Repeater {
                                        model: (win.timelineMode === "trim" || win.timelineMode === "original") ? (activeClip.bookmarks || []) : []
                                        delegate: Rectangle {
                                            x: (Number(modelData.offset_seconds || 0) / timelineTrack.dur) * timelineTrack.width - 4; y: 3; width: 8; height: 8; radius: 4; color: win.warn; z: 5
                                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.seekTo(Number(modelData.offset_seconds || 0), win.timelineMode === "original") }
                                        }
                                    }

                                    // Cut Mode: Non-Destructive Jump-Cut Blocks (zoomed to [trimStart..trimEnd]!)
                                    Repeater {
                                        model: win.timelineMode === "cut" ? (win.cutsList || []) : []
                                        delegate: Item {
                                            id: cutBlock
                                            property bool dragBody: false
                                            property bool dragLeft: false
                                            property bool dragRight: false
                                            property real liveS: Number(modelData.start || 0)
                                            property real liveE: Number(modelData.end || 0)

                                            readonly property real cs: (dragBody || dragLeft || dragRight) ? liveS : Number(modelData.start || 0)
                                            readonly property real ce: (dragBody || dragLeft || dragRight) ? liveE : Number(modelData.end || 0)

                                            x: ((cs - timelineTrack.effStart) / timelineTrack.cutSpan) * timelineTrack.width
                                            y: 2
                                            width: Math.max(20, ((ce - cs) / timelineTrack.cutSpan) * timelineTrack.width)
                                            height: timelineTrack.height - 4
                                            z: 6

                                            Rectangle {
                                                anchors.fill: parent; radius: 5
                                                color: "#44EF4444"
                                                border.color: win.danger; border.width: 1.5
                                            }

                                            MouseArea {
                                                anchors.fill: parent; anchors.leftMargin: 7; anchors.rightMargin: 7
                                                hoverEnabled: true; cursorShape: Qt.OpenHandCursor
                                                property real sx: 0; property real is0: 0; property real ie0: 0
                                                onPressed: function(m) {
                                                    win.pauseAllPlayers()
                                                    var pt = mapToItem(timelineTrack, m.x, m.y)
                                                    cutBlock.dragBody = true; sx = pt.x
                                                    is0 = Number(modelData.start || 0); ie0 = Number(modelData.end || 0)
                                                    cutBlock.liveS = is0; cutBlock.liveE = ie0
                                                }
                                                onPositionChanged: function(m) {
                                                    if (!pressed) return
                                                    var pt = mapToItem(timelineTrack, m.x, m.y)
                                                    var dt = ((pt.x - sx) / timelineTrack.width) * timelineTrack.cutSpan
                                                    var span = ie0 - is0
                                                    var ns = Math.max(win.trimStart, Math.min(win.trimEnd - span, is0 + dt))
                                                    cutBlock.liveS = ns; cutBlock.liveE = ns + span
                                                }
                                                onReleased: {
                                                    cutBlock.dragBody = false
                                                    win.updateCut(index, cutBlock.liveS, cutBlock.liveE)
                                                }
                                            }

                                            Rectangle {
                                                anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                                                width: 6; radius: 3; color: win.danger
                                                MouseArea {
                                                    anchors.fill: parent; cursorShape: Qt.SizeHorCursor
                                                    onPressed: { win.pauseAllPlayers(); cutBlock.dragLeft = true; cutBlock.liveS = Number(modelData.start || 0); cutBlock.liveE = Number(modelData.end || 0) }
                                                    onPositionChanged: function(m) {
                                                        if (!pressed) return
                                                        var pt = mapToItem(timelineTrack, m.x, m.y)
                                                        var t = timelineTrack.effStart + (pt.x / timelineTrack.width) * timelineTrack.cutSpan
                                                        cutBlock.liveS = Math.max(win.trimStart, Math.min(cutBlock.liveE - 0.2, t))
                                                        mainPlayer.position = Math.round(cutBlock.liveS * 1000)
                                                    }
                                                    onReleased: { cutBlock.dragLeft = false; win.updateCut(index, cutBlock.liveS, cutBlock.liveE) }
                                                }
                                            }

                                            Rectangle {
                                                anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                                                width: 6; radius: 3; color: win.danger
                                                MouseArea {
                                                    anchors.fill: parent; cursorShape: Qt.SizeHorCursor
                                                    onPressed: { win.pauseAllPlayers(); cutBlock.dragRight = true; cutBlock.liveS = Number(modelData.start || 0); cutBlock.liveE = Number(modelData.end || 0) }
                                                    onPositionChanged: function(m) {
                                                        if (!pressed) return
                                                        var pt = mapToItem(timelineTrack, m.x, m.y)
                                                        var t = timelineTrack.effStart + (pt.x / timelineTrack.width) * timelineTrack.cutSpan
                                                        cutBlock.liveE = Math.max(cutBlock.liveS + 0.2, Math.min(win.trimEnd, t))
                                                        mainPlayer.position = Math.round(cutBlock.liveE * 1000)
                                                    }
                                                    onReleased: { cutBlock.dragRight = false; win.updateCut(index, cutBlock.liveS, cutBlock.liveE) }
                                                }
                                            }

                                            Rectangle {
                                                width: 16; height: 16; radius: 8
                                                anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 2
                                                color: cutDelMa.containsMouse ? win.danger : "#CC111111"
                                                border.color: win.danger; border.width: 1; z: 8
                                                VectorIcon { anchors.centerIn: parent; name: "close"; iconColor: "#FFFFFF"; implicitWidth: 8; implicitHeight: 8 }
                                                MouseArea { id: cutDelMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.removeCut(index) }
                                            }
                                        }
                                    }

                                    // Trim Mode: Left & Right Trim Handles
                                    Rectangle {
                                        visible: win.timelineMode === "trim"
                                        x: Math.max(0, timelineTrack.startPx - 6); y: 0; width: 12; height: parent.height; radius: 5; color: win.accent; z: 10
                                        Row {
                                            anchors.centerIn: parent; spacing: 2
                                            Rectangle { width: 1.5; height: 14; radius: 1; color: win.accentText; opacity: 0.7 }
                                            Rectangle { width: 1.5; height: 14; radius: 1; color: win.accentText; opacity: 0.7 }
                                        }
                                        MouseArea {
                                            anchors.fill: parent; cursorShape: Qt.SizeHorCursor
                                            onPressed: {
                                                win.pauseAllPlayers()
                                                timelineTrack.dragStartActive = true
                                                timelineTrack.liveStart = win.trimStart
                                            }
                                            onPositionChanged: function(m) {
                                                if (!pressed) return
                                                var pt = mapToItem(timelineTrack, m.x, m.y)
                                                var ns = Math.max(0, Math.min(win.trimEnd - 0.25, (pt.x / timelineTrack.width) * timelineTrack.dur))
                                                timelineTrack.liveStart = ns
                                                mainPlayer.position = Math.round(ns * 1000)
                                            }
                                            onReleased: {
                                                var finalS = Number(timelineTrack.liveStart.toFixed(2))
                                                timelineTrack.dragStartActive = false
                                                win.patchProject({trim_start: finalS})
                                                win.seekTo(finalS, false)
                                            }
                                        }
                                    }

                                    Rectangle {
                                        visible: win.timelineMode === "trim"
                                        x: Math.min(timelineTrack.width - 12, timelineTrack.endPx - 6); y: 0; width: 12; height: parent.height; radius: 5; color: win.accent; z: 10
                                        Row {
                                            anchors.centerIn: parent; spacing: 2
                                            Rectangle { width: 1.5; height: 14; radius: 1; color: win.accentText; opacity: 0.7 }
                                            Rectangle { width: 1.5; height: 14; radius: 1; color: win.accentText; opacity: 0.7 }
                                        }
                                        MouseArea {
                                            anchors.fill: parent; cursorShape: Qt.SizeHorCursor
                                            onPressed: {
                                                win.pauseAllPlayers()
                                                timelineTrack.dragEndActive = true
                                                timelineTrack.liveEnd = win.trimEnd
                                            }
                                            onPositionChanged: function(m) {
                                                if (!pressed) return
                                                var pt = mapToItem(timelineTrack, m.x, m.y)
                                                var ne = Math.max(win.trimStart + 0.25, Math.min(timelineTrack.dur, (pt.x / timelineTrack.width) * timelineTrack.dur))
                                                timelineTrack.liveEnd = ne
                                                mainPlayer.position = Math.round(ne * 1000)
                                            }
                                            onReleased: {
                                                var finalE = Number(timelineTrack.liveEnd.toFixed(2))
                                                timelineTrack.dragEndActive = false
                                                win.patchProject({trim_end: finalE})
                                                if (mainPlayer.position / 1000.0 > finalE) win.seekTo(finalE, false)
                                            }
                                        }
                                    }

                                    // Crisp Playhead Needle
                                    Item {
                                        x: Math.max(0, Math.min(timelineTrack.width - 2, timelineTrack.playPx)) - 4
                                        y: -2; width: 10; height: parent.height + 4; z: 12
                                        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 0; width: 8; height: 6; radius: 2; color: win.textPrimary }
                                        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 4; width: 2; height: parent.height - 6; color: win.textPrimary }
                                    }
                                }

                                // SECOND TIMELINE: Background Music Track (aligned 1:1 with Result Clip!)
                                Item {
                                    id: musicTimelineTrack
                                    visible: win.hasMusic && win.timelineMode === "result"
                                    Layout.fillWidth: true; Layout.preferredHeight: 40

                                    property bool dragBody: false
                                    property bool dragLeft: false
                                    property bool dragRight: false
                                    property real liveOffset: 0.0
                                    property real liveTrimStart: 0.0
                                    property real liveTrimEnd: 0.0

                                    readonly property real resDur: Math.max(0.1, timelineTrack.resDur)
                                    readonly property real effOffset: (dragBody || dragLeft || dragRight) ? liveOffset : win.musicOffset
                                    readonly property real effTrimStart: (dragBody || dragLeft || dragRight) ? liveTrimStart : win.musicTrimStart
                                    readonly property real effTrimEnd: (dragBody || dragLeft || dragRight) ? liveTrimEnd : win.musicTrimEnd
                                    readonly property real effLen: Math.max(0.2, Math.min(resDur - effOffset, effTrimEnd - effTrimStart))
                                    readonly property real blockX: Math.max(0, Math.min(width - 20, (effOffset / resDur) * width))
                                    readonly property real blockW: Math.max(28, Math.min(width - blockX, (effLen / resDur) * width))

                                    // Rail base
                                    Rectangle {
                                        anchors.fill: parent; radius: 8
                                        color: win.bgBase; border.color: win.borderSubtle; border.width: 1
                                    }

                                    // Click empty rail to scrub Result timeline
                                    MouseArea {
                                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                        onPressed: function(m) {
                                            var frac = Math.max(0, Math.min(1, m.x / Math.max(1, width)))
                                            win.seekTo(win.resultToSourceTime(frac * musicTimelineTrack.resDur), false)
                                        }
                                        onPositionChanged: function(m) {
                                            if (!pressed) return
                                            var frac = Math.max(0, Math.min(1, m.x / Math.max(1, width)))
                                            win.seekTo(win.resultToSourceTime(frac * musicTimelineTrack.resDur), false)
                                        }
                                    }

                                    // Draggable & Trimmable Music Clip Block
                                    Item {
                                        id: musicBlock
                                        x: musicTimelineTrack.blockX
                                        y: 2
                                        width: musicTimelineTrack.blockW
                                        height: musicTimelineTrack.height - 4
                                        z: 5
                                        opacity: win.musicEnabled ? 1.0 : 0.45

                                        Rectangle {
                                            anchors.fill: parent; radius: 6
                                            color: "#2210B981"
                                            border.color: (musicTimelineTrack.dragBody || musicTimelineTrack.dragLeft || musicTimelineTrack.dragRight) ? "#34D399" : "#10B981"
                                            border.width: 1.5
                                        }

                                        // Real Music Waveform Canvas (sliced to [effTrimStart .. effTrimEnd])
                                        Canvas {
                                            id: musicWaveformCanvas
                                            anchors.fill: parent; anchors.leftMargin: 6; anchors.rightMargin: 6; anchors.topMargin: 2; anchors.bottomMargin: 2
                                            onWidthChanged: requestPaint()
                                            onHeightChanged: requestPaint()
                                            Connections {
                                                target: studio
                                                function onMusicWaveformChanged() { musicWaveformCanvas.requestPaint() }
                                                function onThemeChanged() { musicWaveformCanvas.requestPaint() }
                                            }
                                            Connections {
                                                target: win
                                                function onMusicTrimStartChanged() { musicWaveformCanvas.requestPaint() }
                                                function onMusicTrimEndChanged() { musicWaveformCanvas.requestPaint() }
                                                function onMusicOffsetChanged() { musicWaveformCanvas.requestPaint() }
                                                function onMusicEnabledChanged() { musicWaveformCanvas.requestPaint() }
                                                function onMusicLoopChanged() { musicWaveformCanvas.requestPaint() }
                                            }
                                            Connections {
                                                target: musicTimelineTrack
                                                function onLiveOffsetChanged() { musicWaveformCanvas.requestPaint() }
                                                function onLiveTrimStartChanged() { musicWaveformCanvas.requestPaint() }
                                                function onLiveTrimEndChanged() { musicWaveformCanvas.requestPaint() }
                                            }
                                            onPaint: {
                                                var ctx = getContext("2d")
                                                ctx.reset()
                                                var env = studio.musicWaveformEnvelope || []
                                                var w = width, h = height, mid = h / 2
                                                if (w < 4 || h < 4) return
                                                var barW = 2, gap = 2, stride = barW + gap
                                                var nBars = Math.max(1, Math.floor(w / stride))
                                                var trackDur = Math.max(0.1, win.musicTrackDur)
                                                var ts = musicTimelineTrack.effTrimStart
                                                var span = Math.max(0.1, musicTimelineTrack.effLen)
                                                var songSpan = Math.max(0.2, trackDur - ts)

                                                ctx.fillStyle = "#34D399"
                                                ctx.globalAlpha = 0.72
                                                for (var i = 0; i < nBars; i++) {
                                                    var f = (i + 0.5) / nBars
                                                    var localSec = f * span
                                                    var songSec = win.musicLoop ? (ts + (localSec % songSpan)) : (ts + localSec)
                                                    var amp = 0.18
                                                    if (env.length > 0) {
                                                        var idx = Math.max(0, Math.min(env.length - 1, Math.floor((songSec / trackDur) * env.length)))
                                                        amp = Math.max(0.08, Number(env[idx] || 0))
                                                    }
                                                    var bh = Math.max(3, amp * (h - 6))
                                                    ctx.fillRect(i * stride, mid - bh / 2, barW, bh)
                                                }

                                                // Draw subtle loop-seam markers where each repeat restarts
                                                if (win.musicLoop && span > songSpan + 0.1) {
                                                    ctx.fillStyle = "#A7F3D0"
                                                    ctx.globalAlpha = 0.55
                                                    for (var ls = songSpan; ls < span - 0.05; ls += songSpan) {
                                                        var lx = (ls / span) * w
                                                        ctx.fillRect(lx - 0.5, 2, 1.5, h - 4)
                                                    }
                                                }

                                                // Subtle fade-in / fade-out visual ramps
                                                var fi = Math.min(Number(win.musicCfg.fade_in || 0), span * 0.45)
                                                var fo = Math.min(Number(win.musicCfg.fade_out || 0), span * 0.45)
                                                ctx.fillStyle = "#000000"
                                                ctx.globalAlpha = 0.28
                                                if (fi > 0.05) {
                                                    var fiW = (fi / span) * w
                                                    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(fiW, 0); ctx.lineTo(0, h); ctx.closePath(); ctx.fill()
                                                }
                                                if (fo > 0.05) {
                                                    var foW = (fo / span) * w
                                                    ctx.beginPath(); ctx.moveTo(w, 0); ctx.lineTo(w - foW, 0); ctx.lineTo(w, h); ctx.closePath(); ctx.fill()
                                                }
                                            }
                                        }

                                        // Drag body to reposition music along Result timeline
                                        MouseArea {
                                            id: musicBodyMa
                                            anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8
                                            hoverEnabled: true; cursorShape: musicTimelineTrack.dragBody ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                                            property real startX: 0
                                            property real origOffset: 0
                                            onPressed: function(m) {
                                                win.pauseAllPlayers()
                                                var pt = mapToItem(musicTimelineTrack, m.x, m.y)
                                                musicTimelineTrack.dragBody = true
                                                startX = pt.x
                                                origOffset = win.musicOffset
                                                musicTimelineTrack.liveOffset = origOffset
                                                musicTimelineTrack.liveTrimStart = win.musicTrimStart
                                                musicTimelineTrack.liveTrimEnd = win.musicTrimEnd
                                            }
                                            onPositionChanged: function(m) {
                                                if (!pressed) return
                                                var pt = mapToItem(musicTimelineTrack, m.x, m.y)
                                                var dt = ((pt.x - startX) / Math.max(1, musicTimelineTrack.width)) * musicTimelineTrack.resDur
                                                var clipLen = Math.max(0.2, musicTimelineTrack.liveTrimEnd - musicTimelineTrack.liveTrimStart)
                                                var maxOff = Math.max(0.0, musicTimelineTrack.resDur - Math.min(clipLen, musicTimelineTrack.resDur))
                                                var nextOff = Math.max(0.0, Math.min(maxOff, origOffset + dt))
                                                if (nextOff < 0.15) nextOff = 0.0
                                                if (Math.abs(nextOff - maxOff) < 0.15) nextOff = maxOff
                                                musicTimelineTrack.liveOffset = nextOff
                                            }
                                            onReleased: {
                                                var finalOff = Number(musicTimelineTrack.liveOffset.toFixed(2))
                                                musicTimelineTrack.dragBody = false
                                                win.patchProject({music: {offset: finalOff}})
                                            }
                                        }

                                        // Left Trim Handle (trims music start & adjusts offset together)
                                        Rectangle {
                                            anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom
                                            width: 7; radius: 4; color: "#10B981"; z: 7
                                            Rectangle { anchors.centerIn: parent; width: 1.5; height: 12; radius: 1; color: "#052E16" }
                                            MouseArea {
                                                anchors.fill: parent; cursorShape: Qt.SizeHorCursor
                                                property real startX: 0; property real origOff: 0; property real origTS: 0; property real origTE: 0
                                                onPressed: function(m) {
                                                    win.pauseAllPlayers()
                                                    var pt = mapToItem(musicTimelineTrack, m.x, m.y)
                                                    musicTimelineTrack.dragLeft = true
                                                    startX = pt.x
                                                    origOff = win.musicOffset
                                                    origTS = win.musicTrimStart
                                                    origTE = win.musicTrimEnd
                                                    musicTimelineTrack.liveOffset = origOff
                                                    musicTimelineTrack.liveTrimStart = origTS
                                                    musicTimelineTrack.liveTrimEnd = origTE
                                                }
                                                onPositionChanged: function(m) {
                                                    if (!pressed) return
                                                    var pt = mapToItem(musicTimelineTrack, m.x, m.y)
                                                    var dt = ((pt.x - startX) / Math.max(1, musicTimelineTrack.width)) * musicTimelineTrack.resDur
                                                    // Clamp dt so offset >= 0, trim_start >= 0, trim_start < trackDur - 0.3, and remaining length >= 0.3s
                                                    var minDt = Math.max(-origOff, -origTS)
                                                    var maxDt = Math.min((origTE - origTS) - 0.3, (win.musicTrackDur - origTS) - 0.3)
                                                    var cdt = Math.max(minDt, Math.min(maxDt, dt))
                                                    musicTimelineTrack.liveOffset = Math.max(0.0, origOff + cdt)
                                                    musicTimelineTrack.liveTrimStart = Math.max(0.0, origTS + cdt)
                                                }
                                                onReleased: {
                                                    var fo = Number(musicTimelineTrack.liveOffset.toFixed(2))
                                                    var fts = Number(musicTimelineTrack.liveTrimStart.toFixed(2))
                                                    musicTimelineTrack.dragLeft = false
                                                    win.patchProject({music: {offset: fo, trim_start: fts}})
                                                }
                                            }
                                        }

                                        // Right Trim Handle (trims or extends music end)
                                        Rectangle {
                                            anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                                            width: 7; radius: 4; color: "#10B981"; z: 7
                                            Rectangle { anchors.centerIn: parent; width: 1.5; height: 12; radius: 1; color: "#052E16" }
                                            MouseArea {
                                                anchors.fill: parent; cursorShape: Qt.SizeHorCursor
                                                property real startX: 0; property real origTE: 0
                                                onPressed: function(m) {
                                                    win.pauseAllPlayers()
                                                    var pt = mapToItem(musicTimelineTrack, m.x, m.y)
                                                    musicTimelineTrack.dragRight = true
                                                    startX = pt.x
                                                    origTE = win.musicTrimEnd
                                                    musicTimelineTrack.liveOffset = win.musicOffset
                                                    musicTimelineTrack.liveTrimStart = win.musicTrimStart
                                                    musicTimelineTrack.liveTrimEnd = origTE
                                                }
                                                onPositionChanged: function(m) {
                                                    if (!pressed) return
                                                    var pt = mapToItem(musicTimelineTrack, m.x, m.y)
                                                    var dt = ((pt.x - startX) / Math.max(1, musicTimelineTrack.width)) * musicTimelineTrack.resDur
                                                    var maxTeByClip = musicTimelineTrack.liveTrimStart + Math.max(0.3, musicTimelineTrack.resDur - musicTimelineTrack.liveOffset)
                                                    var maxTe = win.musicLoop ? maxTeByClip : Math.min(win.musicTrackDur, maxTeByClip)
                                                    var minTe = musicTimelineTrack.liveTrimStart + 0.3
                                                    musicTimelineTrack.liveTrimEnd = Math.max(minTe, Math.min(maxTe, origTE + dt))
                                                }
                                                onReleased: {
                                                    var fte = Number(musicTimelineTrack.liveTrimEnd.toFixed(2))
                                                    musicTimelineTrack.dragRight = false
                                                    win.patchProject({music: {trim_end: fte}})
                                                }
                                            }
                                        }

                                        // Title + Timing Pill Overlay
                                        Rectangle {
                                            visible: musicBlock.width >= 90
                                            anchors.left: parent.left; anchors.leftMargin: 10
                                            anchors.verticalCenter: parent.verticalCenter
                                            height: 20; radius: 5; z: 6
                                            width: Math.min(musicBlock.width - 36, musicBadgeRow.implicitWidth + 10)
                                            color: "#CC09090B"
                                            RowLayout {
                                                id: musicBadgeRow
                                                anchors.fill: parent; anchors.leftMargin: 5; anchors.rightMargin: 5; spacing: 4
                                                VectorIcon { name: "music"; iconColor: "#34D399"; implicitWidth: 10; implicitHeight: 10 }
                                                Text {
                                                    text: (win.musicLoop ? "↻ " : "") + String(win.musicCfg.title || "Music")
                                                    color: "#FFFFFF"; font.pixelSize: 10; font.bold: true
                                                    elide: Text.ElideRight; Layout.fillWidth: true
                                                }
                                                Text {
                                                    visible: musicBlock.width >= 180
                                                    text: win.fmtTime(musicTimelineTrack.effOffset) + "–" + win.fmtTime(musicTimelineTrack.effOffset + musicTimelineTrack.effLen)
                                                    color: "#A7F3D0"; font.family: win.monoFont; font.pixelSize: 9
                                                }
                                            }
                                        }

                                        // Quick remove music button on block
                                        Rectangle {
                                            width: 16; height: 16; radius: 8
                                            anchors.top: parent.top; anchors.right: parent.right; anchors.topMargin: 2; anchors.rightMargin: 9
                                            color: musDelMa.containsMouse ? win.danger : "#CC111111"
                                            border.color: musDelMa.containsMouse ? win.danger : "#55FFFFFF"; border.width: 1; z: 8
                                            visible: musicBlock.width >= 48
                                            VectorIcon { anchors.centerIn: parent; name: "close"; iconColor: "#FFFFFF"; implicitWidth: 8; implicitHeight: 8 }
                                            MouseArea { id: musDelMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: studio.removeMusicFromProject() }
                                        }
                                    }

                                    // Synchronized Playhead Needle across Music Timeline
                                    Rectangle {
                                        x: Math.max(0, Math.min(musicTimelineTrack.width - 2, timelineTrack.playPx)) - 1
                                        y: 0; width: 2; height: parent.height; color: win.textPrimary; z: 12
                                    }
                                }

                                // BOTTOM: Left Transport + Timecode | Centered Cut/Trim Actions | Right 4-Mode Toolbar
                                Item {
                                    Layout.fillWidth: true; Layout.preferredHeight: 30

                                    RowLayout {
                                        anchors.left: parent.left; anchors.verticalCenter: parent.verticalCenter; spacing: 10

                                        Rectangle {
                                            width: 30; height: 30; radius: 15
                                            color: mainPlayer.playbackState === MediaPlayer.PlayingState ? win.accent : (playMa.containsMouse ? win.bgCardHover : win.bgCard)
                                            border.color: mainPlayer.playbackState === MediaPlayer.PlayingState ? win.accent : win.borderStrong; border.width: 1
                                            VectorIcon {
                                                anchors.centerIn: parent
                                                name: mainPlayer.playbackState === MediaPlayer.PlayingState ? "pause" : "play"
                                                iconColor: mainPlayer.playbackState === MediaPlayer.PlayingState ? win.accentText : win.textPrimary
                                                implicitWidth: 12; implicitHeight: 12
                                            }
                                            MouseArea { id: playMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.togglePlay() }
                                        }

                                        Text {
                                            text: {
                                                var p = mainPlayer.position / 1000.0
                                                if (win.timelineMode === "result") return win.fmtTime(win.sourceToResultTime(p)) + " / " + win.fmtTime(win.effectiveDuration())
                                                if (win.timelineMode === "cut") return win.fmtTime(Math.max(0, p - win.trimStart)) + " / " + win.fmtTime(Math.max(0, win.trimEnd - win.trimStart))
                                                return win.fmtTime(p) + " / " + win.fmtTime(win.clipDuration)
                                            }
                                            color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 12; font.bold: true
                                        }
                                    }

                                    // Centered Contextual Mode Actions
                                    RowLayout {
                                        anchors.centerIn: parent; spacing: 8

                                        StudioButton {
                                            visible: win.timelineMode === "result"
                                            iconName: "music"
                                            text: win.hasMusic ? "Change Music" : "+ Music"
                                            implicitHeight: 26; fontSize: 11
                                            variant: win.hasMusic ? "ghost" : "secondary"
                                            enabled: win.hasActiveClip
                                            onClicked: win.openMusicBrowser()
                                        }

                                        StudioButton {
                                            visible: win.timelineMode === "trim" && (win.trimStart > 0.05 || win.trimEnd < win.clipDuration - 0.05)
                                            text: "Reset Trim"; implicitHeight: 26; fontSize: 11; variant: "ghost"
                                            onClicked: win.patchProject({trim_start: 0.0, trim_end: Number(win.clipDuration.toFixed(2))})
                                        }

                                        StudioButton {
                                            visible: win.timelineMode === "cut"
                                            iconName: "scissors"; text: "+ Cut"; implicitHeight: 26; fontSize: 11
                                            enabled: win.hasActiveClip
                                            onClicked: win.addCutAtPlayhead()
                                        }

                                        StudioButton {
                                            visible: win.timelineMode === "cut" && (win.cutsList || []).length > 0
                                            text: "Clear (" + (win.cutsList || []).length + ")"
                                            implicitHeight: 26; fontSize: 11; variant: "ghost"
                                            onClicked: win.patchProject({cuts: []})
                                        }
                                    }

                                    // Right-Justified 4-Mode Segmented Toolbar
                                    Rectangle {
                                        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                                        height: 28; radius: 8
                                        implicitWidth: modeRow.implicitWidth + 6
                                        color: win.bgBase; border.color: win.borderSubtle; border.width: 1
                                        RowLayout {
                                            id: modeRow; anchors.centerIn: parent; spacing: 2
                                            Repeater {
                                                model: [
                                                    {id: "result", label: "Result"},
                                                    {id: "trim", label: "Trim"},
                                                    {id: "cut", label: "Cut"},
                                                    {id: "original", label: "Original"}
                                                ]
                                                delegate: Rectangle {
                                                    implicitHeight: 22; implicitWidth: mTxt.implicitWidth + 16; radius: 6
                                                    readonly property bool act: win.timelineMode === modelData.id
                                                    color: act ? win.accentSoft : (mMa.containsMouse ? win.bgCardHover : "transparent")
                                                    border.color: act ? win.accent : "transparent"; border.width: 1
                                                    Text {
                                                        id: mTxt; anchors.centerIn: parent; text: modelData.label
                                                        color: act ? win.accent : win.textMuted
                                                        font.family: win.uiFont; font.pixelSize: 11; font.bold: act
                                                    }
                                                    MouseArea {
                                                        id: mMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                        onClicked: {
                                                            win.pauseAllPlayers()
                                                            win.timelineMode = modelData.id
                                                            if (modelData.id !== "original") {
                                                                var p = mainPlayer.position / 1000.0
                                                                if (p < win.trimStart || p > win.trimEnd) win.seekTo(win.trimStart, false)
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                // Draggable vertical separator between Viewport and Controls
                Item {
                    id: splitDivider
                    anchors.left: leftPane.right; anchors.top: parent.top; anchors.bottom: parent.bottom
                    width: 1
                    z: 20

                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.top: parent.top; anchors.bottom: parent.bottom
                        width: paneSplitMa.pressed || paneSplitMa.containsMouse ? 3 : 1
                        color: paneSplitMa.pressed || paneSplitMa.containsMouse ? win.accent : win.borderSubtle
                    }

                    MouseArea {
                        id: paneSplitMa
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.top: parent.top; anchors.bottom: parent.bottom
                        width: 10
                        hoverEnabled: true
                        cursorShape: Qt.SplitHCursor
                        onPositionChanged: function(m) {
                            if (!pressed) return
                            var pt = mapToItem(editorSplit, m.x, m.y)
                            var frac = Math.max(0.28, Math.min(0.72, pt.x / Math.max(1, editorSplit.width)))
                            editorSplit.splitFraction = frac
                        }
                    }
                }

                // ---------- RIGHT PANE: SCROLLABLE STACKED BENTO CARDS ----------
                ScrollView {
                    id: rightPane
                    anchors.left: splitDivider.right; anchors.right: parent.right
                    anchors.top: parent.top; anchors.bottom: parent.bottom
                    clip: true
                    contentWidth: availableWidth
                    contentHeight: rightScrollContent.height
                    ScrollBar.vertical.policy: ScrollBar.AsNeeded

                    Item {
                        id: rightScrollContent
                        width: rightPane.availableWidth
                        height: rightCol.implicitHeight + 44

                        ColumnLayout {
                            id: rightCol
                            anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                            anchors.leftMargin: 20; anchors.rightMargin: 20; anchors.topMargin: 18
                            spacing: 14

                        RowLayout {
                            Layout.fillWidth: true; spacing: 8
                            Text { text: "Build Your Clip"; color: win.textPrimary; font.family: win.uiFont; font.pixelSize: 19; font.bold: true }
                            Item { Layout.fillWidth: true }
                            Text {
                                visible: win.hasActiveClip
                                text: studio.previewExportResolution(win.aspectRatio, "high_quality") + " · " + win.fmtTime(win.effectiveDuration())
                                color: win.textMuted; font.family: win.monoFont; font.pixelSize: 12
                            }
                            StudioButton { iconName: "grid"; text: "Snap"; implicitHeight: 26; fontSize: 11; active: win.gridSnap; onClicked: win.patchProject({grid_snap: !win.gridSnap}) }
                        }

                        GridLayout {
                            Layout.fillWidth: true
                            columns: 1
                            rowSpacing: 14; columnSpacing: 14

                            // ===== CARD 1: FORMAT & FIT =====
                            Rectangle {
                                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                                implicitHeight: fmtCol.implicitHeight + 32
                                radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                                ColumnLayout {
                                    id: fmtCol; anchors.fill: parent; anchors.margins: 16; spacing: 12

                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 6
                                        Text { text: "Format"; color: win.textPrimary; font.pixelSize: 15; font.bold: true }
                                        Item { Layout.fillWidth: true }
                                        StudioButton { visible: win.screenVisible; text: "Fit H"; implicitHeight: 22; fontSize: 10; variant: "ghost"; onClicked: win.patchProject({crop: {x: 0.5, y: 0.5, zoom: 1.0}}) }
                                        StudioButton { visible: win.screenVisible; text: "Fit W"; implicitHeight: 22; fontSize: 10; variant: "ghost"; onClicked: win.patchProject({crop: {x: 0.5, y: 0.5, zoom: win.fitWidthZoom()}}) }
                                        Text { text: "Screen"; color: win.textMuted; font.pixelSize: 11 }
                                        StudioSwitch { checked: win.screenVisible; onToggled: function(v) { win.patchProject({crop: {enabled: v}}) } }
                                    }

                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 8
                                        Repeater {
                                            model: [
                                                {id: "9:16", label: "9:16", boxW: 20, boxH: 34},
                                                {id: "16:9", label: "16:9", boxW: 34, boxH: 20},
                                                {id: "21:9", label: "21:9", boxW: 40, boxH: 17}
                                            ]
                                            delegate: Rectangle {
                                                Layout.fillWidth: true; Layout.preferredHeight: 88; radius: 10
                                                readonly property bool active: win.aspectRatio === modelData.id
                                                color: active ? win.accentSoft : (fmtMa.containsMouse ? win.bgCardHover : win.bgCard)
                                                border.color: active ? win.accent : (fmtMa.containsMouse ? win.borderStrong : win.borderSubtle)
                                                border.width: active ? 2 : 1
                                                ColumnLayout {
                                                    anchors.centerIn: parent; spacing: 6
                                                    Item {
                                                        Layout.alignment: Qt.AlignHCenter; width: 42; height: 36
                                                        Rectangle { anchors.centerIn: parent; width: modelData.boxW; height: modelData.boxH; radius: 3; color: "transparent"; border.color: active ? win.accent : win.textMuted; border.width: 1.8 }
                                                    }
                                                    Text { Layout.alignment: Qt.AlignHCenter; text: modelData.label; color: active ? win.textPrimary : win.textMuted; font.pixelSize: 12; font.bold: active }
                                                }
                                                MouseArea { id: fmtMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.patchProject({aspect_ratio: modelData.id}) }
                                            }
                                        }
                                    }

                                    RowLayout {
                                        visible: win.screenVisible
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Zoom " + Number(cropCfg.zoom || 1.0).toFixed(2) + "×"; color: win.textMuted; font.family: win.monoFont; font.pixelSize: 11; Layout.preferredWidth: 74 }
                                        StudioSlider {
                                            Layout.fillWidth: true; from: 0.15; to: 3.5; stepSize: 0.02
                                            value: Number(cropCfg.zoom || 1.0)
                                            onMoved: win.patchProject({crop: {zoom: Number(value.toFixed(2))}})
                                        }
                                    }
                                }
                            }

                            // ===== CARD 2: WEBCAM =====
                            Rectangle {
                                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                                implicitHeight: wcCol.implicitHeight + 32
                                radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                                ColumnLayout {
                                    id: wcCol; anchors.fill: parent; anchors.margins: 16; spacing: 10

                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 6
                                        Text { text: "Webcam"; color: win.textPrimary; font.pixelSize: 15; font.bold: true }
                                        Item { Layout.fillWidth: true }
                                        StudioButton { visible: win.webcamVisible && wcCfg.mode !== "split"; text: "Fill H"; implicitHeight: 22; fontSize: 10; variant: "ghost"; onClicked: win.fillWebcamHeight() }
                                        StudioButton { visible: win.webcamVisible && wcCfg.mode !== "split"; text: "Fill W"; implicitHeight: 22; fontSize: 10; variant: "ghost"; onClicked: win.fillWebcamWidth() }
                                        Text { visible: !win.hasWebcam; text: "No cam on clip"; color: win.textMuted; font.pixelSize: 11 }
                                    }

                                    GridLayout {
                                        Layout.fillWidth: true; columns: 3; rowSpacing: 8; columnSpacing: 8
                                        opacity: win.hasWebcam ? 1.0 : 0.45

                                        Rectangle {
                                            Layout.fillWidth: true; Layout.preferredHeight: 60; radius: 10
                                            readonly property bool active: win.webcamTileState === "off"
                                            color: active ? win.accentSoft : (wcOffMa.containsMouse ? win.bgCardHover : win.bgCard)
                                            border.color: active ? win.accent : (wcOffMa.containsMouse ? win.borderStrong : win.borderSubtle); border.width: active ? 2 : 1
                                            ColumnLayout {
                                                anchors.centerIn: parent; spacing: 4
                                                VectorIcon { Layout.alignment: Qt.AlignHCenter; name: "close"; iconColor: active ? win.accent : win.textMuted; implicitWidth: 15; implicitHeight: 15 }
                                                Text { Layout.alignment: Qt.AlignHCenter; text: "Off"; color: active ? win.textPrimary : win.textMuted; font.pixelSize: 11; font.bold: active }
                                            }
                                            MouseArea { id: wcOffMa; anchors.fill: parent; hoverEnabled: true; enabled: win.hasWebcam; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: win.patchProject({webcam: {enabled: false}}) }
                                        }

                                        Rectangle {
                                            Layout.fillWidth: true; Layout.preferredHeight: 60; radius: 10
                                            readonly property bool active: win.webcamTileState === "circle"
                                            color: active ? win.accentSoft : (wcCirMa.containsMouse ? win.bgCardHover : win.bgCard)
                                            border.color: active ? win.accent : (wcCirMa.containsMouse ? win.borderStrong : win.borderSubtle); border.width: active ? 2 : 1
                                            ColumnLayout {
                                                anchors.centerIn: parent; spacing: 4
                                                Rectangle { Layout.alignment: Qt.AlignHCenter; width: 20; height: 20; radius: 10; color: "transparent"; border.color: active ? win.accent : win.textMuted; border.width: 1.8 }
                                                Text { Layout.alignment: Qt.AlignHCenter; text: "Circle"; color: active ? win.textPrimary : win.textMuted; font.pixelSize: 11; font.bold: active }
                                            }
                                            MouseArea { id: wcCirMa; anchors.fill: parent; hoverEnabled: true; enabled: win.hasWebcam; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: win.patchProject({webcam: {enabled: true, mode: "floating", shape: "circle"}}) }
                                        }

                                        Rectangle {
                                            Layout.fillWidth: true; Layout.preferredHeight: 60; radius: 10
                                            readonly property bool active: win.webcamTileState === "square"
                                            color: active ? win.accentSoft : (wcSqMa.containsMouse ? win.bgCardHover : win.bgCard)
                                            border.color: active ? win.accent : (wcSqMa.containsMouse ? win.borderStrong : win.borderSubtle); border.width: active ? 2 : 1
                                            ColumnLayout {
                                                anchors.centerIn: parent; spacing: 4
                                                Rectangle { Layout.alignment: Qt.AlignHCenter; width: 32; height: 18; radius: 0; color: "transparent"; border.color: active ? win.accent : win.textMuted; border.width: 1.6 }
                                                Text { Layout.alignment: Qt.AlignHCenter; text: "Square"; color: active ? win.textPrimary : win.textMuted; font.pixelSize: 11; font.bold: active }
                                            }
                                            MouseArea { id: wcSqMa; anchors.fill: parent; hoverEnabled: true; enabled: win.hasWebcam; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: win.patchProject({webcam: {enabled: true, mode: "floating", shape: "square", corner_radius: 0.0}}) }
                                        }

                                        Rectangle {
                                            Layout.fillWidth: true; Layout.preferredHeight: 60; radius: 10
                                            readonly property bool active: win.webcamTileState === "rounded"
                                            color: active ? win.accentSoft : (wcRecMa.containsMouse ? win.bgCardHover : win.bgCard)
                                            border.color: active ? win.accent : (wcRecMa.containsMouse ? win.borderStrong : win.borderSubtle); border.width: active ? 2 : 1
                                            ColumnLayout {
                                                anchors.centerIn: parent; spacing: 4
                                                Rectangle { Layout.alignment: Qt.AlignHCenter; width: 32; height: 18; radius: 5; color: "transparent"; border.color: active ? win.accent : win.textMuted; border.width: 1.6 }
                                                Text { Layout.alignment: Qt.AlignHCenter; text: "Rounded"; color: active ? win.textPrimary : win.textMuted; font.pixelSize: 11; font.bold: active }
                                            }
                                            MouseArea { id: wcRecMa; anchors.fill: parent; hoverEnabled: true; enabled: win.hasWebcam; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: win.patchProject({webcam: {enabled: true, mode: "floating", shape: "rect", corner_radius: Math.max(0.08, Number(wcCfg.corner_radius || 0.16))}}) }
                                        }

                                        Rectangle {
                                            Layout.fillWidth: true; Layout.preferredHeight: 60; radius: 10
                                            readonly property bool active: win.webcamTileState === "split"
                                            color: active ? win.accentSoft : (wcSplMa.containsMouse ? win.bgCardHover : win.bgCard)
                                            border.color: active ? win.accent : (wcSplMa.containsMouse ? win.borderStrong : win.borderSubtle); border.width: active ? 2 : 1
                                            ColumnLayout {
                                                anchors.centerIn: parent; spacing: 4
                                                Rectangle {
                                                    Layout.alignment: Qt.AlignHCenter; width: 32; height: 18; radius: 3; color: "transparent"; border.color: active ? win.accent : win.textMuted; border.width: 1.6
                                                    Rectangle { anchors.left: parent.left; anchors.right: parent.right; y: 7; height: 1.5; color: active ? win.accent : win.textMuted }
                                                }
                                                Text { Layout.alignment: Qt.AlignHCenter; text: "Top Split"; color: active ? win.textPrimary : win.textMuted; font.pixelSize: 11; font.bold: active }
                                            }
                                            MouseArea { id: wcSplMa; anchors.fill: parent; hoverEnabled: true; enabled: win.hasWebcam; cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor; onClicked: win.patchProject({webcam: {enabled: true, mode: "split"}}) }
                                        }
                                    }

                                    // Live Auto-Center Face Tracking toggle
                                    RowLayout {
                                        visible: win.webcamVisible && wcCfg.mode !== "split"
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Auto-Center Face"; color: win.textMuted; font.pixelSize: 11; Layout.fillWidth: true }
                                        StudioSwitch {
                                            checked: Boolean(wcCfg.face_center)
                                            onToggled: function(v) {
                                                if (v) studio.computeFaceTrack()
                                                else win.patchProject({webcam: {face_center: false}})
                                            }
                                        }
                                    }

                                    RowLayout {
                                        visible: win.webcamTileState === "rounded"
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Corners"; color: win.textMuted; font.pixelSize: 11; Layout.preferredWidth: 50 }
                                        StudioSlider { Layout.fillWidth: true; from: 0.04; to: 0.35; stepSize: 0.02; value: Math.max(0.04, Number(wcCfg.corner_radius !== undefined ? wcCfg.corner_radius : 0.16)); onMoved: win.patchProject({webcam: {corner_radius: Number(value.toFixed(2))}}) }
                                    }

                                    RowLayout {
                                        visible: win.webcamVisible
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Sync " + Number(wcCfg.sync_offset || 0).toFixed(2) + "s"; color: win.textMuted; font.family: win.monoFont; font.pixelSize: 11; Layout.preferredWidth: 74 }
                                        StudioSlider { Layout.fillWidth: true; from: -2.0; to: 2.0; stepSize: 0.02; value: Math.max(-2.0, Math.min(2.0, Number(wcCfg.sync_offset || 0))); onMoved: { win.patchProject({webcam: {sync_offset: Number(value.toFixed(2))}}); win.syncSecondaryPlayers() } }
                                    }
                                }
                            }

                            // ===== CARD 3: AUDIO WITH PER-CHANNEL VOLUME SLIDERS =====
                            Rectangle {
                                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                                implicitHeight: audCol.implicitHeight + 32
                                radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                                ColumnLayout {
                                    id: audCol; anchors.fill: parent; anchors.margins: 16; spacing: 10

                                    RowLayout {
                                        Layout.fillWidth: true
                                        Text { text: "Audio"; color: win.textPrimary; font.pixelSize: 15; font.bold: true }
                                        Item { Layout.fillWidth: true }
                                        Text { text: "Live mix + auto-level"; color: win.textMuted; font.pixelSize: 11 }
                                    }

                                    Repeater {
                                        model: win.displayAudioTracks()
                                        delegate: Rectangle {
                                            Layout.fillWidth: true; Layout.preferredHeight: 54; radius: 10
                                            readonly property bool isOn: Boolean((audioCfg.tracks || {})[modelData.id])
                                            readonly property real chVol: Number((audioCfg.volumes || {})[modelData.id] !== undefined ? (audioCfg.volumes || {})[modelData.id] : 1.0)
                                            color: win.bgCard; border.color: isOn ? win.borderStrong : win.borderSubtle; border.width: 1

                                            ColumnLayout {
                                                anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; anchors.topMargin: 6; anchors.bottomMargin: 6; spacing: 2

                                                RowLayout {
                                                    Layout.fillWidth: true; spacing: 8
                                                    VectorIcon { name: win.iconForTrack(modelData.id); iconColor: isOn ? win.textPrimary : win.textMuted; implicitWidth: 14; implicitHeight: 14 }
                                                    Text {
                                                        text: modelData.label
                                                        color: isOn ? win.textPrimary : win.textMuted
                                                        font.pixelSize: 12; font.bold: isOn; Layout.fillWidth: true
                                                    }
                                                    Text {
                                                        text: isOn ? (Math.round(chVol * 100) + "%") : "MUTED"
                                                        color: isOn ? win.textMuted : win.danger
                                                        font.family: win.monoFont; font.pixelSize: 10
                                                    }
                                                    Rectangle {
                                                        width: 18; height: 18; radius: 9
                                                        color: isOn ? win.accentSoft : "transparent"
                                                        border.color: isOn ? win.accent : win.borderStrong; border.width: 1
                                                        Rectangle { anchors.centerIn: parent; width: 8; height: 8; radius: 4; color: isOn ? win.accent : "transparent" }
                                                        MouseArea {
                                                            anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                            onClicked: {
                                                                var t = Object.assign({}, audioCfg.tracks || {})
                                                                t[modelData.id] = !isOn
                                                                win.patchProject({audio: {tracks: t}})
                                                            }
                                                        }
                                                    }
                                                }

                                                StudioSlider {
                                                    Layout.fillWidth: true; implicitHeight: 16
                                                    enabled: isOn; opacity: isOn ? 1.0 : 0.35
                                                    from: 0.0; to: 1.5; stepSize: 0.05; value: chVol
                                                    onPressedChanged: {
                                                        if (!pressed) {
                                                            var v = Object.assign({}, audioCfg.volumes || {})
                                                            v[modelData.id] = Number(value.toFixed(2))
                                                            win.patchProject({audio: {volumes: v}})
                                                        }
                                                    }
                                                }
                                            }
                                        }
                                    }

                                    // Background Music Track Section (inside Audio Card)
                                    Rectangle { Layout.fillWidth: true; height: 1; color: win.borderSubtle; Layout.topMargin: 2 }

                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 6
                                        VectorIcon { name: "music"; iconColor: win.hasMusic ? "#34D399" : win.textMuted; implicitWidth: 14; implicitHeight: 14 }
                                        Text { text: "Background Music"; color: win.textPrimary; font.pixelSize: 13; font.bold: true }
                                        Item { Layout.fillWidth: true }
                                        StudioButton {
                                            visible: win.hasMusic
                                            text: "Change"; implicitHeight: 22; fontSize: 10; variant: "ghost"
                                            onClicked: win.openMusicBrowser()
                                        }
                                        StudioButton {
                                            visible: win.hasMusic
                                            text: "Remove"; implicitHeight: 22; fontSize: 10; variant: "ghost"
                                            onClicked: studio.removeMusicFromProject()
                                        }
                                    }

                                    StudioButton {
                                        visible: !win.hasMusic
                                        Layout.fillWidth: true; implicitHeight: 34
                                        iconName: "music"; text: "Browse Royalty-Free Music"; variant: "secondary"
                                        enabled: win.hasActiveClip
                                        onClicked: win.openMusicBrowser()
                                    }

                                    Rectangle {
                                        visible: win.hasMusic
                                        Layout.fillWidth: true
                                        implicitHeight: musCardCol.implicitHeight + 16
                                        radius: 10; color: win.bgCard
                                        border.color: win.musicEnabled ? "#10B981" : win.borderSubtle; border.width: 1

                                        ColumnLayout {
                                            id: musCardCol
                                            anchors.fill: parent; anchors.margins: 10; spacing: 6

                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 8
                                                ColumnLayout {
                                                    Layout.fillWidth: true; spacing: 1
                                                    Text {
                                                        text: String(win.musicCfg.title || "Music Track")
                                                        color: win.musicEnabled ? win.textPrimary : win.textMuted
                                                        font.pixelSize: 12; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true
                                                    }
                                                    Text {
                                                        text: (win.musicCfg.artist ? String(win.musicCfg.artist) : "Unknown Artist") + (win.musicCfg.license ? (" · " + win.musicCfg.license) : "")
                                                        color: win.textMuted; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true
                                                    }
                                                }
                                                Text {
                                                    readonly property real mVol: Number(win.musicCfg.volume !== undefined ? win.musicCfg.volume : 0.35)
                                                    text: win.musicEnabled ? (Math.round(mVol * 100) + "%") : "MUTED"
                                                    color: win.musicEnabled ? "#34D399" : win.danger
                                                    font.family: win.monoFont; font.pixelSize: 10
                                                }
                                                Rectangle {
                                                    width: 18; height: 18; radius: 9
                                                    color: win.musicEnabled ? "#3310B981" : "transparent"
                                                    border.color: win.musicEnabled ? "#10B981" : win.borderStrong; border.width: 1
                                                    Rectangle { anchors.centerIn: parent; width: 8; height: 8; radius: 4; color: win.musicEnabled ? "#10B981" : "transparent" }
                                                    MouseArea {
                                                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                        onClicked: win.patchProject({music: {enabled: !win.musicEnabled}})
                                                    }
                                                }
                                            }

                                            // Volume Slider
                                            StudioSlider {
                                                Layout.fillWidth: true; implicitHeight: 16
                                                enabled: win.musicEnabled; opacity: win.musicEnabled ? 1.0 : 0.35
                                                from: 0.0; to: 1.5; stepSize: 0.05
                                                value: Number(win.musicCfg.volume !== undefined ? win.musicCfg.volume : 0.35)
                                                onMoved: { musicPreviewAudioOut.volume = value }
                                                onPressedChanged: {
                                                    if (!pressed) win.patchProject({music: {volume: Number(value.toFixed(2))}})
                                                }
                                            }

                                            // Song Start Offset (Slip Edit: pick which section of a longer song plays!)
                                            ColumnLayout {
                                                visible: win.musicTrackDur > win.musicClipLen + 0.5
                                                Layout.fillWidth: true; spacing: 2
                                                RowLayout {
                                                    Layout.fillWidth: true
                                                    Text { text: "Song Section"; color: win.textMuted; font.pixelSize: 10 }
                                                    Item { Layout.fillWidth: true }
                                                    Text {
                                                        text: win.fmtTime(win.musicTrimStart) + " – " + win.fmtTime(win.musicTrimEnd) + " / " + win.fmtTime(win.musicTrackDur)
                                                        color: win.textMuted; font.family: win.monoFont; font.pixelSize: 10
                                                    }
                                                }
                                                StudioSlider {
                                                    Layout.fillWidth: true; implicitHeight: 16
                                                    enabled: win.musicEnabled; opacity: win.musicEnabled ? 1.0 : 0.35
                                                    from: 0.0
                                                    to: Math.max(0.1, win.musicTrackDur - win.musicClipLen)
                                                    stepSize: 0.25
                                                    value: Math.min(to, win.musicTrimStart)
                                                    onPressedChanged: {
                                                        if (!pressed) {
                                                            var ns = Number(value.toFixed(2))
                                                            var ne = Number(Math.min(win.musicTrackDur, ns + win.musicClipLen).toFixed(2))
                                                            win.patchProject({music: {trim_start: ns, trim_end: ne}})
                                                        }
                                                    }
                                                }
                                            }

                                            // Quick Loop + Fade In / Fade Out Controls
                                            RowLayout {
                                                Layout.fillWidth: true; spacing: 6
                                                StudioButton {
                                                    Layout.fillWidth: true; implicitHeight: 24; fontSize: 10
                                                    variant: win.musicLoop ? "secondary" : "ghost"
                                                    text: win.musicLoop ? "↻ Loop: On" : "↻ Loop: Off"
                                                    onClicked: {
                                                        var nextLoop = !win.musicLoop
                                                        var patch = {loop: nextLoop}
                                                        var maxEndForClip = win.musicTrimStart + Math.max(0.3, win.effectiveDuration() - win.musicOffset)
                                                        if (nextLoop) {
                                                            // If music ended at song duration before the clip ended, extend it to fill the clip!
                                                            if (win.musicTrimEnd >= win.musicTrackDur - 0.25 && maxEndForClip > win.musicTrimEnd + 0.1) {
                                                                patch.trim_end = Number(maxEndForClip.toFixed(2))
                                                            }
                                                        } else if (win.musicTrimEnd > win.musicTrackDur) {
                                                            patch.trim_end = Number(Math.max(win.musicTrimStart + 0.3, win.musicTrackDur).toFixed(2))
                                                        }
                                                        win.patchProject({music: patch})
                                                    }
                                                }
                                                StudioButton {
                                                    Layout.fillWidth: true; implicitHeight: 24; fontSize: 10; variant: "ghost"
                                                    readonly property real fi: Number(win.musicCfg.fade_in !== undefined ? win.musicCfg.fade_in : 0.5)
                                                    text: "In: " + fi.toFixed(1) + "s"
                                                    onClicked: {
                                                        var opts = [0.0, 0.5, 1.5, 3.0]
                                                        var next = opts[0]
                                                        for (var i = 0; i < opts.length; i++) if (opts[i] > fi + 0.05) { next = opts[i]; break }
                                                        win.patchProject({music: {fade_in: next}})
                                                    }
                                                }
                                                StudioButton {
                                                    Layout.fillWidth: true; implicitHeight: 24; fontSize: 10; variant: "ghost"
                                                    readonly property real fo: Number(win.musicCfg.fade_out !== undefined ? win.musicCfg.fade_out : 1.0)
                                                    text: "Out: " + fo.toFixed(1) + "s"
                                                    onClicked: {
                                                        var opts = [0.0, 1.0, 2.0, 4.0]
                                                        var next = opts[0]
                                                        for (var i = 0; i < opts.length; i++) if (opts[i] > fo + 0.05) { next = opts[i]; break }
                                                        win.patchProject({music: {fade_out: next}})
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                            }

                            // ===== CARD 4: TIKTOK CAPTIONS (TRANSCRIPTION & TRANSCRIPT) =====
                            Rectangle {
                                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                                implicitHeight: capCol.implicitHeight + 32
                                radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                                ColumnLayout {
                                    id: capCol; anchors.fill: parent; anchors.margins: 16; spacing: 11

                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 6
                                        Text { text: "TikTok Captions"; color: win.textPrimary; font.pixelSize: 15; font.bold: true }
                                        Item { Layout.fillWidth: true }
                                        StudioButton {
                                            readonly property string src: capCfg.source || "mic_discord"
                                            text: src === "mic_discord" ? "Mic + Discord" : (src === "discord" ? "Discord Only" : "Mic Only")
                                            implicitHeight: 22; fontSize: 10; variant: "ghost"
                                            onClicked: {
                                                var next = src === "mic_discord" ? "mic" : (src === "mic" ? "discord" : "mic_discord")
                                                win.patchProject({captions: {source: next}})
                                            }
                                        }
                                        StudioSwitch { checked: Boolean(capCfg.enabled); onToggled: function(v) { win.patchProject({captions: {enabled: v}}) } }
                                    }

                                    StudioButton {
                                        Layout.fillWidth: true; implicitHeight: 36; variant: "primary"; iconName: "sparkle"; fontSize: 13
                                        text: studio.busyText ? studio.busyText : "Auto-Caption (GPU)"
                                        enabled: win.hasActiveClip && !studio.busyText
                                        onClicked: studio.generateCaptions(capCfg.source || "mic_discord")
                                    }

                                    Rectangle {
                                        Layout.fillWidth: true; Layout.preferredHeight: 112
                                        radius: 10; color: win.bgCard; border.color: win.borderSubtle; border.width: 1; clip: true

                                        Text {
                                            visible: !(capCfg.segments && capCfg.segments.length > 0)
                                            anchors.centerIn: parent; text: "Click Auto-Caption to transcribe"
                                            color: win.textMuted; font.pixelSize: 12
                                        }

                                        ListView {
                                            anchors.fill: parent; anchors.margins: 8; spacing: 4; clip: true
                                            model: capCfg.segments || []
                                            delegate: RowLayout {
                                                width: parent ? parent.width : 240; spacing: 6
                                                Text {
                                                    text: win.fmtClock(modelData.start); color: win.accent; font.family: win.monoFont; font.pixelSize: 10
                                                    MouseArea {
                                                        anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                                        onClicked: win.seekTo((capCfg.timebase === "absolute" ? 0 : win.trimStart) + Number(modelData.start || 0))
                                                    }
                                                }
                                                TextField {
                                                    Layout.fillWidth: true; text: modelData.text || ""
                                                    color: win.textPrimary; font.family: win.uiFont; font.pixelSize: 12
                                                    selectionColor: win.accent; selectedTextColor: win.accentText
                                                    background: Rectangle { color: "transparent" }
                                                    HoverHandler { cursorShape: Qt.IBeamCursor }
                                                    onEditingFinished: studio.updateCaptionText(index, text)
                                                }
                                            }
                                        }
                                    }
                                }
                            }

                            // ===== CARD 5: VIDEO THEME (PRESETS + ANIMATED BORDERS + CAPTION STYLING) =====
                            Rectangle {
                                Layout.fillWidth: true; Layout.alignment: Qt.AlignTop
                                implicitHeight: thCol.implicitHeight + 32
                                radius: 14; color: win.bgPanel; border.color: win.borderSubtle; border.width: 1

                                ColumnLayout {
                                    id: thCol; anchors.fill: parent; anchors.margins: 16; spacing: 12

                                    Text { text: "Theme"; color: win.textPrimary; font.pixelSize: 15; font.bold: true }

                                    // Preset Themes
                                    Text { text: "Presets"; color: win.textMuted; font.pixelSize: 11 }
                                    Flow {
                                        Layout.fillWidth: true; spacing: 6
                                        Repeater {
                                            model: studio.videoThemes
                                            delegate: StudioButton {
                                                text: modelData.label; implicitHeight: 28; fontSize: 11
                                                active: win.videoThemeId === modelData.id
                                                onClicked: studio.applyVideoTheme(modelData.id)
                                            }
                                        }
                                    }

                                    Rectangle { Layout.fillWidth: true; height: 1; color: win.borderSubtle }

                                    // Cam Border Animation
                                    Text { text: "Webcam Border Animation"; color: win.textMuted; font.pixelSize: 11 }
                                    Flow {
                                        Layout.fillWidth: true; spacing: 6
                                        Repeater {
                                            model: [
                                                {id: "none", label: "None"},
                                                {id: "solid", label: "Solid"},
                                                {id: "audio", label: "Audio Reactive"},
                                                {id: "pulse", label: "Pulse"},
                                                {id: "neon", label: "Neon Sign"},
                                                {id: "wave", label: "Wave"},
                                                {id: "spin", label: "Spin"},
                                                {id: "rainbow", label: "Rainbow"}
                                            ]
                                            delegate: StudioButton {
                                                text: modelData.label; implicitHeight: 26; fontSize: 11
                                                active: (wcCfg.border_mode || "none") === modelData.id
                                                onClicked: win.patchProject({webcam: {border_mode: modelData.id}})
                                            }
                                        }
                                    }

                                    // Border Color (shown when border animation uses a color)
                                    RowLayout {
                                        visible: (wcCfg.border_mode || "none") !== "none" && (wcCfg.border_mode || "none") !== "rainbow"
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Border Color"; color: win.textMuted; font.pixelSize: 11 }
                                        Repeater {
                                            model: ["#FFFFFF", "#FF2E93", "#22D3EE", "#A855F7", "#FFD700", "#4ADE80", "#EF4444", "#FB923C"]
                                            delegate: Rectangle {
                                                width: 20; height: 20; radius: 10; color: modelData
                                                border.color: (wcCfg.border_color || "#FFFFFF") === modelData ? win.textPrimary : win.borderSubtle
                                                border.width: (wcCfg.border_color || "#FFFFFF") === modelData ? 2.5 : 1
                                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.patchProject({webcam: {border_color: modelData}}) }
                                            }
                                        }
                                        Item { Layout.fillWidth: true }
                                    }

                                    Rectangle { Layout.fillWidth: true; height: 1; color: win.borderSubtle }

                                    // Caption Font Dropdown + Bold + Size
                                    Text { text: "Caption Typography"; color: win.textMuted; font.pixelSize: 11 }
                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 6
                                        Rectangle {
                                            id: fontPickerBtn
                                            Layout.fillWidth: true; implicitHeight: 30; radius: 7
                                            color: fpMa.containsMouse ? win.bgCardHover : win.bgCard
                                            border.color: fontMenu.opened ? win.accent : win.borderSubtle; border.width: 1
                                            RowLayout {
                                                anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 8
                                                Text { text: capCfg.font_family || "Noto Sans"; color: win.textPrimary; font.family: capCfg.font_family || "Noto Sans"; font.pixelSize: 12; elide: Text.ElideRight; Layout.fillWidth: true }
                                                VectorIcon { name: "chev_down"; iconColor: win.textMuted; implicitWidth: 12; implicitHeight: 12 }
                                            }
                                            MouseArea { id: fpMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (fontMenu.opened) fontMenu.close(); else fontMenu.open() }

                                            Popup {
                                                id: fontMenu
                                                y: parent.height + 4; width: parent.width; padding: 4
                                                closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
                                                implicitHeight: Math.min(220, fontListCol.implicitHeight + 8)
                                                background: Rectangle { radius: 8; color: win.bgPanel; border.color: win.accent; border.width: 1 }
                                                ColumnLayout {
                                                    id: fontListCol; width: parent.width; spacing: 2
                                                    Repeater {
                                                        model: studio.captionFonts
                                                        delegate: Rectangle {
                                                            Layout.fillWidth: true; implicitHeight: 28; radius: 5
                                                            color: fmMa.containsMouse ? win.accentSoft : "transparent"
                                                            Text {
                                                                anchors.verticalCenter: parent.verticalCenter; anchors.left: parent.left; anchors.leftMargin: 8
                                                                text: modelData; font.family: modelData; font.bold: true; font.pixelSize: 12
                                                                color: (capCfg.font_family || "Noto Sans") === modelData ? win.accent : win.textPrimary
                                                            }
                                                            MouseArea {
                                                                id: fmMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                                onClicked: { win.patchProject({captions: {font_family: modelData}}); fontMenu.close() }
                                                            }
                                                        }
                                                    }
                                                }
                                            }
                                        }

                                        StudioButton {
                                            text: "B"; implicitWidth: 32; implicitHeight: 30; fontSize: 13
                                            active: capCfg.bold !== false
                                            onClicked: win.patchProject({captions: {bold: !(capCfg.bold !== false)}})
                                        }
                                    }

                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Size " + Number(capCfg.font_size || 68) + "px"; color: win.textMuted; font.family: win.monoFont; font.pixelSize: 11; Layout.preferredWidth: 70 }
                                        StudioSlider { Layout.fillWidth: true; from: 36; to: 110; stepSize: 2; value: Number(capCfg.font_size || 68); onMoved: win.patchProject({captions: {font_size: Math.round(value)}}) }
                                    }

                                    // Word Pop Color & Text Color
                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Word Pop"; color: win.textMuted; font.pixelSize: 11; Layout.preferredWidth: 64 }
                                        Repeater {
                                            model: ["#FFE600", "#FF2E93", "#22D3EE", "#A855F7", "#4ADE80", "#FFFFFF", "#FB923C"]
                                            delegate: Rectangle {
                                                width: 20; height: 20; radius: 10; color: modelData
                                                border.color: (capCfg.highlight_color || "#FFE600") === modelData ? win.textPrimary : win.borderSubtle
                                                border.width: (capCfg.highlight_color || "#FFE600") === modelData ? 2.5 : 1
                                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.patchProject({captions: {highlight_color: modelData}}) }
                                            }
                                        }
                                        Item { Layout.fillWidth: true }
                                    }

                                    RowLayout {
                                        Layout.fillWidth: true; spacing: 8
                                        Text { text: "Text Color"; color: win.textMuted; font.pixelSize: 11; Layout.preferredWidth: 64 }
                                        Repeater {
                                            model: ["#FFFFFF", "#F8FAFC", "#FFE600", "#FFD1DF", "#CBD5E1"]
                                            delegate: Rectangle {
                                                width: 20; height: 20; radius: 10; color: modelData
                                                border.color: (capCfg.text_color || "#FFFFFF") === modelData ? win.accent : win.borderSubtle
                                                border.width: (capCfg.text_color || "#FFFFFF") === modelData ? 2.5 : 1
                                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.patchProject({captions: {text_color: modelData}}) }
                                            }
                                        }
                                        Item { Layout.fillWidth: true }
                                    }
                                }
                            }
                        }
                        }
                    }
                }
            }

            // ==================== POLISHED BOTTOM FILMSTRIP DOCK ====================
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: win.filmstripOpen ? 98 : 44
                Behavior on Layout.preferredHeight { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }

                Rectangle {
                    anchors.fill: parent
                    anchors.leftMargin: 16; anchors.rightMargin: 16; anchors.topMargin: 6; anchors.bottomMargin: 10
                    radius: 12
                    color: win.bgPanel
                    border.color: win.borderSubtle; border.width: 1

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 14; anchors.rightMargin: 12
                        spacing: 12

                        Text {
                            visible: win.filmstripOpen && studio.clips.length === 0
                            text: "No clips yet — press Super+PgDn to save a clip"
                            color: win.textMuted; font.pixelSize: 12; Layout.fillWidth: true
                        }

                        ListView {
                            visible: win.filmstripOpen && studio.clips.length > 0
                            Layout.fillWidth: true; Layout.preferredHeight: 62
                            orientation: ListView.Horizontal; spacing: 10; clip: true
                            model: studio.clips

                            delegate: Item {
                                id: fsItem
                                width: 112; height: 62
                                readonly property bool selected: activeClip.clip_id === modelData.clip_id

                                Item {
                                    id: fsMask; anchors.fill: parent; layer.enabled: true; visible: false
                                    Rectangle { anchors.fill: parent; radius: 8; color: "#FFFFFF" }
                                }

                                Rectangle {
                                    anchors.fill: parent; radius: 8; color: win.bgCard
                                    layer.enabled: true
                                    layer.effect: MultiEffect { maskEnabled: true; maskSource: fsMask }

                                    Image {
                                        anchors.fill: parent
                                        source: modelData.thumbnail ? ("file://" + modelData.thumbnail) : ""
                                        fillMode: Image.PreserveAspectCrop; asynchronous: true
                                    }

                                    Rectangle {
                                        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 5
                                        radius: 4; color: "#CC000000"; width: fsDur.implicitWidth + 8; height: 16
                                        Text { id: fsDur; anchors.centerIn: parent; text: win.fmtClock(modelData.duration_seconds); color: "#FFFFFF"; font.family: win.monoFont; font.pixelSize: 10; font.bold: true }
                                    }
                                }

                                // Crisp selection highlight border rendered ON TOP of the rounded thumbnail
                                Rectangle {
                                    anchors.fill: parent; radius: 8; color: "transparent"; z: 5
                                    border.color: fsItem.selected ? win.accent : (fsMa.containsMouse ? win.borderStrong : win.borderSubtle)
                                    border.width: fsItem.selected ? 2 : 1
                                }

                                MouseArea { id: fsMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: studio.selectClip(modelData.clip_id) }
                            }
                        }

                        Text {
                            visible: !win.filmstripOpen
                            text: "Recent Clips (" + studio.clips.length + ")" + (win.hasActiveClip ? ("  ·  " + activeClip.clip_id) : "")
                            color: win.textMuted; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideRight
                        }

                        // Clean borderless collapse/expand chevron (no ugly box!)
                        Item {
                            implicitWidth: 28; implicitHeight: 28
                            VectorIcon {
                                anchors.centerIn: parent
                                name: win.filmstripOpen ? "chev_down" : "chev_up"
                                iconColor: colMa.containsMouse ? win.textPrimary : win.textMuted
                                implicitWidth: 15; implicitHeight: 15
                            }
                            MouseArea { id: colMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: win.filmstripOpen = !win.filmstripOpen }
                        }
                    }
                }
            }
        }
    }

    // ==================== TOP-CENTER TOAST BANNER (ALWAYS ON TOP) ====================
    Item {
        id: toastWrap
        readonly property bool shown: win.toastMsg.length > 0 || win.lastExportPath.length > 0
        visible: opacity > 0.01
        opacity: shown ? 1.0 : 0.0
        anchors.horizontalCenter: parent.horizontalCenter
        y: shown ? 74 : 60
        z: 500
        implicitWidth: Math.min(parent.width - 48, Math.max(280, toastRow.implicitWidth + 40))
        implicitHeight: 52

        Behavior on opacity { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
        Behavior on y { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }

        // Soft elevation halo so the toast stands out cleanly over video & cards
        Rectangle {
            anchors.fill: parent; anchors.margins: -4; radius: 18
            color: "#66000000"
        }

        Rectangle {
            anchors.fill: parent; radius: 14
            color: win.toastError ? win.dangerSoft : win.bgPanel
            border.color: win.toastError ? win.danger : win.accent
            border.width: 1.5

            RowLayout {
                id: toastRow
                anchors.centerIn: parent
                spacing: 12

                // Status dot
                Rectangle {
                    width: 10; height: 10; radius: 5
                    color: win.toastError ? win.danger : win.accent
                }

                Text {
                    text: win.toastMsg.length > 0 ? win.toastMsg : "Export ready"
                    color: win.textPrimary
                    font.family: win.uiFont
                    font.pixelSize: 13
                    font.bold: true
                }

                StudioButton {
                    visible: win.lastExportPath.length > 0
                    text: "Open Folder"; implicitHeight: 30; fontSize: 12; variant: "primary"
                    onClicked: studio.openFolder(win.lastExportPath)
                }

                StudioButton {
                    visible: win.lastExportPath.length > 0
                    text: "Copy Path"; implicitHeight: 30; fontSize: 12
                    onClicked: studio.copyText(win.lastExportPath)
                }

                Rectangle {
                    width: 26; height: 26; radius: 13
                    color: tCloseMa.containsMouse ? win.bgCardHover : "transparent"
                    VectorIcon { anchors.centerIn: parent; name: "close"; iconColor: tCloseMa.containsMouse ? win.textPrimary : win.textMuted; implicitWidth: 12; implicitHeight: 12 }
                    MouseArea {
                        id: tCloseMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: { win.toastMsg = ""; win.lastExportPath = "" }
                    }
                }
            }
        }
    }

    // ==================== EXPORT DIALOG (SYMMETRICAL PADDING: 0) ====================
    Popup {
        id: exportDialog
        anchors.centerIn: parent; width: 468; padding: 0; implicitHeight: expCol.implicitHeight + 48; modal: true
        Overlay.modal: Rectangle { color: "#AA000000" }
        background: Rectangle { radius: 14; color: win.bgPanel; border.color: win.accent; border.width: 1 }

        ColumnLayout {
            id: expCol; anchors.fill: parent; anchors.margins: 24; spacing: 14

            Text { text: "Export MP4"; color: win.textPrimary; font.pixelSize: 17; font.bold: true }

            Rectangle {
                Layout.fillWidth: true; implicitHeight: sumCol.implicitHeight + 20; radius: 10; color: win.bgCard; border.color: win.borderSubtle
                ColumnLayout {
                    id: sumCol; anchors.fill: parent; anchors.margins: 12; spacing: 4
                    Text { text: studio.previewExportResolution(win.aspectRatio, win.selectedExportPreset) + " (" + win.aspectRatio + ") · H.264 MP4 (NVENC)"; color: win.textPrimary; font.pixelSize: 13; font.bold: true }
                    Text { text: "Length: " + win.fmtTime(Math.max(0, win.trimEnd - win.trimStart)) + " · Audio: " + win.enabledAudioSummary() + (win.webcamVisible ? (" · Cam: " + win.webcamTileState) : "") + (capCfg.enabled ? " · Captions" : ""); color: win.textMuted; font.pixelSize: 11; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true; spacing: 8
                Repeater {
                    model: studio.exportPresets
                    delegate: Rectangle {
                        Layout.fillWidth: true; implicitHeight: 50; radius: 10
                        readonly property bool chosen: win.selectedExportPreset === modelData.id
                        color: chosen ? win.accentSoft : (pMa.containsMouse ? win.bgCardHover : win.bgCard)
                        border.color: chosen ? win.accent : win.borderSubtle; border.width: chosen ? 1.5 : 1
                        ColumnLayout {
                            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 12; anchors.topMargin: 7; anchors.bottomMargin: 7; spacing: 2
                            Text { text: modelData.label; color: chosen ? win.accent : win.textPrimary; font.pixelSize: 12; font.bold: true }
                            Text { text: modelData.description; color: win.textMuted; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true }
                        }
                        MouseArea { id: pMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { win.selectedExportPreset = modelData.id; win.patchProject({export_preset: modelData.id}) } }
                    }
                }
            }

            TextField {
                id: exportNameField; Layout.fillWidth: true; implicitHeight: 36; color: win.textPrimary; font.family: win.monoFont; font.pixelSize: 12
                selectionColor: win.accent; selectedTextColor: win.accentText
                background: Rectangle { radius: 8; color: win.bgCard; border.color: exportNameField.activeFocus ? win.accent : win.borderSubtle }
                HoverHandler { cursorShape: Qt.IBeamCursor }
            }

            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Item { Layout.fillWidth: true }
                StudioButton { text: "Cancel"; variant: "secondary"; onClicked: exportDialog.close() }
                StudioButton { text: "Export MP4"; variant: "primary"; onClicked: { exportDialog.close(); studio.exportCurrentWithName(win.selectedExportPreset, exportNameField.text) } }
            }
        }
    }

    // ==================== DELETE CONFIRMATION DIALOG (SYMMETRICAL PADDING: 0) ====================
    Popup {
        id: deleteDialog
        anchors.centerIn: parent; width: 430; padding: 0; implicitHeight: delCol.implicitHeight + 48; modal: true
        Overlay.modal: Rectangle { color: "#AA000000" }
        background: Rectangle { radius: 14; color: win.bgPanel; border.color: win.danger; border.width: 1 }

        ColumnLayout {
            id: delCol; anchors.fill: parent; anchors.margins: 24; spacing: 14

            Text { text: "Delete permanently?"; color: win.textPrimary; font.pixelSize: 17; font.bold: true }
            Text {
                Layout.fillWidth: true; wrapMode: Text.WordWrap; color: win.textMuted; font.pixelSize: 12
                text: win.pendingDeleteClip
                    ? ("Permanently delete \"" + win.pendingDeleteClip.clip_id + "\" (" + (win.pendingDeleteClip.size_bytes / (1024 * 1024)).toFixed(1) + " MB)" + (win.pendingDeleteClip.webcam_path ? " and its paired webcam file" : "") + " from your HDD?\n\nThis removes the files from disk and cannot be undone.")
                    : ""
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Item { Layout.fillWidth: true }
                StudioButton { text: "Cancel"; variant: "secondary"; onClicked: deleteDialog.close() }
                StudioButton { text: "Delete Permanently"; variant: "danger"; onClicked: { var t = win.pendingDeleteClip; deleteDialog.close(); if (t) studio.deleteClipById(t.clip_id); win.pendingDeleteClip = null } }
            }
        }
    }

    // ==================== ROYALTY-FREE MUSIC LIBRARY MODAL ====================
    Popup {
        id: musicDialog
        anchors.centerIn: parent
        width: Math.min(780, Math.max(540, win.width - 100))
        height: Math.min(620, Math.max(460, win.height - 90))
        padding: 0; modal: true
        onClosed: win.stopMusicAudition()
        Overlay.modal: Rectangle { color: "#AA000000" }
        background: Rectangle { radius: 14; color: win.bgPanel; border.color: win.borderStrong; border.width: 1 }

        ColumnLayout {
            anchors.fill: parent; anchors.margins: 20; spacing: 12

            // Header + Tabs (Search Online / Downloaded)
            RowLayout {
                Layout.fillWidth: true; spacing: 10
                VectorIcon { name: "music"; iconColor: "#34D399"; implicitWidth: 18; implicitHeight: 18 }
                ColumnLayout {
                    spacing: 1
                    Text { text: "Royalty-Free Music Library"; color: win.textPrimary; font.pixelSize: 16; font.bold: true }
                    Text { text: "Openverse Creative Commons catalog · Stream, download & add straight to your timeline"; color: win.textMuted; font.pixelSize: 11 }
                }
                Item { Layout.fillWidth: true }

                // Tab Switcher
                Rectangle {
                    height: 30; radius: 8; implicitWidth: musTabRow.implicitWidth + 6
                    color: win.bgBase; border.color: win.borderSubtle; border.width: 1
                    RowLayout {
                        id: musTabRow; anchors.centerIn: parent; spacing: 2
                        Repeater {
                            model: [
                                {id: "search", label: "Search Online"},
                                {id: "downloaded", label: "Downloaded (" + (studio.downloadedMusic || []).length + ")"}
                            ]
                            delegate: Rectangle {
                                implicitHeight: 24; implicitWidth: mtTxt.implicitWidth + 16; radius: 6
                                readonly property bool act: win.musicBrowserTab === modelData.id
                                color: act ? win.accentSoft : (mtMa.containsMouse ? win.bgCardHover : "transparent")
                                border.color: act ? win.accent : "transparent"; border.width: 1
                                Text { id: mtTxt; anchors.centerIn: parent; text: modelData.label; color: act ? win.accent : win.textMuted; font.pixelSize: 11; font.bold: act }
                                MouseArea {
                                    id: mtMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        win.musicBrowserTab = modelData.id
                                        if (modelData.id === "downloaded") studio.refreshDownloadedMusic()
                                    }
                                }
                            }
                        }
                    }
                }

                Rectangle {
                    width: 28; height: 28; radius: 14
                    color: mCloseMa.containsMouse ? win.bgCardHover : "transparent"
                    VectorIcon { anchors.centerIn: parent; name: "close"; iconColor: mCloseMa.containsMouse ? win.textPrimary : win.textMuted; implicitWidth: 12; implicitHeight: 12 }
                    MouseArea { id: mCloseMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: musicDialog.close() }
                }
            }

            // Search Controls + License Filter (visible on Search tab)
            ColumnLayout {
                visible: win.musicBrowserTab === "search"
                Layout.fillWidth: true; spacing: 8

                RowLayout {
                    Layout.fillWidth: true; spacing: 8
                    TextField {
                        id: musicSearchField
                        Layout.fillWidth: true; implicitHeight: 36
                        placeholderText: "Search genres, moods, instruments, artists (e.g. lofi, synthwave, epic piano)…"
                        placeholderTextColor: win.textMuted
                        color: win.textPrimary; font.pixelSize: 12
                        selectionColor: win.accent; selectedTextColor: win.accentText
                        background: Rectangle { radius: 8; color: win.bgCard; border.color: musicSearchField.activeFocus ? win.accent : win.borderSubtle }
                        HoverHandler { cursorShape: Qt.IBeamCursor }
                        onAccepted: {
                            win.musicLastQuery = text.trim()
                            studio.searchMusic(win.musicLastQuery, win.musicLicenseFilter, 1)
                        }
                    }

                    StudioButton {
                        iconName: "search"; text: studio.musicSearching ? "Searching…" : "Search"
                        implicitHeight: 36; variant: "primary"
                        enabled: !studio.musicSearching
                        onClicked: {
                            win.musicLastQuery = musicSearchField.text.trim()
                            studio.searchMusic(win.musicLastQuery, win.musicLicenseFilter, 1)
                        }
                    }
                }

                // Mood / Genre Chips + License Filter
                RowLayout {
                    Layout.fillWidth: true; spacing: 8

                    Flickable {
                        Layout.fillWidth: true; implicitHeight: 26
                        contentWidth: moodRow.implicitWidth; clip: true
                        Row {
                            id: moodRow; spacing: 5
                            Repeater {
                                model: studio.musicMoods
                                delegate: Rectangle {
                                    height: 24; width: moodLbl.implicitWidth + 16; radius: 12
                                    readonly property bool activeMood: musicSearchField.text.trim().toLowerCase() === String(modelData.query).toLowerCase()
                                    color: activeMood ? win.accentSoft : (moodMa.containsMouse ? win.bgCardHover : win.bgCard)
                                    border.color: activeMood ? win.accent : win.borderSubtle; border.width: 1
                                    Text { id: moodLbl; anchors.centerIn: parent; text: modelData.label; color: activeMood ? win.accent : win.textMuted; font.pixelSize: 11; font.bold: activeMood }
                                    MouseArea {
                                        id: moodMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            musicSearchField.text = modelData.query
                                            win.musicLastQuery = modelData.query
                                            studio.searchMusic(modelData.query, win.musicLicenseFilter, 1)
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // License Safety Toggle
                    Rectangle {
                        height: 26; radius: 7; implicitWidth: licRow.implicitWidth + 4
                        color: win.bgBase; border.color: win.borderSubtle; border.width: 1
                        RowLayout {
                            id: licRow; anchors.centerIn: parent; spacing: 2
                            Repeater {
                                model: [
                                    {id: "commercial", label: "Commercial Safe"},
                                    {id: "cc0", label: "CC0"},
                                    {id: "all", label: "All CC"}
                                ]
                                delegate: Rectangle {
                                    implicitHeight: 20; implicitWidth: lTxt.implicitWidth + 12; radius: 5
                                    readonly property bool act: win.musicLicenseFilter === modelData.id
                                    color: act ? "#3310B981" : (lMa.containsMouse ? win.bgCardHover : "transparent")
                                    border.color: act ? "#10B981" : "transparent"; border.width: 1
                                    Text { id: lTxt; anchors.centerIn: parent; text: modelData.label; color: act ? "#34D399" : win.textMuted; font.pixelSize: 10; font.bold: act }
                                    MouseArea {
                                        id: lMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            win.musicLicenseFilter = modelData.id
                                            studio.searchMusic(musicSearchField.text.trim(), win.musicLicenseFilter, 1)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Track Results List
            Rectangle {
                Layout.fillWidth: true; Layout.fillHeight: true; radius: 10
                color: win.bgBase; border.color: win.borderSubtle; border.width: 1; clip: true

                readonly property var activeList: win.musicBrowserTab === "downloaded" ? (studio.downloadedMusic || []) : (studio.musicResults || [])

                // Empty / Loading / Error State
                ColumnLayout {
                    anchors.centerIn: parent; spacing: 8
                    visible: parent.activeList.length === 0
                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: {
                            if (win.musicBrowserTab === "search" && studio.musicSearching) return "Searching royalty-free music catalog…"
                            if (win.musicBrowserTab === "search" && studio.musicSearchError.length > 0) return studio.musicSearchError
                            if (win.musicBrowserTab === "downloaded") return "No downloaded music yet — search online to download tracks."
                            return "No tracks found. Try another keyword or switch license filter to All CC."
                        }
                        color: (win.musicBrowserTab === "search" && studio.musicSearchError.length > 0) ? win.danger : win.textMuted
                        font.pixelSize: 12
                    }
                }

                ListView {
                    id: musicListView
                    anchors.fill: parent; anchors.margins: 8; spacing: 6; clip: true
                    model: parent.activeList
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    delegate: Rectangle {
                        width: musicListView.width; height: 58; radius: 9
                        readonly property bool isAuditioning: win.auditionTrackId === String(modelData.id || "") && musicAuditionPlayer.playbackState === MediaPlayer.PlayingState
                        readonly property bool isDownloading: studio.musicDownloadingId === String(modelData.id || "")
                        readonly property bool isCurrentTrack: win.hasMusic && String(win.musicCfg.track_id || "") === String(modelData.id || "")
                        color: isAuditioning ? win.accentSoft : (rowMa.containsMouse ? win.bgCardHover : win.bgCard)
                        border.color: isAuditioning ? win.accent : (isCurrentTrack ? "#10B981" : win.borderSubtle); border.width: 1

                        MouseArea { id: rowMa; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }

                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 10; spacing: 10

                            // Play / Pause Audition Button
                            Rectangle {
                                width: 34; height: 34; radius: 17
                                color: isAuditioning ? win.accent : (audMa.containsMouse ? win.bgPanel : win.bgBase)
                                border.color: isAuditioning ? win.accent : win.borderStrong; border.width: 1
                                VectorIcon {
                                    anchors.centerIn: parent
                                    name: isAuditioning ? "pause" : "play"
                                    iconColor: isAuditioning ? win.accentText : win.textPrimary
                                    implicitWidth: 12; implicitHeight: 12
                                }
                                MouseArea {
                                    id: audMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: win.toggleMusicAudition(modelData)
                                }
                            }

                            // Track Title, Artist, License & Genres
                            ColumnLayout {
                                Layout.fillWidth: true; spacing: 3
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 6
                                    Text {
                                        text: String(modelData.title || "Untitled")
                                        color: win.textPrimary; font.pixelSize: 12; font.bold: true
                                        elide: Text.ElideRight; Layout.fillWidth: true
                                    }
                                    Rectangle {
                                        visible: Boolean(modelData.license)
                                        implicitHeight: 18; implicitWidth: licBadgeTxt.implicitWidth + 10; radius: 4
                                        color: "#2210B981"; border.color: "#5510B981"; border.width: 1
                                        Text { id: licBadgeTxt; anchors.centerIn: parent; text: String(modelData.license || ""); color: "#34D399"; font.pixelSize: 9; font.bold: true }
                                    }
                                }
                                RowLayout {
                                    Layout.fillWidth: true; spacing: 8
                                    Text {
                                        text: String(modelData.artist || "Unknown Artist")
                                        color: win.textMuted; font.pixelSize: 11; elide: Text.ElideRight
                                    }
                                    Text {
                                        visible: (modelData.genres || []).length > 0
                                        text: "· " + (modelData.genres || []).join(", ")
                                        color: win.textMuted; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true
                                    }
                                }
                            }

                            // Duration
                            Text {
                                text: Number(modelData.duration || 0) > 0 ? win.fmtClock(modelData.duration) : "—"
                                color: win.textMuted; font.family: win.monoFont; font.pixelSize: 11
                            }

                            // Download & Add / Use Track Button
                            StudioButton {
                                implicitHeight: 30; fontSize: 11
                                variant: isCurrentTrack ? "ghost" : (modelData.downloaded ? "secondary" : "primary")
                                enabled: studio.musicDownloadingId.length === 0
                                text: {
                                    if (isDownloading) return "Downloading…"
                                    if (isCurrentTrack) return "Active ✓"
                                    return modelData.downloaded ? "Use Track" : "Download & Add"
                                }
                                onClicked: studio.downloadAndUseMusic(JSON.stringify(modelData), win.effectiveDuration())
                            }

                            // Delete cached file button (only on Downloaded tab)
                            Rectangle {
                                visible: win.musicBrowserTab === "downloaded"
                                width: 24; height: 24; radius: 6
                                color: dlDelMa.containsMouse ? win.dangerSoft : "transparent"
                                border.color: dlDelMa.containsMouse ? win.danger : "transparent"; border.width: 1
                                VectorIcon { anchors.centerIn: parent; name: "close"; iconColor: dlDelMa.containsMouse ? win.danger : win.textMuted; implicitWidth: 10; implicitHeight: 10 }
                                MouseArea {
                                    id: dlDelMa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        if (win.auditionTrackId === String(modelData.id || "")) win.stopMusicAudition()
                                        studio.deleteDownloadedMusic(String(modelData.id || ""))
                                    }
                                }
                            }
                        }
                    }

                    footer: Item {
                        width: musicListView.width
                        height: (win.musicBrowserTab === "search" && studio.musicPage < studio.musicPageCount && (studio.musicResults || []).length > 0) ? 44 : 0
                        visible: height > 0
                        StudioButton {
                            anchors.centerIn: parent
                            text: studio.musicSearching ? "Loading…" : "Load More Tracks (Page " + (studio.musicPage + 1) + " of " + studio.musicPageCount + ")"
                            variant: "secondary"; implicitHeight: 30; fontSize: 11
                            enabled: !studio.musicSearching
                            onClicked: studio.searchMusic(musicSearchField.text.trim(), win.musicLicenseFilter, studio.musicPage + 1)
                        }
                    }
                }
            }

            // Footer
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Text {
                    text: win.musicBrowserTab === "search"
                        ? (studio.musicResultCount > 0 ? ("Showing " + (studio.musicResults || []).length + " of " + studio.musicResultCount + "+ tracks · Downloaded tracks are cached locally for instant reuse") : "Powered by Openverse Creative Commons Audio")
                        : "Stored in ~/.local/share/screen-studio/music"
                    color: win.textMuted; font.pixelSize: 10; elide: Text.ElideRight; Layout.fillWidth: true
                }
                StudioButton { text: "Close"; variant: "secondary"; onClicked: musicDialog.close() }
            }
        }
    }
}
