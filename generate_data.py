import urllib.request
import urllib.parse
import json
import re
from bs4 import BeautifulSoup

LAND_MAPPING = {
    "Baden-Württemberg": ("Bade-Wurtemberg", "bw"),
    "Bayern": ("Bavière", "bayern"),
    "Berlin": ("Berlin", "berlin"),
    "Brandenburg": ("Brandebourg", "brandenburg"),
    "Bremen": ("Brême", "bremen"),
    "Hamburg": ("Hambourg", "hamburg"),
    "Hessen": ("Hesse", "hessen"),
    "Mecklenburg-Vorpommern": ("Mecklembourg-Poméranie-Occidentale", "mv"),
    "Niedersachsen": ("Basse-Saxe", "niedersachsen"),
    "Nordrhein-Westfalen": ("Rhénanie-du-Nord-Westphalie", "nrw"),
    "Rheinland-Pfalz": ("Rhénanie-Palatinat", "rlp"),
    "Saarland": ("Sarre", "saarland"),
    "Sachsen": ("Saxe", "sachsen"),
    "Sachsen-Anhalt": ("Saxe-Anhalt", "st"),
    "Schleswig-Holstein": ("Schleswig-Holstein", "sh"),
    "Thüringen": ("Thuringe", "thueringen"),
    "bundesweit": ("Fédéral", "bund")
}

# Sous-pages officielles de Wikipédia DE (A-Z + Umlauts + Sonderkennzeichen)
SECTIONS = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
    "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
    "Ä", "Ö", "Ü"
]

plates = {}

for letter in SECTIONS:
    page_title = f"Liste_der_Kfz-Kennzeichen_in_Deutschland_({letter})"
    api_url = f"https://de.wikipedia.org/w/api.php?action=parse&page={urllib.parse.quote(page_title)}&prop=text&format=json"
    req = urllib.request.Request(api_url, headers={"User-Agent": "KfzKennzeichenFinder/8.0"})

    try:
        resp = urllib.request.urlopen(req).read().decode("utf-8")
        data = json.loads(resp)
        if "parse" not in data:
            continue
        html = data["parse"]["text"]["*"]
    except Exception as e:
        print(f"Erreur sur {letter} : {e}")
        continue

    soup = BeautifulSoup(html, "html.parser")
    for row in soup.find_all("tr"):
        cols = row.find_all(["td", "th"])
        if len(cols) < 3:
            continue

        raw_prefix = re.sub(r"\[.*?\]|\*", "", cols[0].get_text(strip=True)).strip()
        # Vérifie que la première colonne est bien un préfixe allemand (1 à 3 lettres majuscules)
        if not re.match(r"^[A-ZÄÖÜ]{1,3}$", raw_prefix):
            continue

        city = re.sub(r"\[.*?\]", "", cols[1].get_text(" ", strip=True)).strip()
        city = re.sub(r"\s+", " ", city)

        raw_origin = re.sub(r"\[.*?\]", "", cols[2].get_text(" ", strip=True)).strip()
        raw_land = re.sub(r"\[.*?\]", "", cols[3].get_text(" ", strip=True)).strip() if len(cols) > 3 else ""

        if not city or city.lower() in ["stadt / landkreis", "gebühreneinzugszentrale", "abkürzung"]:
            continue

        state_fr, land_id = "Fédéral", "bund"
        for de_name, (fr_name, lid) in LAND_MAPPING.items():
            if de_name.lower() in raw_land.lower():
                state_fr, land_id = fr_name, lid
                break

        region_desc = f"{city} ({raw_origin})" if raw_origin and raw_origin.lower() != city.lower() else city

        if raw_prefix in plates:
            if city not in plates[raw_prefix]["city"]:
                plates[raw_prefix]["city"] += f" / {city}"
            if region_desc not in plates[raw_prefix]["region"]:
                plates[raw_prefix]["region"] += f" ; {region_desc}"
        else:
            plates[raw_prefix] = {
                "prefix": raw_prefix,
                "city": city,
                "state": state_fr,
                "landId": land_id,
                "region": region_desc
            }

    print(f"Lettre {letter} traitée ({len(plates)} préfixes cumulés)...")

# Ajout manuel des préfixes fédéraux et diplomatiques spéciaux
SPECIAL_PLATES = [
    {"prefix": "0", "city": "Corps diplomatique (Diplomatenkennzeichen)", "state": "Fédéral", "landId": "bund", "region": "Véhicules diplomatiques et organisations internationales en Allemagne"},
    {"prefix": "BD", "city": "Bundestag / Bundesregierung / Bundesrat", "state": "Fédéral", "landId": "bund", "region": "Organes constitutionnels de la République fédérale d'Allemagne"},
    {"prefix": "BP", "city": "Bundespolizei", "state": "Fédéral", "landId": "bund", "region": "Police fédérale allemande"},
    {"prefix": "BW", "city": "Bundes-Wasserstraßen- und Schifffahrtsverwaltung", "state": "Fédéral", "landId": "bund", "region": "Administration fédérale des voies navigables et de la navigation"},
    {"prefix": "THW", "city": "Technisches Hilfswerk", "state": "Fédéral", "landId": "bund", "region": "Agence fédérale de secours technique"},
    {"prefix": "Y", "city": "Bundeswehr", "state": "Fédéral", "landId": "bund", "region": "Forces armées fédérales allemandes"}
]

for sp in SPECIAL_PLATES:
    if sp["prefix"] not in plates:
        plates[sp["prefix"]] = sp

sorted_plates = sorted(plates.values(), key=lambda x: x["prefix"])

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(sorted_plates, f, ensure_ascii=False, indent=2)

print(f"\nTerminé : {len(sorted_plates)} préfixes uniques enregistrés dans data.json !")