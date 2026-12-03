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

## Dateien

| Datei | Inhalt |
|---|---|
| `docs/index.html` | Die fertige Seite (Daten eingebettet) |
| `docs/icons/` | Champion-Bilder aus Data Dragon |
| `template.html` | Seitenvorlage ohne Daten |
| `data.json` | Letzte Momentaufnahme der Mastery-Daten |
| `update.py` | Lädt neue Daten und baut die Seite |

Nicht von Riot Games unterstützt. League of Legends und alle Champion-Bilder sind Eigentum von Riot Games.
