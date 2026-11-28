# CLAUDE.md – Photobox

Maßgebliche Projektdokumente: `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`

Grundlagen aus der Vorbereitung: `docs/ziele.md` (Ziele, Leitlinien, Entscheidungen), `docs/praxistest.md` (Ergebnisse auf aktuellem Raspberry Pi OS), `docs/selphy-fehler.md` (Druckerfehler und Reset über Gutenprint)

## Grundregeln für die Zusammenarbeit

1. **Fragen statt Annahmen treffen.** Wenn etwas in den Dokumenten unklar, widersprüchlich oder nicht spezifiziert ist, wird nachgefragt, bevor implementiert wird. Das gilt besonders bei Problemen (z. B. technische Hindernisse, Inkompatibilitäten, fehlgeschlagene Tests oder blockierte Aktionen): erst das Problem schildern und Optionen nennen, nicht eigenmächtig umgehen.
2. **Sauberes Design statt schneller Lösungen.** Keine Workarounds, Hacks oder Abkürzungen, die der Architektur widersprechen oder später aufgeräumt werden müssen. Lieber die saubere Lösung vorschlagen und abstimmen.
3. **Vorschläge des Nutzers: erst Feedback, dann Umsetzung.** Macht der Nutzer einen Vorschlag, wird dieser zunächst bewertet (Vor-/Nachteile, Bedenken, Alternativen). Implementiert wird erst nach ausdrücklicher Bestätigung.
4. **Interaktive Abfragen im Chat.** Wenn möglich Fragen an den Nutzer interaktiv im Chat stellen.

## Arbeitsweise laut Implementierungsplan

- Strikt phasenweise arbeiten; nach jeder Phase Feedback einholen, bevor die nächste beginnt.
- Neuentwicklung: Aus der Vorgängersoftware (reuterbal/photobooth, AGPL-3.0) wird **kein Code übernommen**. Sie dient nur als Referenz für das bisherige Verhalten.

## Sprache

- **Im Code Englisch:** Kommentare, Docstrings, Bezeichner und Protokollmeldungen, damit internationale Entwickler den Code lesen können.
- **Deutsch:** Texte für die Bedienung (Oberfläche, Fehlermeldungen, Anleitungen), die Dokumentation (`*.md`, `docs/`) und Commit-Nachrichten.
- Lokale Tests laufen in der Conda-Umgebung `photobox` (andere Umgebungen nie verändern oder löschen).

## Ordnerstruktur (lokal)

Dieses Repo liegt in `photobox/neu/`. Daneben, außerhalb des Repos:

- `photobox/alt/`: Klon des Forks ferdinandkeil/photobooth (Vorgängersoftware, nur Referenz)
- `photobox/unterlagen/`: lokale Unterlagen, die nicht ins Repo gehören (z. B. Schaltplan, Handbuch-PDFs)

## Git

- **Repository:** dieses Repo (`photobox/neu/`). Lokale Testartefakte stehen in `.gitignore` und werden nie committet.
- **Branches:** pro Phase ein Feature-Branch nach dem Schema `phase-<n>-<kurzname>`. Die Phasen und Namen legt `IMPLEMENTATION_PLAN.md` fest. Die Vorbereitung (Ziele, Praxistest, Planung) läuft auf `phase-0-bestandsaufnahme`. In den Hauptbranch `main` wird erst nach Freigabe der Phase durch den Nutzer gemergt.
- **Commits:** selbstständig und kleinschrittig, nach jedem sinnvollen, in sich abgeschlossenen Schritt. Commit-Nachrichten auf Deutsch, kurz und aussagekräftig (was und warum).
- **Remote:** `origin` = git@github.com:ferdinandkeil/photobox.git (**öffentlich**, Zugriff per SSH). Deshalb nie echte Daten, Zugangsdaten, Tokens, Fotos oder Belege committen; Tests arbeiten mit synthetischen Daten.
- **Push:** nur auf ausdrückliche Anweisung. Keine History-Umschreibungen (force-push, rebase veröffentlichter Commits) ohne Rückfrage.
- **Lizenz:** MIT.
