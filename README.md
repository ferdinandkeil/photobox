# Photobox

Software für eine Fotobox auf Basis eines Raspberry Pi 3 mit Spiegelreflexkamera
(Canon EOS, gphoto2), Fotodrucker (Canon SELPHY CP1300) und beleuchteten Tastern.

Ziele: narrensichere Bedienung für Gäste, verständliche Anleitungen bei Kamera- und
Druckerfehlern, schreibgeschütztes System, Betrieb ohne Netzwerk und ohne Uhrzeit.

Status: in Entwicklung (Phase 1, Simulation). Siehe [`ARCHITECTURE.md`](ARCHITECTURE.md),
[`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) und [`docs/ziele.md`](docs/ziele.md).

## Einstellungen

Die Box liest ihre Einstellungen aus `photobox.toml` auf dem USB-Stick. Der
**[Konfigurator](https://ferdinandkeil.github.io/photobox/)** erstellt und prüft diese Datei im Browser,
mit Vorschau von Collage und Startbildschirm; nichts wird hochgeladen.

## Entwicklung auf dem PC

Die Software läuft auf dem PC mit simulierter Kamera, Drucker und Tastern.

```bash
conda env create -f environment.yml
conda activate photobox
pip install -e .

photobox --sim          # startet Hauptfenster und Simulations-Steuerfenster
pytest                  # automatische Tests
```

- **Tasten 1–4** (oder Klick auf die Kreise unten) entsprechen den vier Knöpfen der Box,
  1 ist der rote Auslöser.
- Im **Steuerfenster** lassen sich Fehler einschalten (Ursache vorhanden) und ausschalten (behoben).
- Der simulierte USB-Stick ist der Ordner `sim-data/stick/`, simulierte Ausdrucke landen in
  `sim-data/printer/`, Protokolle in `sim-data/stick/photobox-log/`.
- Eine `photobox.toml` im Stick-Ordner überschreibt Einstellungen, z. B.

  ```toml
  [flow]
  countdown_first = 3
  printing_enabled = true
  ```

- `photobox-collage-preview --style hochzeit --background stil --motif stil --text "Anna & Ben"`
  zeigt die Collage mit Beispielfotos; Stil, Hintergrund, Motiv und Motivtext lassen sich im
  Fenster umschalten.
- `python tools/build_configurator.py --out _site [--screenshots]` baut den Konfigurator;
  ansehen mit `python -m http.server -d _site`. Die GitHub-Action
  (`.github/workflows/konfigurator.yml`) veröffentlicht ihn bei jedem Push auf `main`.

Die Vorgängersoftware (ein Fork von reuterbal/photobooth) liegt im Branch
`pi-stand-2020` von [ferdinandkeil/photobooth](https://github.com/ferdinandkeil/photobooth).

Lizenz: [MIT](LICENSE)
