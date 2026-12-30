# Liest Skins, Chromas, Wards, Emotes und Icons aus dem laufenden LoL-Client
# und schätzt den Shop-Wert in RP und Euro. Ergebnis: cosmetics.json
#
# Start: skins-auslesen.bat doppelklicken (LoL-Client muss offen und eingeloggt sein).
# Es wird nichts gekauft oder verändert, das Skript liest nur.

param(
    [int]$Port = 0,
    [string]$Token = "",
    [string]$OutFile = "",
    [string]$CDragon = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default/v1"
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $OutFile) { $OutFile = Join-Path $here "cosmetics.json" }

# Richtwerte in RP, wenn der Client keinen echten Shop-Preis liefert.
# Mit * = grobe Schätzung, weil diese Skins nicht direkt für RP kaufbar sind.
$RATES = [ordered]@{
    kNoRarity     = 975
    kRare         = 975
    kEpic         = 1350
    kLegendary    = 1820
    kUltimate     = 3250
    kMythic       = 3000
    kExalted      = 5000
    kTranscendent = 25000
    chroma        = 290
    ward          = 640
}
$EUR_PER_1000_RP = 8.68   # 575 RP = 4,99 EUR (EUW)

function Say($text, $color = "Gray") { Write-Host $text -ForegroundColor $color }
function Fail($text) {
    Say ""
    Say $text "Red"
    exit 1
}

Say "Sinans LoL-Mastery: Skins auslesen" "Yellow"
Say ""

# --- 1. Port und Passwort des Clients finden -------------------------------
if (-not $Port -or -not $Token) {
    try {
        $proc = Get-CimInstance Win32_Process -Filter "Name='LeagueClientUx.exe'" -ErrorAction Stop | Select-Object -First 1
        if ($proc -and $proc.CommandLine) {
            if ($proc.CommandLine -match '--app-port=(\d+)') { $Port = [int]$Matches[1] }
            if ($proc.CommandLine -match '--remoting-auth-token=([\w-]+)') { $Token = $Matches[1] }
        }
    } catch { }
}
if (-not $Port -or -not $Token) {
    $lockfiles = @("C:\Riot Games\League of Legends\lockfile", "D:\Riot Games\League of Legends\lockfile")
    foreach ($lf in $lockfiles) {
        if (Test-Path $lf) {
            $parts = (Get-Content $lf -Raw).Split(":")
            if ($parts.Length -ge 4) { $Port = [int]$parts[2]; $Token = $parts[3] }
            break
        }
    }
}
if (-not $Port -or -not $Token) {
    Fail "Der LoL-Client wurde nicht gefunden. Bitte League of Legends starten, einloggen und das Skript noch einmal starten."
}

# --- 2. Verbindung zum Client (nur 127.0.0.1, selbst signiertes Zertifikat) -
$isCore = $PSVersionTable.PSVersion.Major -ge 6
if (-not $isCore) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    if (-not ("LcuTrust" -as [type])) {
        Add-Type @"
using System.Net;
using System.Net.Security;
using System.Security.Cryptography.X509Certificates;
public static class LcuTrust {
    public static bool Check(object sender, X509Certificate cert, X509Chain chain, SslPolicyErrors errors) {
        if (errors == SslPolicyErrors.None) return true;
        var req = sender as HttpWebRequest;
        return req != null && req.RequestUri.Host == "127.0.0.1";
    }
    public static void Enable() {
        ServicePointManager.ServerCertificateValidationCallback = new RemoteCertificateValidationCallback(Check);
    }
}
"@
    }
    [LcuTrust]::Enable()
}
$auth = "Basic " + [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("riot:$Token"))
$base = "https://127.0.0.1:$Port"

