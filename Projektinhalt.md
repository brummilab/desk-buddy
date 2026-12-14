# Projektinhalt: desk-buddy (Lump), Windows-Brücke

> Fork: `brummilab/desk-buddy` (Original: `joebentham/desk-buddy`).
> Lump ist eine Figur auf einem ESP32-S3-Display, die anzeigt, was die Claude-Sessions gerade tun.
> Ziel unserer Mitarbeit: Lump unter **Windows** betreiben.
> Diese Datei auch in den Obsidian-Vault übernehmen (in der Cloud-Session gab es keinen Vault-Zugriff).

## Stand

| Datum | Eintrag |
|---|---|
| 2026-11-13 | Grill-me-Befragung zur Windows-Brücke geführt, Stufe 1 umgesetzt (Branch `claude/friendly-curie-xs7i7b`). Mit Unit-Tests geprüft (101 Tests grün); auf echter Hardware noch nicht getestet, das Board ist bestellt. |
| 2026-11-13 | Entscheidung: Kein PR auf `main`, bis der Hardwaretest gelaufen ist. Danach Stufe 2 (Fokus) starten. |
| 2026-11-16 | Im Original gibt es einen offenen Windows-PR ([joebentham/desk-buddy#2](https://github.com/joebentham/desk-buddy/pull/2), von jakedev796): Brücke, Installer, Flashen, WLAN, **Fokus** und Tray-App „Lump Control“. **Entscheidung: auf PR #2 umschwenken.** Sein Stand liegt im Fork als Branch `windows-upstream-pr2`. Unsere eigene Version (dieser Branch) wird nicht weitergeführt. Gute Teile daraus schlägt David bei Bedarf im PR vor. |
| 2026-11-18 | Statische Zeile-für-Zeile-Prüfung von PR #2: keine Hinweise auf Schadcode, aber Stolpersteine für Firmen-Laptops (Hook-Befehl in PowerShell, Proxy für `127.0.0.1`, Constrained Language Mode, Datenverlust beim Speichern in Lump Control). Kommentartext für den PR liegt im Chat. |
| 2026-11-18 | Unser Branch wurde versehentlich in `main` gemergt ([brummilab/desk-buddy#1](https://github.com/brummilab/desk-buddy/pull/1)). Der Merge wird per Revert rückgängig gemacht. `main` = Original plus diese Datei. Unsere erste Version bleibt in der Historie (`06bc9fa`). |
| 2026-11-18 | Revert auf `main` gepusht (`c6b855a`). Korrekturen aus dem Review auf Branch **`windows-pr2-fixes`** (Basis: PR #2, Commit `369fae4`): Hooks ohne Shell (`curl.exe` in Exec-Form, `--noproxy`), kein Proxy für lokale Aufrufe (Statuszeile, Lump Control, OTA), Installer trennt die Tray-Pakete und weicht im Constrained Language Mode auf `.cmd` im Autostart aus, App-Liste wird beim Speichern nicht mehr gelöscht, sichere JSON-Schreibvorgänge, Log-Suche an allen drei Orten, Umlaut-SSIDs, Zeitzonen-Fehlercheck. Nur gelesen und auf Syntax geprüft, Tests nicht ausgeführt. **Hardwaretest jetzt mit `windows-pr2-fixes`.** |
| 2026-11-25 | **Hardwaretest unter Windows bestanden** (Details unten). Zertifikat-Fix für das Firmennetz eingebaut (`be10287`). |

## Setup (David)

- Windows mit **Claude Code nativ** (kein WSL), Python über den Launcher `py`
- Board ESP32-S3-LCD-1.3 (CH343-USB-Chip): bestellt, noch nicht da
- Keine eigene Statuszeile in Claude Code
- Aufgabenplanung (Task Scheduler) ist im Diakoniewerk erlaubt

## Entscheidungen (Grill-me, 2026-11-13)

1. **Stufenplan**
   - Stufe 1 (erledigt): Kern-Brücke. Hooks, Statuszeile, USB/WLAN, Sounds, Autostart, dazu Flashen und WLAN-Einrichtung.
   - Stufe 2: Fokus, also welche App vorne ist und welche Code-Session gerade angezeigt wird.
   - Stufe 3: Chat/Cowork über Windows UI Automation.
   - Nicht geplant: die Mac-Menüleisten-Figur (`lumpbar`).
2. **Autostart:** Aufgabenplanung bei Anmeldung, als eigener Benutzer, mit `pythonw` aus dem venv, Neustart bei Fehler jede Minute. Fallback: Verknüpfung im Autostart-Ordner. Kein Windows-Dienst, weil ein Dienst in Session 0 läuft und dort weder Sound noch Fokus möglich sind.
3. **Sound:** `winsound` aus der Standardbibliothek. Die Lautstärke wird über skalierte WAV-Kopien im Cache (`sounds\.vol\`) umgesetzt.
4. **Statuszeile:** eigene `tools/statusline.py`, weil Git for Windows kein `jq` mitbringt. Hooks nutzen `curl.exe` ohne `|| true`, damit sie in Git Bash **und** PowerShell laufen.
5. **USB-Erkennung:** Filter auf die USB-Kennung des CH343 (VID `0x1A86`, PIDs `0x55D2-55D5`, `0x55D8`), nicht auf beliebige COM-Ports. Ein fester Port lässt sich mit `serial_port` in `config.json` setzen.
6. **Flashen/WLAN:** `tools/flash.ps1`. `wifi_setup.py` läuft jetzt auf beiden Plattformen: SSID über `netsh`, Zeitzone über `tzlocal` + `tzdata`.
7. **Git:** Arbeit auf dem Branch, ohne direkten Push auf `main`. Der Code bleibt Upstream-fähig: macOS-Pfade sind unverändert, Windows kommt nur als zusätzlicher Zweig hinzu.

## Geänderte und neue Dateien (Stufe 1)

| Datei | Inhalt |
|---|---|
| `tools/lump_ports.py` (neu) | Port-Suche (macOS/Windows), festgelegter Port, Brücke für Flash/WLAN pausieren |
| `tools/install_bridge.ps1` (neu) | Windows-Installer: venv, Sounds, geplante Aufgabe `DeskBuddyBridge`, `-Uninstall` |
| `tools/flash.ps1` (neu) | Flashen unter Windows (`-NoArt`, `-Port`, `-Fast`) |
| `tools/statusline.py` (neu) | Statuszeile ohne jq |
| `tools/buddy_bridge.py` | Windows-Zweige: Port über `lump_ports`, winsound, ohne Fokus- und Slack-Abfrage, `pythonw`-sicher, kein doppelter Port-Bind |
| `tools/install_hooks.py` | Windows-Hook-Befehl und Python-Statuszeile |
| `tools/wifi_setup.py` | plattformneutral |
| `tools/install_bridge.sh` | kopiert zusätzlich `lump_ports.py` |
| `tests/test_windows.py` (neu) | 23 Tests mit Windows-Mocks |
| `README.md` | Abschnitt „Lump on Windows“ |

## Umschwenken auf PR #2 (2026-11-16)

- Branch `windows-upstream-pr2` = Stand von PR #2 (Commit `f52b259`, 14 Commits, etwa 3.600 Zeilen). Der Hardwaretest läuft **mit diesem Branch**.
- Pfade laut PR: Claude-App-Logs unter `%LOCALAPPDATA%\Claude\logs`, Session-Daten unter `%APPDATA%\Claude` (ich hatte für die Logs zuerst fälschlich `%APPDATA%` genannt).
- Anders als bei uns: Autostart über eine Verknüpfung im Autostart-Ordner plus `keepalive.py` statt Aufgabenplanung. Installer `tools\windows\install.ps1`, Flashen `tools\windows\flash.ps1`.
- Zusätzliche pip-Pakete: `psutil`, `pystray`, `pillow`, `pywebview` (Fenster über WebView2).
- **Statische Prüfung (2026-11-16):** Netzwerk nur `127.0.0.1` (Brücke 47823, Lump Control 47825 lokal). Keine Downloads außer pip-Paketen von PyPI. Kein Base64- oder Encoded-Command-Trick, keine Registry-Änderungen. Schreibt nur nach `~\.desk-buddy`, in den Autostart-Ordner und in `settings.json` (Hooks). Die Tests von PR #2 wurden in der Cloud **nicht ausgeführt** (fremder Code, blockiert).
- Stufe 2 (Fokus) steckt bereits in PR #2. Unsere eigene Stufe 2 entfällt.
- Wenn wir als Erweiterung vorschlagen wollen: Absicherung gegen eine doppelt gestartete Brücke (`allow_reuse_address` unter Windows, bei PR #2 per `keepalive.py`-Portcheck gelöst), Aufgabenplanung als Alternative.

## Hardwaretest Windows (2026-11-25), Branch `windows-pr2-fixes`: bestanden

- [x] Dienstrechner: kein Proxy (WinHTTP), `FullLanguage`, keine Execution Policy per GPO, PowerShell ohne Adminrechte
- [x] Board erkannt: `USB\VID_1A86&PID_55D3` auf **COM4**, Windows-eigener Treiber. **Erst nach Kabeltausch.** Die ersten beiden USB-C-Kabel waren reine Ladekabel: Das Display leuchtete, aber Windows sah kein Gerät.
- [x] Flashen mit `flash.ps1` (ohne Bremse, die Zeichnungen in 41 s). **Firmennetz:** pip bzw. PlatformIO scheiterten an `CERTIFICATE_VERIFY_FAILED` (TLS-Inspection). Gelöst mit dem Export der Windows-Zertifikate; jetzt fest eingebaut (`tools/windows/ca_bundle.py`, Commit `be10287`). PlatformIO zog `espressif32@8.0.0`, der Build ist ok.
- [x] `install.ps1`: Brücke und Lump Control (WebView2) laufen, Autostart über Verknüpfungen (kein `.cmd`-Ausweichweg nötig)
- [x] `install_hooks.py` mit dem Python aus dem venv: Hooks in Exec-Form (`curl.exe`) kommen an
- [x] Arbeiten → Feiern ✔, Rückfrage (`PermissionRequest`) → alert ✔, Nutzungsfarbe aus der Desktop-App (Woche 97 % → rot) ✔
- [x] Klopfen: Sensor gefunden (`imu=on`). Braucht einen kräftigen Klopfer (Schwelle 0,35 g, gemessen 0,43 g), in Lump Control anpassbar. Gag (Disco) mit Ton ✔
- **Wichtig:** Cloud-Sitzungen (claude.ai/code, wie diese Chat-Sitzung) lösen **keine** Hooks auf dem Laptop aus. Nur lokale Claude-Code-Sitzungen treiben Lump.
- Auffällig: Die Claude-App speichert ihre Daten unter `AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc`. Die Brücke führt das als zweites Konto `claude-pzs8sxrjxfjjc`; prüfen, ob das stört.

## Noch offen

- [ ] Fokus-Erkennung testen: Wechsel in eine fertige Session → „unseen“ sollte verschwinden
- [ ] Lump Control offen lassen und abmelden: Blockiert es das Abmelden?
- [ ] Nach dem Neuanmelden: Startet die Brücke von selbst?
- [ ] WLAN (nicht mit dem Firmen-WLAN; das Passwort liegt unverschlüsselt auf dem Board)
- [x] Rückmeldung an den Autor von PR #2 gepostet (2026-11-25): Testergebnis und Korrekturen, Angebot eines PRs gegen seinen Branch.
- [x] Autor (jakedev796) hat geantwortet und um einen PR gegen seinen Branch `windows-support` gebeten. PR gestellt (2026-11-25): [jakedev796/desk-buddy#1](https://github.com/jakedev796/desk-buddy/pull/1) (`brummilab:windows-pr2-fixes` → `windows-support`). Sein Review abwarten; nach dem Merge landen die Korrekturen in [joebentham/desk-buddy#2](https://github.com/joebentham/desk-buddy/pull/2).
- [x] Review des Autors (26.11.) umgesetzt (2026-12-04, Commit `1442ab0`): Hooks in Exec-Form mit `curl` statt `curl.exe`, ältere Hooks werden beim erneuten Installieren ersetzt, Tests `HookForms`; `pystray`/`pillow` getrennt von `pywebview`; Hinweis in `install.ps1` mit Anführungszeichen. **Testsuite auf Davids Laptop: 158 Tests OK** (Windows 11, Python 3.11).
- [ ] Offen beim Autor: Datenordner `%LOCALAPPDATA%\Claude-Data\claude_<id>` wird als zweites Konto geführt (er schaut es sich an).

## Windows-Maskottchen (Planung 2026-12-04, Branch `windows-mascot`)

Lump soll auch ohne Claude als Windows-Maskottchen reagieren. Entschieden:
- **Quellen:** am Platz (Sperren/Entsperren/Leerlauf), Termine, Benachrichtigungen (Outlook, Teams), Jira-Queue „Meine Tickets“ (ITSD, Queue 72, zu bestätigen).
- **Kein Entra/Graph.** David nutzt das **neue Outlook** (`olk`), das keine COM-Schnittstelle hat. Mails kommen daher aus den **Windows-Benachrichtigungen** (lokale Benachrichtigungs-Datenbank). Geprüft: Auch Mails an Vivendi Support und CareCenter Support erzeugen Benachrichtigungen. Einschränkung: kein „gelesen“-Status.
- **Termine:** Kalender in Outlook als ICS **„nur beschäftigt“** veröffentlicht (neue Links; die alten mit Titeln wurden aufgehoben). Der Link kommt nur lokal in `config.json` und nie ins Repo oder in den Chat.
- **Jira:** Token vom Jira-MCP wiederverwenden (Davids Entscheidung), nur lesende Abfragen, nur lokal in `config.json`.
- **Vorrang:** gesperrt > Claude braucht dich > Meeting > Support/VIP-Brief > Claude arbeitet > Papierflieger (Mail, Teams) > Leerlauf.
- **Reaktionen:** Support-Postfächer und VIP-Absender → Brief bis Antippen (spätestens 30 min); sonstige Mail und Teams → einmal Papierflieger; Teams-Anruf → Meeting-Alarm.
- **VIP-Liste:** eine Person, nur in der lokalen `config.json` (Namen nie ins öffentliche Repo).
- **Datenschutz:** Lump zeigt nur Anzahlen und Zustände, nie Inhalte; Care Center und Vivendi nur über die Postfächer, keine Fachdaten.
- **Später:** SQL-Überwachung (fehlgeschlagene Jobs bzw. Schnittstellen) für Care Center und Vivendi.

## Fortschritt Windows-Maskottchen

- [x] **Schritt 1: am Platz** (Branch `windows-mascot`, bis Commit `26e5cc8`): Sperren → schläft und ist still, Entsperren nach ≥ 1 min → Hallo (`hello_after_min`), 10 min ohne Eingabe → kein Zappeln, 30 min → döst. Sperre über das Sitzungs-Sperrkennzeichen (`WTSQuerySessionInformation`); die erste Methode (`OpenInputDesktop`) erkannte nur die Anmeldemaske und wurde ersetzt. Auf dem Laptop bestätigt (2026-12-04), Tests: 168 OK.
- [x] **Schritt 2: Termine** (2026-12-04): kein neuer Code nötig. Das Feld in Lump Control übernahm beim Einfügen PowerShell-Text („PS C…“); der Link wurde dann per verdecktem Python-Befehl gesetzt (Länge 157). Log: `calendar: 2 upcoming meetings`. **To do:** Lump Control soll nur `https://…`-Links annehmen.
- [x] **Schritt 3B: Benachrichtigungen** (Commit `afe8db6`): Die Brücke liest eine Kopie der Windows-Benachrichtigungsdatenbank. Outlook-Mail → Papierflieger, VIP (`"vips"`, nur Absender) → Brief bis Klopfen bzw. 30 min, Teams-Nachricht → Flieger, Teams-Anruf → Meeting-Alarm. Kein Betreff oder Text, keine Namen im Log. Auf dem Laptop bestätigt: Brief und Flieger ✔, Tests 181 OK. Teams noch nicht live getestet.
  - Erkenntnis: Das neue Outlook benachrichtigt **nur für das eigene Postfach**, nicht für Vivendi Support oder CareCenter Support (getestet mit einer Testmail). Die Benachrichtigung enthält Absender (Text 1 und `sender=`), Betreff, Vorschau und `upn` = eigenes Konto.
- [x] **Schritt 3A: Support-Postfächer** (Commit `97a9f1f`): klassisches Outlook unsichtbar über COM (`pywin32`), `"support_mailboxes"`; nur Kennungen ungelesener Mails. Brief bei neuer ungelesener Mail, weg beim Lesen (egal von wem), Klopfen oder nach 30 min; Zähler in Lump Control. Auf dem Laptop: beide Postfächer gefunden, Testmail an Vivendi Support → Brief ✔, nach dem Lesen wieder weg ✔ (Lump Control zeigt beide Postfächer und die Jira-Queue unter „Support“). Tests: 187 OK.
- [x] **Schritt 4: Jira-Queue ITSD 72** (Commits `f7fe603`, `f351bd6`): Das Jira des Diakoniewerks ist **Jira Data Center** unter `service.diakoniewerk.at` (nicht Cloud). Der Jira-MCP hat kein wiederverwendbares Token (OAuth). Lump hat deshalb ein **eigenes persönliches Zugriffstoken** „Lump“ (90 Tage, läuft ca. 4.3.2027 ab; volle Benutzerrechte, die Brücke ruft nur GET auf), nur lokal in `config.json`. Neues Ticket → Papierflieger, dringend (Höchste/Hoch/Kritisch …) → Brief bis Klopfen oder bis das Ticket die Queue verlässt; Zähler in Lump Control. Läuft (`watching`, Queue gerade leer).
- [x] **Töne** für Brief (`slack_vip`, existierte im Original nicht), Papierflieger (`plane`) und Anruf (`ring`); der Installer ergänzt bestehende `sounds.json`. Tests auf dem Laptop: 193 OK.

**Erinnerung:** Das Jira-Token „Lump“ vor dem 4.3.2027 erneuern.

**Erledigt (2026-12-04, Commit `3cd940c`):** Lump Control nimmt im Kalender-Feld nur noch eine einzelne `https://`-Adresse an (`webcal://` wird umgewandelt) und lädt das Formular bei jedem Öffnen neu, damit keine veralteten Werte zurückgeschrieben werden. Auf dem Laptop noch nicht aktualisiert.

## Stand: Pause (2026-12-04)

Lump läuft als Windows-Maskottchen auf Davids Laptop (Branch `windows-mascot`). Jetzt erst einmal Alltagserfahrung sammeln. Danach:
- **Beobachten:** Kommt der Papierflieger zu oft? Bleibt der Brief zu lange? Funktionieren Teams-Nachricht und -Anruf? Stört das unsichtbare klassische Outlook (doppelte Benachrichtigungen, Arbeitsspeicher)?
- **Wartet:** Antwort bzw. Merge von jakedev796 auf [jakedev796/desk-buddy#1](https://github.com/jakedev796/desk-buddy/pull/1)
- **Wartet:** Waveshare-Board für den Kinderzimmer-Lump
- **Später:** SQL-Überwachung für Care Center und Vivendi; Jira-Token vor dem 4.3.2027 erneuern
- **Wiedereinstieg:** Auf dem Laptop zuerst `git pull` auf `windows-mascot`, dann Tests und `install.ps1`

## Kinderzimmer-Idee

Am USB-Netzteil läuft Lump im Offline-Modus: dösen, zappeln, Klopf-Gags; Nachtschlaf nur mit WLAN (Uhrzeit). **Kein Lautsprecher auf dem Board**, Töne kamen vom Laptop. Nachrüsten ginge mit einem I2S-Verstärker (z. B. MAX98357A) plus Lautsprecher und Firmware-Arbeit. Glaswürfel: kindersicher aufstellen.

**Eigenes Gerät für die Kinder bestellt (2026-12-04):** Waveshare **ESP32-S3-Touch-LCD-1.54-EN** (Amazon), ohne Akku. 1,54", 240×240, ST7789 wie Lumps Board, QMI8658 (Klopfen), Touchscreen, ES8311 mit Verstärker und **Lautsprecher**, 2 Mikrofone, 16 MB Flash / 8 MB PSRAM, Kunststoffgehäuse, 3 Tasten. Geringer Portierungsaufwand: neue Pins plus Tonausgabe. Geplant als eigenes Projekt „Kinderzimmer-Lump“ (Ton aus dem Gerät, ohne Computer, Nachtschlaf über WLAN-Zeit, Gags per Klopfen, Tippen oder Tasten), sobald das Board da ist. Gebraucht werden außerdem ein USB-C-Datenkabel zum Flashen und ein 5-V-Steckernetzteil.

## GitHub-Abgleich (2026-12-04)

- Unser PR **jakedev796/desk-buddy#1 ist gemergt**; die Korrekturen stecken damit auch in upstream PR #2 (und Jakes PR #3 „Remote Lump“). Upstream #2, #3, #4 noch offen.
- Upstream `main` (`51d50c5`, Mac-Menüleisten-Lump, Bridge-Logging, Slack-VIP-@-Erwähnungen) übernommen: in `main` (`5a86cbf`, konfliktfrei) und `windows-mascot` (`5c96f47`, Konflikt in `tools/buddy_bridge.py` gelöst: beide Seiten behalten). Tests auf dem Laptop stehen aus.
- `lump-family` bleibt bis nach Weihnachten auf dem bisherigen Stand.

## Nächste Stufen

- **Stufe 2 (Fokus):** steckt in PR #2; Test steht noch aus (siehe „Noch offen“).
- **Stufe 3 (Chat/Cowork):** UI-Automation-Baum der Windows-Claude-App (Electron) untersuchen und ein Python-Helfer, der dieselbe JSON an `/app` schickt wie der Swift-Helfer.

## Rückbau am Arbeitslaptop (2026-12-14)

Die Lump-Einrichtung wurde auf Wunsch vollständig vom Arbeitslaptop entfernt:

- Claude-Code-Hooks und Statuszeile entfernt (`install_hooks.py --uninstall`).
- Brücke und Lump Control gestoppt und aus dem Autostart genommen (`install.ps1 -Uninstall`).
- Das von der Brücke versteckt gestartete klassische Outlook beendet (Support-Postfach-Zähler entfällt damit).
- Laufzeitordner `~/.desk-buddy` gelöscht (Einstellungen, Töne, Protokolle, Jira-Token).
- Jira-API-Token „Lump“ im Atlassian-Konto widerrufen (vom Nutzer bestätigt).

Auf dem Board laufen stattdessen eigenständige Figuren (siehe privates Repo `lump-family`); der Lump mit Brücke
lässt sich jederzeit mit `install.ps1`, `install_hooks.py` und `flash.ps1` neu einrichten.
