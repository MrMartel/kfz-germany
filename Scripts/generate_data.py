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

page_title = "Liste_der_Kfz-Kennzeichen_in_Deutschland"
api_url = f"https://de.wikipedia.org/w/api.php?action=parse&page={urllib.parse.quote(page_title)}&prop=text&format=json"
req = urllib.request.Request(
    api_url,
    headers={"User-Agent": "KfzKennzeichenFinderBot/8.0 (https://github.com/MrMartel/kfz-germany)"}
)

print("Téléchargement et restructuration (Ville en titre / Arrondissement en description)...")
resp = urllib.request.urlopen(req).read().decode("utf-8")
data = json.loads(resp)
html = data["parse"]["text"]["*"]

soup = BeautifulSoup(html, "html.parser")
plates = {}

def clean_text(cell, join_char=""):
    # Supprime les notes [1], [a], etc. avant d'extraire le texte
    for sup in cell.find_all("sup"):
        sup.decompose()
    text = cell.get_text(join_char, strip=True)
    text = re.sub(r"\*", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

for row in soup.find_all("tr"):
    cols = row.find_all(["td", "th"])
    if len(cols) < 3:
        continue

    raw_prefix = clean_text(cols[0], "")
    if not re.match(r"^[A-ZÄÖÜ]{1,3}$", raw_prefix):
        continue

    # Colonne 1 = Arrondissement / Zone administrative (ex: Ostalbkreis, Rhein-Erft-Kreis)
    admin_area = clean_text(cols[1], " ")
    # Colonne 2 = Nom réel de la ville / origine (ex: Aalen, Bergheim) -> sans espace pour ne pas couper <b>AA</b>len
    city_name = clean_text(cols[2], "")
    # Colonne 3 = Land
    raw_land = clean_text(cols[3], " ") if len(cols) > 3 else ""

    if not admin_area or admin_area.lower() in ["stadt / landkreis", "abkürzung", "unterscheidungszeichen", "bedeutung"]:
        continue

    # Si la colonne 2 est vide ou identique à l'arrondissement, on garde le nom propre
    display_city = city_name if city_name else admin_area
    display_region = admin_area if admin_area.lower() != display_city.lower() else f"Ville / Arrondissement de {display_city}"

    state_fr, land_id = "Fédéral", "bund"
    for de_name, (fr_name, lid) in LAND_MAPPING.items():
        if de_name.lower() in raw_land.lower():
            state_fr, land_id = fr_name, lid
            break

    if raw_prefix in plates:
        if display_city not in plates[raw_prefix]["city"].split(" / "):
            plates[raw_prefix]["city"] += f" / {display_city}"
        if display_region not in plates[raw_prefix]["region"].split(" ; "):
            plates[raw_prefix]["region"] += f" ; {display_region}"
    else:
        plates[raw_prefix] = {
            "prefix": raw_prefix,
            "city": display_city,
            "state": state_fr,
            "landId": land_id,
            "region": display_region
        }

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

print(f"Terminé : {len(sorted_plates)} préfixes générés avec les noms de villes en titre !")