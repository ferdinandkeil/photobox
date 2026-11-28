// The look of the user interface: colours, fonts and shapes of the chosen style, all in one
// place. `name` is the style from photobox.toml ([ui] style). `service` is the neutral look
// of the operator screens (errors, checklist), the same in every style so that they stand out.
import QtQuick 2.15

QtObject {
    id: theme
    property string name: "standard"

    readonly property var styles: ({
        "standard": {
            deco: "none", bgTop: "#f7f4ee", bgBottom: "#ece6db", fg: "#1d2433", fgSoft: "#5b6472",
            accent: "#1a73c8", chip: "#e2ecf8", chipFg: "#1a4f8a", radius: 32,
            overlay: "#ddffffff", overlayFg: "#1d2433",
            bar: "#ffffff", pill: "#1a73c8", pillFg: "#ffffff", red: "#d32f2f", pillRadius: 38,
            photoRadius: 8, photoBorder: "transparent",
            readyTitle: "Bereit für ein Foto?", resultTitle: "Fertig!",
            head: "Nunito", body: "Nunito", headSize: 110
        },
        "disco": {
            deco: "disco", bgTop: "#fff6e6", bgBottom: "#fde2bd", fg: "#4a2511", fgSoft: "#8a5a3b",
            accent: "#f07f1d", chip: "#f9d27a", chipFg: "#4a2511", radius: 30,
            overlay: "#ddfff6e6", overlayFg: "#4a2511",
            bar: "#fff6e6", pill: "#e2661f", pillFg: "#ffffff", red: "#c62828", pillRadius: 36,
            photoRadius: 10, photoBorder: "#f07f1d",
            readyTitle: "Disco-Fieber!", resultTitle: "Groovy!",
            head: "Shrikhand", body: "Nunito", headSize: 100
        },
        "hochzeit": {
            deco: "wedding", bgTop: "#fdfbf7", bgBottom: "#f3eee4", fg: "#3d4a3a", fgSoft: "#6f7b69",
            accent: "#b89b5e", chip: "#e9eee3", chipFg: "#5d6e55", radius: 24,
            overlay: "#ddfdfbf7", overlayFg: "#3d4a3a",
            bar: "#fdfbf7", pill: "#8a9a7b", pillFg: "#ffffff", red: "#b23a48", pillRadius: 36,
            photoRadius: 0, photoBorder: "#c9ad6b",
            readyTitle: "Ein Foto für das Brautpaar", resultTitle: "Wunderschön",
            head: "Great Vibes", body: "Lato", headSize: 120
        },
        "geburtstag": {
            deco: "birthday", bgTop: "#ffffff", bgBottom: "#fff1f6", fg: "#2b2d42", fgSoft: "#6c6f80",
            accent: "#ff5d8f", chip: "#ffe3ec", chipFg: "#d6336c", radius: 36,
            overlay: "#ddffffff", overlayFg: "#2b2d42",
            bar: "#ffffff", pill: "#7b5cff", pillFg: "#ffffff", red: "#e53935", pillRadius: 38,
            photoRadius: 20, photoBorder: "#ff5d8f",
            readyTitle: "Happy Birthday!", resultTitle: "Hurra!",
            head: "Baloo 2", body: "Baloo 2", headSize: 110
        },
        "rocknroll": {
            deco: "rock", bgTop: "#f7f0e1", bgBottom: "#eee2c8", fg: "#1a1a1a", fgSoft: "#5a4a3a",
            accent: "#c8102e", chip: "#1a1a1a", chipFg: "#f7f0e1", radius: 6,
            overlay: "#ddf7f0e1", overlayFg: "#1a1a1a",
            bar: "#f7f0e1", pill: "#1a1a1a", pillFg: "#f7f0e1", red: "#c8102e", pillRadius: 8,
            photoRadius: 0, photoBorder: "#1a1a1a",
            readyTitle: "Rock'n'Roll!", resultTitle: "Wow!",
            head: "Lobster", body: "Oswald", headSize: 120
        }
    })
    readonly property var s: styles[name] || styles["standard"]

    // Neutral look of the operator screens
    readonly property var service: ({
        bgTop: "#eef1f4", bgBottom: "#dfe5eb", fg: "#1d2433", fgSoft: "#5b6472", error: "#c62828",
        ok: "#2e7d32", head: "Nunito", body: "Nunito"
    })

    // Fonts shipped with the software (ui/fonts, SIL Open Font License)
    property list<FontLoader> fonts: [
        FontLoader { source: "../fonts/Nunito-Regular.ttf" },
        FontLoader { source: "../fonts/Nunito-Bold.ttf" },
        FontLoader { source: "../fonts/Shrikhand-Regular.ttf" },
        FontLoader { source: "../fonts/GreatVibes-Regular.ttf" },
        FontLoader { source: "../fonts/Lato-Regular.ttf" },
        FontLoader { source: "../fonts/Lato-Bold.ttf" },
        FontLoader { source: "../fonts/Baloo2-Regular.ttf" },
        FontLoader { source: "../fonts/Baloo2-Bold.ttf" },
        FontLoader { source: "../fonts/Lobster-Regular.ttf" },
        FontLoader { source: "../fonts/Oswald-Regular.ttf" },
        FontLoader { source: "../fonts/Oswald-Bold.ttf" }
    ]
}
