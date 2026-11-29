# Testplan Phase 4: Drucker an der Box

Vorbereitung (ohne Nutzer, per SSH): neuen Stand auf die Testkarte spielen, Photobox mit allen
echten Geräten starten (`photobox --sim --real camera --real panel --real storage --real printer
--fullscreen`). Auf der Testkarte bereits installiert (28.11.2026): Hilfsskript
`/usr/local/sbin/photobox-printer-helper`, `/etc/sudoers.d/photobox`,
`/etc/ipp-usb/quirks/photobox.conf`, Polkit-Regel, Hardware-PWM. Alte Test-Warteschlange
`selphy_gp` entfernen; die Warteschlange `photobox` legt das Drucker-Modul selbst an.

Benötigt: Papier, eine volle und möglichst eine leere Tintenkassette, ggf. Papier im falschen Format.

## 0. Ohne Nutzer erledigt (28.11.2026, Drucker eingeschaltet)

| Test | Ergebnis |
| --- | --- |
| Hilfsskript `detect` / `status` am Gerät | ok (`state=Idle`, `media=P`) |
| Warteschlange `photobox` vom Modul angelegt | ok, Prüfung „bereit“ nach 2,1 s |
| Zwei Durchgänge mit Druck direkt hintereinander | ok: Druck 1 nach 11,6 s übergeben, Box bereit, im Hintergrund nach weiteren ~45 s fertig; Druck 2 wartete ~29 s auf Druck 1 und wurde dann normal gedruckt |
| Statusabfrage während des Druckens | **antwortet gelegentlich nicht** („Unable to attach to printer!“) → als „beschäftigt“ werten, nicht als „Drucker weg“ (korrigiert) |
| Drucker beschäftigt ohne vorherigen Fehler | wurde fälschlich als „behaltener Auftrag“ gewertet, Testdruck verschluckt → korrigiert: nur nach eigenem Abbruch |
| Testmuster Beschnitt (Collage-Format, Rahmen 2/4/6/8 mm, mm-Skalen) | gedruckt; Beschnitt links 6 mm, rechts 4 mm, oben 4 mm, unten 3 mm (Bildkanten der Collage) |

Im Ausgabefach: 3 Fotodrucke aus den Durchgängen und 1 Testmuster.

## 1. Grundfunktion

- [x] Drucker eingeschaltet, Box startet: Warteschlange `photobox` wird angelegt, „Bereit“
- [x] Durchgang mit Druck (Knopf 2): Ausdruck randlos; Box nach der Übergabe (ca. 12 s) wieder bereit, der Drucker druckt im Hintergrund fertig
- [x] Ausdruck prüfen: Ausrichtung (Collage quer auf Postkarte), Beschnitt (Abschnitt 4)

## 2. Fehlerfälle (je Fall: Code, Anzeige, Behebung, „Erledigt“, kein Doppel-/Fehldruck)

