
import math
import unicodedata


CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e", "ж": "z",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "c", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "c", "џ": "dz", "ш": "s", "đ": "dj",
}

NOISE_WORDS = ("urban municipality", "municipality", "gradska opstina")

TOWN_ALIASES = {"belgrade": "beograd", "belgrad": "beograd"}

BELGRADE_POSTCODE_PREFIX = "11"

# Approximate coordinates of larger Serbian towns and cities.
# Coordinates are (latitude, longitude).
TOWN_COORDINATES = {
    "beograd": (44.7866, 20.4489),
    "novi sad": (45.2671, 19.8335),
    "nis": (43.3209, 21.8958),
    "kragujevac": (44.0128, 20.9114),
    "subotica": (46.1000, 19.6650),
    "zrenjanin": (45.3836, 20.3814),
    "pancevo": (44.8708, 20.6403),
    "cacak": (43.8914, 20.3497),
    "kraljevo": (43.7258, 20.6896),
    "krusevac": (43.5833, 21.3333),
    "smederevo": (44.6644, 20.9276),
    "sabac": (44.7467, 19.6900),
    "valjevo": (44.2751, 19.8982),
    "uzice": (43.8554, 19.8425),
    "leskovac": (42.9981, 21.9461),
    "vranje": (42.5514, 21.9003),
    "zajecar": (43.9036, 22.2847),
    "sombor": (45.7742, 19.1122),
    "backa topola": (45.8150, 19.6318),
    "vrbas": (45.5714, 19.6408),
    "kikinda": (45.8297, 20.4653),
    "sremska mitrovica": (44.9764, 19.6122),
    "indjija": (45.0482, 20.0816),
    "ruma": (45.0081, 19.8222),
    "stara pazova": (44.9850, 20.1600),
    "pozarevac": (44.6213, 21.1871),
    "jagodina": (43.9771, 21.2612),
    "paracin": (43.8608, 21.4078),
    "bor": (44.0748, 22.0959),
    "prokuplje": (43.2342, 21.5881),
    "pirot": (43.1531, 22.5861),
    "novi pazar": (43.1367, 20.5122),
    "loznica": (44.5333, 19.2258),
    "bajina basta": (43.9700, 19.5670),
    "sremski karlovci": (45.2021, 19.9338),
    "kopaonik": (43.2847, 20.8106),
    "vrsac": (45.1167, 21.3036),
    "arandjelovac": (44.3069, 20.5600),
    "gornji milanovac": (44.0260, 20.4615),
    "trstenik": (43.6169, 21.0025),
    "raska": (43.2872, 20.6153),
}


def normalize_town(text):
    """Normalize town names to lowercase Latin without diacritics."""
    text = (text or "").strip().lower()
    text = "".join(CYRILLIC_TO_LATIN.get(letter, letter) for letter in text)

    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        letter for letter in text
        if not unicodedata.combining(letter)
    )

    for word in NOISE_WORDS:
        text = text.replace(word, " ")

    text = " ".join(text.split())
    return TOWN_ALIASES.get(text, text)


def distance_km(lat1, lon1, lat2, lon2):
    """Calculate the distance between two coordinates using the Haversine formula."""
    earth_radius_km = 6371.0

    lat1, lon1, lat2, lon2 = map(
        math.radians, (lat1, lon1, lat2, lon2)
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 2 * earth_radius_km * math.asin(math.sqrt(a))


def town_from_coordinates(latitude, longitude, max_distance_km=25):
    """Return the nearest known town if it is within the allowed distance."""
    if latitude is None or longitude is None:
        return ""

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return ""

    nearest_town = ""
    nearest_distance = float("inf")

    for town, (town_lat, town_lon) in TOWN_COORDINATES.items():
        distance = distance_km(
            latitude, longitude, town_lat, town_lon
        )

        if distance < nearest_distance:
            nearest_distance = distance
            nearest_town = town

    if nearest_distance <= max_distance_km:
        return nearest_town

    return ""


def town_from_address(address):
    """Determine the town from OCM address information."""
    town = normalize_town(address.get("Town"))

    if town:
        return town

    postcode = str(address.get("Postcode") or "")

    if postcode.startswith(BELGRADE_POSTCODE_PREFIX):
        return normalize_town("Beograd")

    return town_from_coordinates(
        address.get("Latitude"),
        address.get("Longitude"),
    )
