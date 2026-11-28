// Guide: camera not found (Canon EOS 1000D user guide p. 27). The USB cable is fixed inside
// the box; the camera only has to be switched on.
import QtQuick 2.15

Guide {
    Step {
        title: "Kamera einschalten"
        text: "Den Hauptschalter oben auf der Kamera auf ON stellen."
        duration: 4.5
        Scene {
            name: "camera_on"
            Layer { image: "base" }
            Layer { image: "arrow"; from: 300; to: 3600 }
            Layer { image: "ring"; from: 1300; to: 4200 }
        }
    }
}
