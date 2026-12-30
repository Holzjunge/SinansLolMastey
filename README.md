# Sinans LoL-Mastery

Eine Webseite mit Sinans Champion-Mastery in League of Legends (Riot ID `FNC Anifan99#EUW`, Server EUW): Kennzahlen, Top 12, Verteilung nach Level und eine sortier- und filterbare Tabelle aller Champions.

Die fertige Seite liegt in [`docs/index.html`](docs/index.html). Du kannst sie lokal im Browser öffnen, am besten über einen kleinen Webserver, damit die Bilder laden:

```bash
cd docs && python3 -m http.server 8000
```

Danach im Browser `http://localhost:8000` öffnen.

## Daten aktualisieren

1. Auf <https://developer.riotgames.com> einloggen und den „Development API Key“ kopieren. Er gilt 24 Stunden.
2. Pillow installieren, falls nötig: `pip install pillow`
3. Skript ausführen:

```bash
RIOT_API_KEY=RGAPI-dein-key python3 update.py "FNC Anifan99#EUW"
```

Das Skript holt die Daten von der Riot API (account-v1, champion-mastery-v4) und Data Dragon, schreibt `data.json` und baut `docs/index.html` aus `template.html` neu. Den API-Key nie committen.

## Automatisch aktualisieren (jeden Tag)

Der Workflow `.github/workflows/update.yml` lädt jeden Morgen (05:17 UTC) neue Daten, baut die Seite und committet sie. GitHub Pages zeigt danach automatisch den neuen Stand.

### Einen dauerhaften Riot-Key besorgen

Der normale Development Key läuft nach 24 Stunden ab. Für das tägliche Update brauchst du einen **Personal API Key**:

1. Auf <https://developer.riotgames.com> einloggen und oben auf **Register Product** klicken.
2. **Personal API Key** wählen.
3. Formular ausfüllen:
   - Produktname, z. B. „Sinans LoL-Mastery“
   - Beschreibung, z. B. „Private Webseite, die einmal am Tag die Champion-Mastery eines Spielers über champion-mastery-v4 lädt und als Tabelle anzeigt.“
   - Link: `https://github.com/Holzjunge/SinansLolMastey`
   - Richtlinien bestätigen und absenden.
4. Warten, bis Riot den Antrag freigibt (meist einige Tage). Den Status siehst du im Dashboard unter **Apps**. Danach steht dort ein Key, der nicht abläuft.

### Key bei GitHub hinterlegen

1. Im Repo **Settings → Secrets and variables → Actions** öffnen.
2. **New repository secret**: Name `RIOT_API_KEY`, Wert = dein Key (`RGAPI-…`).
3. Den Key nie in eine Datei schreiben oder committen.

Bis der Personal Key freigegeben ist, kannst du auch den 24-Stunden-Key als Secret eintragen. Dann funktioniert das Update nur an diesem einen Tag.

### Sofort aktualisieren

Im Repo auf **Actions → Mastery aktualisieren → Run workflow** klicken. Schlägt ein Lauf mit „Riot-Key ungültig oder abgelaufen“ fehl, erneuere das Secret.

## Account-Wert (Skins und Cosmetics)

Welche Skins ein Account besitzt, verrät die Riot API nicht, nur der LoL-Client am PC. Dafür gibt es das Skript im Ordner `pc/`:

1. Dieses Repository als ZIP herunterladen (**Code → Download ZIP**) und entpacken.
2. League of Legends am PC starten und einloggen.
3. `pc/skins-auslesen.bat` doppelklicken. Das Skript liest nur, es kauft oder ändert nichts.
4. Die neue Datei `pc/cosmetics.json` auf GitHub hochladen: **Add file → Upload files**, ins Hauptverzeichnis, dann **Commit changes**.
5. Fertig: Nach dem Hochladen baut GitHub die Seite automatisch neu, nach ein bis zwei Minuten steht der Wert oben.

Neue Skins gekauft? Schritte 2 bis 5 wiederholen.

Aus denselben Daten entsteht die **Skin-Statistik** (Champions mit den meisten Skins, Seltenheit, Champion-Klasse, Themen, Liste aller Skins). Wie viele Skins es insgesamt gibt, kommt von CommunityDragon.

Der Client führt viele Champions zusätzlich als „klassische“ Version (ID ab 60000) mit gespiegelten Skins. Diese zählen nicht mit, sonst wären sie doppelt.

Nur die Seite neu bauen, ohne Riot-Key: `python3 update.py --nur-seite`

Der Wert ist der **Shop-Kaufwert**, kein Verkaufswert. Wenn der Client echte RP-Preise liefert, werden die benutzt, sonst Richtwerte nach Seltenheit: Standard 975, Epic 1.350, Legendary 1.820, Ultimate 3.250 RP, Chroma 290, Ward 640. Mythic/Prestige (3.000), Exalted (5.000) und Transcendent (25.000 RP) sind grob geschätzt, weil sie nicht direkt für RP kaufbar sind. Emotes und Icons werden nur gezählt. Euro: 575 RP = 4,99 €. Die Richtwerte stehen oben in `pc/skins-auslesen.ps1` und lassen sich dort ändern.

## Dateien

| Datei | Inhalt |
|---|---|
| `docs/index.html` | Die fertige Seite (Daten eingebettet) |
| `docs/icons/` | Champion-Bilder aus Data Dragon |
| `template.html` | Seitenvorlage ohne Daten |
| `data.json` | Letzte Momentaufnahme der Mastery-Daten |
| `update.py` | Lädt neue Daten und baut die Seite |
| `pc/skins-auslesen.bat` / `.ps1` | Liest Skins am PC aus und schätzt den Wert |
| `cosmetics.json` | Ausgelesene Skins (nach dem Hochladen) |
| `.github/workflows/update.yml` | Tägliches Auto-Update über GitHub Actions |

Nicht von Riot Games unterstützt. League of Legends und alle Champion-Bilder sind Eigentum von Riot Games.
