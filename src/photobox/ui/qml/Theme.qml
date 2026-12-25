// The look of the user interface: colours, fonts and shapes of the chosen style, all in one
// place. `name` is the style from photobox.toml ([ui] style); each style has a dark variant
// for the start screen ([ui] dark_ready). `service` is the neutral look of the operator
// screens (errors, checklist), the same in every style so that they stand out.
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
            , dark: { top: "#1c2230", bottom: "#10141c", fg: "#f2f4f8", soft: "#aab3c2", chip: "#263a57", chipFg: "#cfe2ff", bar: "#10141c", pill: "#4a9bf0", pillFg: "#ffffff" }
        },
        "disco": {
            deco: "disco", bgTop: "#fff6e6", bgBottom: "#fde2bd", fg: "#4a2511", fgSoft: "#8a5a3b",
            accent: "#f07f1d", chip: "#f9d27a", chipFg: "#4a2511", radius: 30,
            overlay: "#ddfff6e6", overlayFg: "#4a2511",
            bar: "#fff6e6", pill: "#e2661f", pillFg: "#ffffff", red: "#c62828", pillRadius: 36,
            photoRadius: 10, photoBorder: "#f07f1d",
            readyTitle: "Disco-Fieber!", resultTitle: "Groovy!",
            head: "Shrikhand", body: "Nunito", headSize: 100
            , dark: { top: "#2a1607", bottom: "#140a03", fg: "#fbe3c0", soft: "#d9a774", chip: "#4a2511", chipFg: "#f9c74f", bar: "#140a03", pill: "#f07f1d", pillFg: "#ffffff" }
        },
        "hochzeit": {
            deco: "wedding", bgTop: "#fdfbf7", bgBottom: "#f3eee4", fg: "#3d4a3a", fgSoft: "#6f7b69",
            accent: "#b89b5e", chip: "#e9eee3", chipFg: "#5d6e55", radius: 24,
            overlay: "#ddfdfbf7", overlayFg: "#3d4a3a",
            bar: "#fdfbf7", pill: "#8a9a7b", pillFg: "#ffffff", red: "#b23a48", pillRadius: 36,
            photoRadius: 0, photoBorder: "#c9ad6b",
            readyTitle: "Ein Foto für das Brautpaar", resultTitle: "Wunderschön",
            head: "Great Vibes", body: "Lato", headSize: 120
            , dark: { top: "#1f2a22", bottom: "#121a15", fg: "#f3eee4", soft: "#c9c2b2", chip: "#2f3d33", chipFg: "#e3d3a8", bar: "#121a15", pill: "#8a9a7b", pillFg: "#ffffff" }
        },
        "geburtstag": {
            deco: "birthday", bgTop: "#ffffff", bgBottom: "#fff1f6", fg: "#2b2d42", fgSoft: "#6c6f80",
            accent: "#ff5d8f", chip: "#ffe3ec", chipFg: "#d6336c", radius: 36,
            overlay: "#ddffffff", overlayFg: "#2b2d42",
            bar: "#ffffff", pill: "#7b5cff", pillFg: "#ffffff", red: "#e53935", pillRadius: 38,
            photoRadius: 20, photoBorder: "#ff5d8f",
            readyTitle: "Happy Birthday!", resultTitle: "Hurra!",
            head: "Baloo 2", body: "Baloo 2", headSize: 110
            , dark: { top: "#241b3d", bottom: "#150f26", fg: "#ffffff", soft: "#d6cfee", chip: "#3a2c63", chipFg: "#ffd1e1", bar: "#150f26", pill: "#7b5cff", pillFg: "#ffffff" }
        },
        "babyparty": {
            deco: "baby", bgTop: "#fbf8f2", bgBottom: "#edf3ec", fg: "#3e4a45", fgSoft: "#73807a",
            accent: "#7fb59c", chip: "#e3f1ea", chipFg: "#3f7a63", radius: 34,
            overlay: "#ddfbf8f2", overlayFg: "#3e4a45",
            bar: "#fbf8f2", pill: "#5e9e85", pillFg: "#ffffff", red: "#c8553d", pillRadius: 38,
            photoRadius: 18, photoBorder: "#a8d5bf",
            readyTitle: "Ein Foto für das Baby", resultTitle: "Zuckersüß!",
            head: "Rubik Doodle Shadow", body: "Nunito", headSize: 96
            , dark: { top: "#22302b", bottom: "#141d1a", fg: "#f4efe4", soft: "#c4cfc8", chip: "#2f4139", chipFg: "#cfe9dc", bar: "#141d1a", pill: "#7fb59c", pillFg: "#ffffff" }
        },
        "weihnachten": {
            deco: "christmas", bgTop: "#fbfaf6", bgBottom: "#eef2ec", fg: "#1f3d2b", fgSoft: "#4f6a59",
            accent: "#b3202a", chip: "#e7efe8", chipFg: "#1f6f43", radius: 30,
            overlay: "#ddfbfaf6", overlayFg: "#1f3d2b",
            bar: "#fbfaf6", pill: "#1f6f43", pillFg: "#ffffff", red: "#b3202a", pillRadius: 36,
            photoRadius: 6, photoBorder: "#b3202a",
            readyTitle: "Frohe Weihnachten!", resultTitle: "Wie schön!",
            head: "Mountains of Christmas", body: "Nunito", headSize: 120
            , dark: { top: "#14281d", bottom: "#0b1811", fg: "#fdf6e3", soft: "#c7d6c9", chip: "#1f3d2b", chipFg: "#f2c94c", bar: "#0b1811", pill: "#2e8b57", pillFg: "#ffffff" }
        },
        "rocknroll": {
            deco: "rock", bgTop: "#f7f0e1", bgBottom: "#eee2c8", fg: "#1a1a1a", fgSoft: "#5a4a3a",
            accent: "#c8102e", chip: "#1a1a1a", chipFg: "#f7f0e1", radius: 6,
            overlay: "#ddf7f0e1", overlayFg: "#1a1a1a",
            bar: "#f7f0e1", pill: "#1a1a1a", pillFg: "#f7f0e1", red: "#c8102e", pillRadius: 8,
            photoRadius: 0, photoBorder: "#1a1a1a",
            readyTitle: "Rock'n'Roll!", resultTitle: "Wow!",
            head: "Lobster", body: "Oswald", headSize: 120
            , dark: { top: "#1a1a1a", bottom: "#0d0d0d", fg: "#f7f0e1", soft: "#c9bfa8", chip: "#c8102e", chipFg: "#f7f0e1", bar: "#0d0d0d", pill: "#f7f0e1", pillFg: "#1a1a1a" }
        }
    })
    readonly property var s: styles[name] || styles["standard"]
    property bool dark: false  // dark variant (start screen with [ui] dark_ready)
    // the colours in use: the style, with the dark variant applied if requested
    readonly property var c: dark ? Object.assign({}, s, {
        bgTop: s.dark.top, bgBottom: s.dark.bottom, fg: s.dark.fg, fgSoft: s.dark.soft,
        chip: s.dark.chip, chipFg: s.dark.chipFg, bar: s.dark.bar, pill: s.dark.pill,
        pillFg: s.dark.pillFg, isDark: true }) : s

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
        FontLoader { source: "../fonts/Oswald-Bold.ttf" },
        FontLoader { source: "../fonts/MountainsofChristmas-Regular.ttf" },
        FontLoader { source: "../fonts/MountainsofChristmas-Bold.ttf" },
        FontLoader { source: "../fonts/RubikDoodleShadow-Regular.ttf" }
    ]
}
