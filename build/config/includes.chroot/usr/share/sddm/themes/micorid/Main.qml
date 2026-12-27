import QtQuick
import QtQuick.Controls
import SddmComponents 2.0

Rectangle {
    width: 1920
    height: 1080
    color: "#253658"
    Image {
        anchors.fill: parent
        source: "/usr/share/wallpapers/micorid/contents/images/aurora.svg"
        fillMode: Image.PreserveAspectCrop
    }
    Rectangle {
        anchors.centerIn: parent
        width: 360
        height: 290
        radius: 28
        color: "#eaf0fc"
        Column {
            anchors.centerIn: parent
            spacing: 12
            Text { text: "micorid os"; color: "#253658"; font.pixelSize: 28; font.bold: true }
            TextField { id: user; width: 280; placeholderText: "Username"; text: userModel.lastUser }
            TextField { id: pass; width: 280; placeholderText: "Password"; echoMode: TextInput.Password
                onAccepted: sddm.login(user.text, pass.text, sessionModel.lastIndex) }
            Button { text: "Sign in"; onClicked: sddm.login(user.text, pass.text, sessionModel.lastIndex) }
            Text { id: failure; color: "#a43d40" }
        }
    }
    Connections { target: sddm; function onLoginFailed() { failure.text = "Sign-in failed"; pass.text = "" } }
}
