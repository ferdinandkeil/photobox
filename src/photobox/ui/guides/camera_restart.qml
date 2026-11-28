// Guide: camera does not respond (Canon EOS 1000D user guide p. 27, 134): switch it off and
// on again.
import QtQuick 2.15

Guide {
    Step {
        title: "Kamera ausschalten"
        text: "Den Hauptschalter auf OFF stellen und 3 Sekunden warten."
        duration: 4.5
        Scene {
            name: "camera_off"
            Layer { image: "base" }
            Layer { image: "arrow"; from: 300; to: 3600 }
            Layer { image: "ring"; from: 1300; to: 4200 }
        }
    }
    Step {
        title: "Kamera wieder einschalten"
        text: "Den Hauptschalter auf ON stellen."
        duration: 4.5
        Scene {
            name: "camera_on"
            Layer { image: "base" }
            Layer { image: "arrow"; from: 300; to: 3600 }
            Layer { image: "ring"; from: 1300; to: 4200 }
        }
    }
}