| Fall | Erwarteter Code / Fehler | Behebung | Ergebnis |
| --- | --- | --- | --- |
| Papierkassette leer | 02 → „Kein Papier“ | Papier nachlegen | Code 02 nach 15,5 s (noch vor der Übergabe, aber knapp). **Drucker druckt nach dem Nachlegen selbst weiter**; Box meldet von selbst „Behoben“, kein Doppeldruck |
| Papierkassette nicht eingesetzt | 03 → „Papierkassette fehlt“ | Kassette einsetzen; **druckt der Drucker von selbst weiter?** | Code 03 nach 6 s (vor der Freigabe). **Drucker druckt nach dem Einsetzen selbst weiter**; Box erkennt das, meldet von selbst „Behoben“, kein Doppeldruck |
| Papierkassette nicht ganz eingeschoben | 03? | einschieben | Code 03 nach 10 s (wie Kassette fehlt), Drucker zieht nicht ein. Nach dem Einschieben druckt er selbst weiter (zweites Gerät CO21…3354) |
| Tintenkassette fehlt | 07 → „Tintenkassette fehlt oder ist leer“ | einsetzen (bei eingeschaltetem Drucker) | Code 07 nach 6 s (vor der Freigabe). **Drucker druckt nach dem Einsetzen selbst weiter**; Box meldet von selbst „Behoben“, kein Doppeldruck |
| Tintenkassette leer | 06 → „Tintenkassette fehlt oder ist leer“ | tauschen (bei eingeschaltetem Drucker) | Code 06 nach 12 s (vor der Freigabe). **Drucker druckt nach dem Tausch sofort selbst**; Box hätte bei „Erledigt“ doppelt gedruckt → korrigiert: Modul beobachtet den Drucker, Box meldet von selbst „Behoben“ |
| Papier und Tinte passen nicht | 05/0A? → „Papier und Tintenkassette passen nicht“ | passende Kassetten | nicht getestet (kein anderes Format vorhanden); nur Test am PC |
| Drucker während des Drucks ausgeschaltet | „Drucker nicht gefunden“ | einschalten, „Erledigt“ | Fehler nach 5 s, kein Hänger, kein Auftrag bleibt in CUPS; nach „Erledigt“ genau ein Druck. Anzeige war „Druckerfehler“ (CUPS meldet nur USB-Fehler) → korrigiert auf „Drucker nicht gefunden“, nur per Test am PC geprüft (Nutzer wollte kein weiteres Blatt) |
| Drucker vor dem Druck ausgeschaltet | „Drucker nicht gefunden“ | einschalten, „Erledigt“ | ok (beim Start ausgeschaltet; „Erledigt“ ohne Einschalten → Fehler bleibt, danach „Behoben“) |
| „Erledigt“ ohne Behebung | „Noch nicht behoben“ | | Fehler bleibt bestehen (Drucker aus); Anzeige von „Noch nicht behoben“ nicht ausdrücklich beobachtet |

Zu klären je Fall:
- Tritt der Fehler auf, **bevor CUPS den Auftrag vollständig übergeben hat** (ca. 20 s)? Darauf beruht
  die Entscheidung, die Box danach für den nächsten Gast freizugeben.
- Hält die Firmware den Auftrag und druckt nach der Behebung selbst weiter? Erkennt das Modul das
  (Zustand nicht „Idle“) und druckt nicht doppelt?

Außerdem: Zwei Durchgänge direkt hintereinander mit Druck. Der zweite Druck muss warten, bis der
erste fertig ist, und darf nicht verloren gehen.

## 3. Druckertausch

- [x] Drucker gegen das baugleiche zweite Gerät tauschen, „Erledigt“ bzw. nächster Druck:
      Warteschlange wird auf die neue Seriennummer umgestellt (ok: B610…5881 → CO21…3354, danach
      „Bereit“ in 2,3 s). Beim Start direkt nach dem Einschalten meldete die Box „Drucker nicht
      gefunden“ (Drucker noch nicht hochgefahren), „Erledigt“ behob das. Druck auf dem zweiten
      Gerät klappt (beim Test „Kassette nicht ganz eingeschoben“).

## 4. Layout

- [x] Collage mit Testmuster drucken, Beschnitt an allen Kanten messen (siehe Abschnitt 0)
- [x] Rand der Collage festgelegt: 7 mm rundum (83 px), damit nichts innerhalb der Perforation
      abgeschnitten wird. Der zuerst gewählte Rand von 2 mm (Fotos über den Papierrand) schnitt
      im Dauertest bis zu 3 mm links und 1 mm rechts ab (29.11.2026).

## 5. Offen für Phase 7

- Raspberry Pi OS gibt `pi` uneingeschränktes sudo ohne Passwort
  (`/etc/sudoers.d/010_pi-nopasswd`). Damit ist die eng gefasste Regel für das Hilfsskript
  wirkungslos. Entscheiden: Standardregel entfernen (Wartung dann mit Passwort) oder bewusst behalten.