function Lcu($path) {
    # Antwort selbst als UTF-8 lesen: Windows PowerShell 5.1 nimmt sonst Latin-1 (kaputte Umlaute).
    $p = @{ Uri = "$base$path"; Headers = @{ Authorization = $auth }; Method = "Get"; UseBasicParsing = $true }
    if ($isCore) { $p.SkipCertificateCheck = $true }
    $r = Invoke-WebRequest @p
    $text = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
    return ($text | ConvertFrom-Json)
}
function Web($url) {
    $p = @{ Uri = $url; Method = "Get"; UseBasicParsing = $true }
    $r = Invoke-WebRequest @p
    $text = [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
    return ($text | ConvertFrom-Json)
}

$missing = @()

try {
    $me = Lcu "/lol-summoner/v1/current-summoner"
} catch {
    Fail "Der Client antwortet nicht ($($_.Exception.Message)). Ist er fertig geladen und bist du eingeloggt?"
}
$who = "$($me.gameName)#$($me.tagLine)"
if (-not $me.gameName) { $who = "$($me.displayName)" }
Say "Eingeloggt als $who" "Green"

# --- 3. Skin-Daten von CommunityDragon --------------------------------------
Say "Lade Skin-Liste (CommunityDragon) ..."
try {
    $cdSkins = Web "$CDragon/skins.json"
} catch {
    Fail "Die Skin-Liste konnte nicht geladen werden ($($_.Exception.Message)). Bist du mit dem Internet verbunden?"
}
$skinInfo = @{}
foreach ($prop in $cdSkins.PSObject.Properties) { $skinInfo[[string]$prop.Value.id] = $prop.Value }

# Echte Shop-Preise, falls der Client sie liefert
$shopPrice = @{}
try {
    $catalog = Lcu "/lol-catalog/v1/items/CHAMPION_SKIN"
    foreach ($item in @($catalog)) {
        $rp = @($item.prices) | Where-Object { $_.currency -eq "RP" } | Select-Object -First 1
        if ($rp -and $rp.cost -gt 0) { $shopPrice[[string]$item.itemId] = [int]$rp.cost }
    }
    Say "Shop-Preise aus dem Client: $($shopPrice.Count)"
} catch {
    $missing += "Shop-Preise (es werden Richtwerte benutzt)"
}

# --- 4. Eigene Skins und Chromas --------------------------------------------
Say "Lese deine Skins ..."
$skins = @()
$chromaCount = 0
try {
    $champs = Lcu "/lol-champions/v1/inventories/$($me.summonerId)/champions"
} catch {
    Fail "Die Champion- und Skin-Liste konnte nicht gelesen werden ($($_.Exception.Message))."
}
foreach ($ch in @($champs)) {
    # "Klassische" Champion-Versionen (ID ab 60000) spiegeln normale Skins: nicht doppelt zählen.
    if ([int]$ch.id -ge 60000) { continue }
    foreach ($s in @($ch.skins)) {
        if ($s.isBase) { continue }
        if ($s.ownership -and $s.ownership.owned) {
            $id = [string]$s.id
            $info = $skinInfo[$id]
            $rar = "kNoRarity"
            $legacy = $false
            $name = $s.name
            if ($info) {
                $rar = $info.rarity; $legacy = [bool]$info.isLegacy
                if (-not $name) { $name = $info.name }
            }
            $src = "est"
            if ($shopPrice.ContainsKey($id)) { $rp = $shopPrice[$id]; $src = "shop" }
            elseif ($RATES.Contains($rar)) { $rp = $RATES[$rar] }
            else { $rp = $RATES["kNoRarity"] }
            $skins += [ordered]@{ id = [int]$s.id; champ = [int]$ch.id; name = $name; rar = $rar; rp = [int]$rp; src = $src; legacy = $legacy }
        }
        foreach ($c in @($s.chromas)) {
            if ($c -and $c.ownership -and $c.ownership.owned) { $chromaCount++ }
        }
    }
}
Say "Skins: $($skins.Count), Chromas: $chromaCount" "Green"

# --- 5. Wards, Emotes, Icons ------------------------------------------------
function Owned($type) {
    $q = [Uri]::EscapeDataString("[`"$type`"]")
    $items = Lcu "/lol-inventory/v1/inventory?inventoryTypes=$q"
    return @(@($items) | Where-Object { $_ -and $_.ownershipType -eq "OWNED" })
}
$wards = 0; $emotes = 0; $icons = 0
try { $wards = @(Owned "WARD_SKIN" | Where-Object { $_.itemId -ne 0 }).Count } catch { $missing += "Ward-Skins" }
try { $emotes = @(Owned "EMOTE").Count } catch { $missing += "Emotes" }
try { $icons = @(Owned "SUMMONER_ICON").Count } catch { $missing += "Beschwörer-Icons" }
Say "Wards: $wards, Emotes: $emotes, Icons: $icons" "Green"

# --- 6. Summe und Datei schreiben -------------------------------------------
$skinRp = 0; foreach ($s in $skins) { $skinRp += $s.rp }
$chromaRp = $chromaCount * $RATES["chroma"]
$wardRp = $wards * $RATES["ward"]
$totalRp = $skinRp + $chromaRp + $wardRp
$eur = [math]::Round($totalRp / 1000 * $EUR_PER_1000_RP)

$out = [ordered]@{
    version = 1
    at = [int64](([DateTimeOffset]::UtcNow).ToUnixTimeMilliseconds())
    who = $who
    eurPer1000 = $EUR_PER_1000_RP
    rates = $RATES
    skins = @($skins | Sort-Object { -$_.rp }, { $_.name })
    chromas = $chromaCount
    wards = $wards
    emotes = $emotes
    icons = $icons
    skinRp = $skinRp
    chromaRp = $chromaRp
    wardRp = $wardRp
    totalRp = $totalRp
    missing = $missing
}
$json = $out | ConvertTo-Json -Depth 6
[IO.File]::WriteAllText($OutFile, $json, (New-Object Text.UTF8Encoding($false)))

Say ""
Say ("Geschätzter Shop-Wert: {0:N0} RP, ca. {1:N0} Euro" -f $totalRp, $eur) "Yellow"
if ($missing.Count) { Say ("Nicht gelesen: " + ($missing -join ", ")) "DarkYellow" }
Say ""
Say "Gespeichert in: $OutFile" "Green"
Say "Diese Datei jetzt auf GitHub hochladen (Add file > Upload files)."
