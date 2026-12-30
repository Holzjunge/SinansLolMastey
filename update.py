"""Lädt Sinans Mastery-Daten aus der Riot API und baut docs/index.html neu.

Benutzung:
    RIOT_API_KEY=RGAPI-... python3 update.py "FNC Anifan99#EUW"
    python3 update.py --nur-seite     # ohne Riot-Key: Seite aus data.json + cosmetics.json neu bauen
"""
import io, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

ONLY_PAGE = "--nur-seite" in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
RIOT_ID = ARGS[0] if ARGS else "FNC Anifan99#EUW"
KEY = os.environ.get("RIOT_API_KEY", "")
HERE = os.path.dirname(os.path.abspath(__file__))


def get(url, riot=False):
    headers = {"User-Agent": "sinans-lol-mastery"}
    if riot and KEY:
        headers["X-Riot-Token"] = KEY
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as r:
        return json.load(r) if not url.endswith((".png", ".webp")) else r.read()


# Der LoL-Client führt viele Champions ein zweites Mal als "klassische" Version,
# mit der ID 60000 + Champion-ID. Deren Skins sind Spiegelungen der normalen Skins
# und dürfen nicht doppelt zählen.
CLASSIC = 60000
CDRAGON = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global"


def name_classic(rows):
    """Klassische Champion-Versionen lesbar benennen statt 'Unbekannt (ID 60016)'."""
    by_id = {r["id"]: r for r in rows if r["img"]}
    for r in rows:
        base = by_id.get(r["id"] - CLASSIC)
        if not r["img"] and base:
            r.update(n=f"{base['n']} (Klassisch)", t="klassische Version", r=base["r"], ic=base["id"])


def clean_cosmetics(cos):
    """Gespiegelte Skins entfernen und die Summen neu rechnen."""
    cos["skins"] = [s for s in cos["skins"] if s["champ"] < CLASSIC]
    cos["skinRp"] = sum(s["rp"] for s in cos["skins"])
    cos["totalRp"] = cos["skinRp"] + cos["chromaRp"] + cos["wardRp"]
    return cos


def catalog_stats(cos):
    """Wie viele Skins gibt es überhaupt (je Champion, Seltenheit, Thema)?"""
    catalog = {int(k): v for k, v in get(f"{CDRAGON}/default/v1/skins.json").items()
               if int(k) < CLASSIC * 1000 and not v["isBase"]}
    names = {x["id"]: x["name"] for x in get(f"{CDRAGON}/de_de/v1/skinlines.json")}
    owned = {s["id"] for s in cos["skins"]}
    champ, rar, line, line_own = Counter(), Counter(), Counter(), Counter()
    for sid, v in catalog.items():
        champ[sid // 1000] += 1
        rar[v["rarity"]] += 1
        for x in v.get("skinLines") or []:
            line[x["id"]] += 1
            line_own[x["id"]] += sid in owned
    lines = [[names[i], n, line[i]] for i, n in line_own.items() if n and names.get(i) not in (None, "", "Legacy")]
    lines.sort(key=lambda x: (-x[1], x[2], x[0]))
    return {"total": len(catalog), "champ": champ, "rar": rar, "lines": lines[:12]}


def add_cosmetics(data, old_catalog=None):
    data.pop("cos", None)
    for cos_file in (os.path.join(HERE, "cosmetics.json"), os.path.join(HERE, "pc", "cosmetics.json")):
        if os.path.exists(cos_file):
            data["cos"] = clean_cosmetics(json.load(open(cos_file, encoding="utf-8-sig")))
            try:
                data["cos"]["cat"] = catalog_stats(data["cos"])
            except (OSError, ValueError, KeyError) as e:
                print(f"Skin-Katalog nicht geladen ({e}), benutze den letzten Stand.")
                if old_catalog:
                    data["cos"]["cat"] = old_catalog
            break


def write_page(data):
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(HERE, "data.json"), "w", encoding="utf-8").write(js)
    tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
    html = tpl.replace("/*DATA*/null", js.replace("</", "<\\/"))
    open(os.path.join(HERE, "docs", "index.html"), "w", encoding="utf-8").write(html)


def main():
    try:
        old = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    old_catalog = old.get("cos", {}).get("cat")
    if ONLY_PAGE:
        name_classic(old["rows"])
        add_cosmetics(old, old_catalog)
        write_page(old)
        print("Seite neu gebaut.")
        return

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
    name_classic(rows)
    add_cosmetics(data, old_catalog)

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

    write_page(data)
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
