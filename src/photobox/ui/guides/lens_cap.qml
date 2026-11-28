// Guide: no picture, lens cap still on (Canon EOS 1000D user guide p. 33).
import QtQuick 2.15

Guide {
    Step {
        title: "Objektivdeckel abnehmen"
        text: "Die beiden Laschen (1) zusammendrücken und den Deckel nach vorn abnehmen (2)."
        duration: 5
        Scene {
            name: "lens_cap"
            Layer { image: "base" }
            Slide {
                image: "cap"
                axis: [-0.75, 0.66]
                keys: [[0, 0], [2000, 0], [3400, -0.14]]
                fadeIn: 0
                to: 3900
            }
            Layer { image: "arrow_1"; from: 300; to: 2200 }
            Layer { image: "arrow_2"; from: 1900; to: 3600 }
        }
    }
}
