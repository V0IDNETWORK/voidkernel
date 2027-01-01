import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    visible: true
        width: Math.min(1180, Screen.desktopAvailableWidth); height: Math.min(720, Screen.desktopAvailableHeight - 48)
    minimumWidth: 760; minimumHeight: 540
    title: "VOID GLASS — ENTER THE UNKNOWN"
    color: "transparent"
    property int page: 0
    property var paletteData: Void.themes.find(t => t.name === Void.preferencesData.theme) || Void.themes[0]
    property color ink: paletteData.text
    property color muted: paletteData.muted
    property color accent: paletteData.accent
    property bool motion: Void.preferencesData.profile !== "Reduced Motion" && Void.preferencesData.profile !== "Performance" && Void.preferencesData.profile !== "Low Graphics"
    property var titles: ["System Pulse", "NetScope", "Driver Center", "Package Studio", "VOID Studio", "VOID Time", "Log Center"]
    function navigate(index) {
        root.page = index
        const section = [null, "network", "hardware", "packages", null, null, "logs"][index]
        if (section) Void.inspect(section)
    }
    palette.text: ink; palette.windowText: ink; palette.buttonText: ink
    palette.base: paletteData.surface; palette.button: paletteData.surface
    palette.highlight: accent; palette.highlightedText: paletteData.background
    font.family: "Noto Sans"; font.pixelSize: 14

    Rectangle {
        anchors.fill: parent; radius: 16
        color: Qt.alpha(root.paletteData.background, Void.preferencesData.profile === "Low Graphics" ? 1 : 0.95)
        border.color: Qt.alpha(root.accent, 0.32)
        Rectangle { anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right; height: 1; color: Qt.alpha(root.accent, 0.45) }
    }
    RowLayout {
        anchors.fill: parent; anchors.margins: 24; spacing: 28
        ColumnLayout {
            Layout.preferredWidth: root.width < 950 ? 170 : 210; Layout.fillHeight: true; spacing: 12
                Image { source: "void.jpg"; visible: root.height >= 690; Layout.preferredWidth: 84; Layout.preferredHeight: 84; fillMode: Image.PreserveAspectFit; Layout.alignment: Qt.AlignHCenter }
            Text { text: "V O I D"; color: root.ink; font.pixelSize: 30; font.letterSpacing: 6 }
            Text { text: "ENTER THE UNKNOWN"; color: root.accent; font.pixelSize: 10; font.letterSpacing: 2 }
            Item { height: 20; Layout.fillWidth: true }
            Repeater {
                model: root.titles
                delegate: Rectangle {
                    required property int index; required property string modelData
                        Layout.fillWidth: true; height: root.height < 620 ? 36 : 44; radius: 8
                    color: root.page === index ? Qt.alpha(root.accent, .15) : mouse.containsMouse ? Qt.alpha(root.accent,.07) : "transparent"
                    activeFocusOnTab: true
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData
                    Accessible.onPressAction: root.navigate(index)
                    Keys.onReturnPressed: root.navigate(index)
                    Keys.onSpacePressed: root.navigate(index)
                    border.width: activeFocus ? 2 : 1
                    border.color: activeFocus ? root.accent : root.page === index ? Qt.alpha(root.accent,.4) : "transparent"
                    Behavior on color { ColorAnimation { duration: root.motion ? 130 : 0 } }
                    Text { anchors.left: parent.left; anchors.leftMargin: 14; anchors.verticalCenter: parent.verticalCenter; text: modelData; color: root.page === index ? root.accent : root.muted }
                    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: root.navigate(index) }
                }
            }
            Item { Layout.fillHeight: true }
            Text { text: "V0IDNETWORK  /  LINUX"; color: root.muted; font.pixelSize: 10; font.letterSpacing: 1 }
            Text { text: Void.state.architecture + "  ·  " + Void.state.session; color: root.accent; font.pixelSize: 11 }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 20
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout { spacing: 6
                    Text { text: "VOID / WORKSPACE"; color: root.accent; font.pixelSize: 11; font.letterSpacing: 3 }
                    Text { text: root.titles[root.page]; color: root.ink; font.pixelSize: 34; font.weight: Font.DemiBold }
                }
                Item { Layout.fillWidth: true }
                ColumnLayout { Layout.alignment: Qt.AlignRight
                    Text { text: Void.state.clock || ""; color: root.ink; font.pixelSize: 23; font.family: "monospace" }
                    Text { text: Void.state.zone || ""; color: root.muted; font.pixelSize: 11 }
                }
            }
            Text { visible: Void.settingsIssue.length>0; text: "Settings validation: "+Void.settingsIssue+". Original file preserved."; color: root.accent; wrapMode: Text.Wrap; Layout.fillWidth: true }
            Rectangle { Layout.fillWidth: true; height: 1; color: Qt.alpha(root.accent,.25) }
            StackLayout {
                currentIndex: root.page; Layout.fillHeight: true; Layout.fillWidth: true
                ColumnLayout {
                    spacing: 18
                    Text { text: "LIVE TELEMETRY  /  LINUX KERNEL " + Void.state.kernel; color: root.muted; font.pixelSize: 11; font.letterSpacing: 1 }
                    RowLayout { Layout.fillWidth: true; spacing: 40
                        ColumnLayout { Text { text: "CPU ACTIVE"; color: root.muted; font.pixelSize: 11 }
                            Text { text: Void.state.cpu_percent === null ? "Sampling…" : Void.state.cpu_percent + "%"; color: root.accent; font.pixelSize: 46 } }
                        ColumnLayout { Text { text: "RAM AVAILABLE"; color: root.muted; font.pixelSize: 11 }
                            Text { text: ((Void.state.ram_available || 0)/1073741824).toFixed(2)+" GiB"; color: root.ink; font.pixelSize: 34 } }
                        ColumnLayout { Text { text: "PROCESSES"; color: root.muted; font.pixelSize: 11 }
                            Text { text: Void.state.processes || ""; color: root.ink; font.pixelSize: 34 } }
                    }
                    Canvas { id: graph; Layout.fillWidth: true; Layout.preferredHeight: root.height<640 ? 64 : 130
                        Connections { target: Void; function onChanged() { graph.requestPaint() } }
                        onPaint: {
                            let c=getContext("2d"); c.clearRect(0,0,width,height)
                            c.strokeStyle=Qt.alpha(root.accent,.12); c.lineWidth=1
                            for(let y=0;y<height;y+=32){c.beginPath();c.moveTo(0,y);c.lineTo(width,y);c.stroke()}
                            let v=Void.state.cpu_history||[];c.strokeStyle=root.accent;c.lineWidth=2;c.beginPath()
                            for(let n=0;n<v.length;n++){let x=n*width/79;let y=height-6-(v[n]/100)*(height-12);if(n===0)c.moveTo(x,y);else c.lineTo(x,y)}c.stroke()
                        }
                    }
                    GridLayout { columns: 2; columnSpacing: 36; rowSpacing: 12; Layout.fillWidth: true
                        Text { text: "UPTIME"; color: root.muted } Text { text: Math.floor((Void.state.uptime_seconds||0)/60)+" minutes"; color: root.ink }
                        Text { text: "ROOT FREE"; color: root.muted } Text { text: ((Void.state.disk_free||0)/1073741824).toFixed(1)+" GiB"; color: root.ink }
                        Text { text: "COMPOSITOR BLUR"; color: root.muted } Text { text: Void.state.blur ? "KWin effect available" : "Unavailable on current renderer"; color: root.accent }
                    }
                    Item { Layout.fillHeight: true }
                    Flow { Layout.fillWidth: true; spacing: 10
                        Button { text: "Software Center"; onClicked: Void.launch("center") }
                        Button { text: "Terminal"; onClicked: Void.launch("terminal") }
                        Button { text: "Files"; onClicked: Void.launch("files") }
                        Button { text: "Firefox"; onClicked: Void.launch("firefox") }
                        Button { text: "Code Editor"; onClicked: Void.launch("editor") }
                        Button { text: "System Settings"; onClicked: Void.launch("settings") }
                    }
                }
                ColumnLayout { Text { text: "Interfaces, routes and DNS from this running system"; color: root.muted }
                    Button { text: "Refresh network state"; onClicked: Void.inspect("network") }
                    ScrollView { Layout.fillHeight: true; Layout.fillWidth: true; TextArea { text: Void.output; readOnly: true; color: root.ink; background: null; font.family: "monospace"; wrapMode: TextEdit.Wrap } }
                }
                ColumnLayout { Text { text: "Device detection is not a physical hardware certification"; color: root.muted }
                    Button { text: "Refresh hardware"; onClicked: Void.inspect("hardware") }
                    ScrollView { Layout.fillHeight: true; Layout.fillWidth: true; TextArea { text: Void.output; readOnly: true; color: root.ink; background: null; font.family: "monospace"; wrapMode: TextEdit.Wrap } }
                }
                ColumnLayout {
                    RowLayout { Layout.fillWidth: true
                        ComboBox { id: source; model: ["arch","ubuntu","kali"] }
                        TextField { id: query; placeholderText: "Package name"; Layout.fillWidth: true; color: root.ink; onAccepted: Void.search(source.currentText,text) }
                        Button { text: "Search"; enabled: !Void.busy; onClicked: Void.search(source.currentText,query.text) }
                    }
                    RowLayout { Button { text: "Info"; onClicked: Void.packageAction("info",source.currentText,query.text) }
                        Button { text: "Install…"; onClicked: Void.packageAction("install",source.currentText,query.text) }
                        Button { text: "Remove…"; onClicked: Void.packageAction("remove",source.currentText,query.text) }
                    }
                    RowLayout {
                        ComboBox { id: selection; model: Void.bundles; Layout.fillWidth: true; Accessible.name: "VOID profile or collection" }
                        Button { text: "Preview"; enabled: !Void.busy; onClicked: Void.bundleAction("info", selection.currentText) }
                        Button { text: "Add..."; onClicked: Void.bundleAction("install", selection.currentText) }
                        Button { text: "Remove..."; onClicked: Void.bundleAction("remove", selection.currentText) }
                    }
                    Text { text: "Arch: native root  ·  Ubuntu / Kali: independent rootless environments"; color: root.muted; font.pixelSize: 11 }
                    ScrollView { Layout.fillHeight: true; Layout.fillWidth: true; TextArea { text: Void.output; readOnly: true; color: root.ink; background: null; font.family: "monospace"; wrapMode: TextEdit.Wrap } }
                }
                ColumnLayout { spacing: 18
                    Text { text: "CHOOSE YOUR SIGNAL"; color: root.accent; font.pixelSize: 12; font.letterSpacing: 3 }
                    GridLayout { columns: root.width<1000 ? 2:3; rowSpacing: 12; columnSpacing: 12
                        Repeater { model: Void.themes
                            delegate: Rectangle { required property var modelData; width: root.width<1000 ? 210:215; height: 68; radius: 9
                                activeFocusOnTab: true
                                Accessible.role: Accessible.Button
                                Accessible.name: modelData.name
                                Accessible.onPressAction: Void.preference("theme",modelData.name)
                                Keys.onReturnPressed: Void.preference("theme",modelData.name)
                                Keys.onSpacePressed: Void.preference("theme",modelData.name)
                                border.width: activeFocus ? 3 : 1
                                color: modelData.surface; border.color: activeFocus ? modelData.text : modelData.name===Void.preferencesData.theme ? modelData.accent : Qt.alpha(modelData.accent,.25)
                                Rectangle { x:14;y:16;width:4;height:36;radius:2;color: parent.modelData.accent }
                                Text { anchors.left: parent.left; anchors.leftMargin: 32; anchors.verticalCenter: parent.verticalCenter; text: modelData.name; color: modelData.text; font.pixelSize: 12; font.letterSpacing: 1 }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Void.preference("theme",parent.modelData.name) }
                            }
                        }
                    }
                    Text { text: "PERFORMANCE / MOTION"; color: root.muted; font.pixelSize: 11; font.letterSpacing: 2 }
                    ComboBox { model: ["Ultra Visual","Balanced","Performance","Reduced Motion","Low Graphics"]; currentIndex: model.indexOf(Void.preferencesData.profile)
                        onActivated: Void.preference("profile",currentText) }
                    Text { text: "Blur is handled by KWin. Availability depends on the active graphics backend."; color: root.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Item { Layout.fillHeight: true }
                }
                ColumnLayout {
                    Text { text: "IANA TIME ZONE DATABASE"; color: root.accent; font.pixelSize: 12; font.letterSpacing: 2 }
                    Text { text: Void.state.clock || ""; color: root.ink; font.pixelSize: 64; font.family: "monospace" }
                    TextField { id: zoneFilter; Layout.fillWidth: true; placeholderText: "Search a city or IANA identifier"; color: root.ink }
                    ComboBox { id: zone; Layout.fillWidth: true; model: Void.zones.filter(z=>z.toLowerCase().includes(zoneFilter.text.toLowerCase())); onActivated: Void.preference("timezone",currentText) }
                    CheckBox { text: "24-hour clock"; checked: Void.preferencesData.hour24; onToggled: Void.preference("hour24",checked?"true":"false") }
                    Text { text: "Timezone rules come from tzdata; automatic time sync is managed by the OS time service."; color: root.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
                    Item { Layout.fillHeight: true }
                }
                ColumnLayout {
                    RowLayout { Button { text: "Refresh user journal"; onClicked: Void.inspect("logs") } Button { text: "Export local diagnostic report"; onClicked: Void.exportReport() } }
                    Text { text: "Reports stay local. No automatic upload."; color: root.muted }
                    ScrollView { Layout.fillHeight: true; Layout.fillWidth: true; TextArea { text: Void.output; readOnly: true; color: root.ink; background: null; font.family: "monospace"; wrapMode: TextEdit.Wrap } }
                }
            }
            Text { text: "NATIVE DATA  /  LOCAL CONTROL  /  V0IDNETWORK"; color: root.muted; font.pixelSize: 10; font.letterSpacing: 2 }
        }
    }
}
