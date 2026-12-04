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

## Dateien

| Datei | Inhalt |
|---|---|
| `docs/index.html` | Die fertige Seite (Daten eingebettet) |
| `docs/icons/` | Champion-Bilder aus Data Dragon |
| `template.html` | Seitenvorlage ohne Daten |
| `data.json` | Letzte Momentaufnahme der Mastery-Daten |
| `update.py` | Lädt neue Daten und baut die Seite |
| `.github/workflows/update.yml` | Tägliches Auto-Update über GitHub Actions |

Nicht von Riot Games unterstützt. League of Legends und alle Champion-Bilder sind Eigentum von Riot Games.
