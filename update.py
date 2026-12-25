"""Lädt Sinans Mastery-Daten aus der Riot API und baut docs/index.html neu.

Benutzung:
    RIOT_API_KEY=RGAPI-... python3 update.py "FNC Anifan99#EUW"
"""
import io, json, os, sys, time, urllib.error, urllib.parse, urllib.request

RIOT_ID = sys.argv[1] if len(sys.argv) > 1 else "FNC Anifan99#EUW"
KEY = os.environ.get("RIOT_API_KEY", "")
HERE = os.path.dirname(os.path.abspath(__file__))


def get(url, riot=False):
    headers = {"User-Agent": "sinans-lol-mastery"}
    if riot and KEY:
        headers["X-Riot-Token"] = KEY
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as r:
        return json.load(r) if not url.endswith((".png", ".webp")) else r.read()


def main():
    name, tag = RIOT_ID.split("#", 1)
    acc = get(f"https://europe.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{urllib.parse.quote(name)}/{urllib.parse.quote(tag)}", True)
    puuid = acc["puuid"]
    base = "https://euw1.api.riotgames.com/lol/champion-mastery/v4"
    masteries = get(f"{base}/champion-masteries/by-puuid/{puuid}", True)
    score = get(f"{base}/scores/by-puuid/{puuid}", True)
    ver = get("https://ddragon.leagueoflegends.com/api/versions.json")[0]
    champs = get(f"https://ddragon.leagueoflegends.com/cdn/{ver}/data/de_DE/champion.json")["data"]
    ch = {int(c["key"]): c for c in champs.values()}

    rows, seen = [], set()
    for m in masteries:
        c = ch.get(m["championId"])
        seen.add(m["championId"])
        rows.append({"id": m["championId"],
                     "n": c["name"] if c else f"Unbekannt (ID {m['championId']})",
                     "t": c["title"] if c else "nicht in Riots Champion-Liste",
                     "r": c["tags"] if c else [], "img": bool(c),
                     "l": m["championLevel"], "p": m["championPoints"],
                     "s": m["championPointsSinceLastLevel"], "u": m["championPointsUntilNextLevel"],
                     "mk": m.get("markRequiredForNextLevel", 0), "tk": m.get("tokensEarned", 0),
                     "g": m.get("milestoneGrades", []), "lp": m["lastPlayTime"]})
    for k, c in ch.items():
        if k not in seen:
            rows.append({"id": k, "n": c["name"], "t": c["title"], "r": c["tags"], "img": True,
                         "l": 0, "p": 0, "s": 0, "u": 0, "mk": 0, "tk": 0, "g": [], "lp": 0})

    data = {"who": f"{acc['gameName']}#{acc['tagLine']}", "score": score, "ver": ver,
            "at": int(time.time() * 1000), "total": len(ch), "rows": rows}
    for cos_file in (os.path.join(HERE, "cosmetics.json"), os.path.join(HERE, "pc", "cosmetics.json")):
        if os.path.exists(cos_file):
            data["cos"] = json.load(open(cos_file, encoding="utf-8-sig"))
            break
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(HERE, "data.json"), "w", encoding="utf-8").write(js)

    # Champion-Bilder (nur fehlende laden)
    icons = os.path.join(HERE, "docs", "icons")
    os.makedirs(icons, exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    for c in ch.values():
        out = os.path.join(icons, f"{c['key']}.webp")
        if os.path.exists(out):
            continue
        raw = get(f"https://ddragon.leagueoflegends.com/cdn/{ver}/img/champion/{c['image']['full']}")
        if Image is None:
            sys.exit("Pillow fehlt: pip install pillow")
        Image.open(io.BytesIO(raw)).convert("RGB").resize((80, 80), Image.LANCZOS).save(out, "WEBP", quality=82)

    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    html = tpl.replace("/*DATA*/null", js.replace("</", "<\\/"))
    open(os.path.join(HERE, "docs", "index.html"), "w", encoding="utf-8").write(html)
    print(f"{data['who']}: {len(masteries)} Champions, Score {score}, {sum(r['p'] for r in rows):,} Punkte")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            sys.exit(f"Riot-Key ungültig oder abgelaufen (HTTP {e.code}). "
                     "Erneuere das Secret RIOT_API_KEY bzw. die Umgebungsvariable.")
        if e.code == 404:
            sys.exit(f"Nicht gefunden (HTTP 404): Stimmt die Riot ID '{RIOT_ID}'?")
        sys.exit(f"Fehler von {e.url}: HTTP {e.code}")
