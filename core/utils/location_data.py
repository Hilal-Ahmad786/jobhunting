#!/usr/bin/env python3
"""Location suggestions with alias + accent-insensitive matching.

Typing "turkey", "türkiye", "TÜRKİYE", "turkiye", "ist" or "izmir" all find the
right entries. Inserted text always uses the widely understood English form
(e.g. "Istanbul, Turkey") so job-board scrapers get a consistent value.
"""

import re
import unicodedata
from typing import Dict, List, Tuple

# country -> (aliases, cities)
COUNTRIES: Dict[str, Tuple[List[str], List[str]]] = {
    "Turkey": (["Türkiye", "Turkiye", "Republic of Turkey", "TR"],
               ["Istanbul", "Ankara", "Izmir", "Bursa", "Antalya", "Adana", "Konya", "Gaziantep",
                "Kocaeli", "Kayseri", "Mersin", "Eskisehir", "Diyarbakir", "Samsun", "Denizli",
                "Trabzon", "Sakarya", "Tekirdag", "Mugla", "Balikesir", "Malatya", "Erzurum",
                "Sanliurfa", "Manisa", "Aydin", "Hatay", "Kahramanmaras", "Van", "Bodrum", "Uskudar"]),
    "United States": (["USA", "US", "United States of America", "America"],
                      ["New York, NY", "San Francisco, CA", "Los Angeles, CA", "Chicago, IL", "Seattle, WA",
                       "Austin, TX", "Boston, MA", "Denver, CO", "Atlanta, GA", "Houston, TX", "Dallas, TX",
                       "Miami, FL", "Washington, DC", "San Diego, CA", "Phoenix, AZ", "Philadelphia, PA",
                       "Portland, OR", "Charlotte, NC", "Minneapolis, MN", "Raleigh, NC"]),
    "United Kingdom": (["UK", "Great Britain", "England", "Britain"],
                       ["London", "Manchester", "Birmingham", "Edinburgh", "Glasgow", "Bristol", "Leeds",
                        "Liverpool", "Cambridge", "Oxford", "Cardiff", "Belfast"]),
    "Germany": (["Deutschland", "DE"], ["Berlin", "Munich", "Hamburg", "Frankfurt", "Cologne", "Stuttgart",
                                        "Düsseldorf", "Leipzig", "Dresden", "Nuremberg"]),
    "Canada": (["CA"], ["Toronto, ON", "Vancouver, BC", "Montreal, QC", "Calgary, AB", "Ottawa, ON",
                        "Edmonton, AB", "Waterloo, ON"]),
    "Australia": (["AU"], ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide", "Canberra"]),
    "United Arab Emirates": (["UAE", "Emirates"], ["Dubai", "Abu Dhabi", "Sharjah"]),
    "Saudi Arabia": (["KSA", "SA"], ["Riyadh", "Jeddah", "Dammam", "NEOM"]),
    "Qatar": ([], ["Doha"]),
    "Kuwait": ([], ["Kuwait City"]),
    "Bahrain": ([], ["Manama"]),
    "Oman": ([], ["Muscat"]),
    "Egypt": ([], ["Cairo", "Alexandria"]),
    "Pakistan": (["PK"], ["Karachi", "Lahore", "Islamabad", "Rawalpindi", "Faisalabad"]),
    "India": (["IN", "Bharat"], ["Bangalore", "Mumbai", "Delhi", "Hyderabad", "Pune", "Chennai", "Kolkata",
                                 "Gurgaon", "Noida", "Ahmedabad"]),
    "Singapore": (["SG"], []),
    "Netherlands": (["Holland", "NL"], ["Amsterdam", "Rotterdam", "The Hague", "Eindhoven", "Utrecht"]),
    "France": (["FR"], ["Paris", "Lyon", "Marseille", "Toulouse", "Nice"]),
    "Spain": (["España", "ES"], ["Madrid", "Barcelona", "Valencia", "Seville"]),
    "Italy": (["Italia", "IT"], ["Milan", "Rome", "Turin", "Bologna"]),
    "Portugal": ([], ["Lisbon", "Porto"]),
    "Ireland": ([], ["Dublin", "Cork", "Galway"]),
    "Switzerland": (["Schweiz", "Suisse", "CH"], ["Zurich", "Geneva", "Basel", "Bern"]),
    "Austria": (["Österreich"], ["Vienna", "Graz", "Salzburg"]),
    "Belgium": ([], ["Brussels", "Antwerp"]),
    "Sweden": ([], ["Stockholm", "Gothenburg", "Malmö"]),
    "Norway": ([], ["Oslo", "Bergen"]),
    "Denmark": ([], ["Copenhagen", "Aarhus"]),
    "Finland": ([], ["Helsinki", "Espoo"]),
    "Poland": (["Polska"], ["Warsaw", "Krakow", "Wroclaw", "Gdansk"]),
    "Czech Republic": (["Czechia"], ["Prague", "Brno"]),
    "Romania": ([], ["Bucharest", "Cluj-Napoca"]),
    "Greece": ([], ["Athens", "Thessaloniki"]),
    "Ukraine": ([], ["Kyiv", "Lviv"]),
    "Russia": ([], ["Moscow", "Saint Petersburg"]),
    "Azerbaijan": ([], ["Baku"]),
    "Georgia": ([], ["Tbilisi"]),
    "Kazakhstan": ([], ["Almaty", "Astana"]),
    "Israel": ([], ["Tel Aviv", "Jerusalem", "Haifa"]),
    "Jordan": ([], ["Amman"]),
    "Lebanon": ([], ["Beirut"]),
    "Iraq": ([], ["Baghdad", "Erbil"]),
    "Morocco": ([], ["Casablanca", "Rabat"]),
    "Nigeria": ([], ["Lagos", "Abuja"]),
    "Kenya": ([], ["Nairobi"]),
    "South Africa": (["ZA"], ["Johannesburg", "Cape Town", "Pretoria", "Durban"]),
    "Brazil": (["Brasil"], ["São Paulo", "Rio de Janeiro", "Brasília"]),
    "Mexico": (["México"], ["Mexico City", "Guadalajara", "Monterrey"]),
    "Argentina": ([], ["Buenos Aires"]),
    "Colombia": ([], ["Bogotá", "Medellín"]),
    "Chile": ([], ["Santiago"]),
    "Japan": ([], ["Tokyo", "Osaka", "Kyoto"]),
    "South Korea": (["Korea"], ["Seoul", "Busan"]),
    "China": ([], ["Shanghai", "Beijing", "Shenzhen", "Guangzhou", "Hong Kong"]),
    "Hong Kong": ([], []),
    "Taiwan": ([], ["Taipei"]),
    "Malaysia": ([], ["Kuala Lumpur", "Penang"]),
    "Indonesia": ([], ["Jakarta", "Bali"]),
    "Philippines": ([], ["Manila", "Cebu"]),
    "Thailand": ([], ["Bangkok"]),
    "Vietnam": ([], ["Ho Chi Minh City", "Hanoi"]),
    "Bangladesh": ([], ["Dhaka"]),
    "Sri Lanka": ([], ["Colombo"]),
    "New Zealand": (["NZ"], ["Auckland", "Wellington"]),
}

PROVINCES = [
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Aksaray", "Amasya", "Ankara", "Antalya", "Ardahan", "Artvin",
    "Aydın", "Balıkesir", "Bartın", "Batman", "Bayburt", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa",
    "Çanakkale", "Çankırı", "Çorum", "Denizli", "Diyarbakır", "Düzce", "Edirne", "Elazığ", "Erzincan", "Erzurum",
    "Eskişehir", "Gaziantep", "Giresun", "Gümüşhane", "Hakkari", "Hatay", "Iğdır", "Isparta", "İstanbul", "İzmir",
    "Kahramanmaraş", "Karabük", "Karaman", "Kars", "Kastamonu", "Kayseri", "Kilis", "Kırıkkale", "Kırklareli",
    "Kırşehir", "Kocaeli", "Konya", "Kütahya", "Malatya", "Manisa", "Mardin", "Mersin", "Muğla", "Muş", "Nevşehir",
    "Niğde", "Ordu", "Osmaniye", "Rize", "Sakarya", "Samsun", "Siirt", "Sinop", "Sivas", "Şanlıurfa", "Şırnak",
    "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Uşak", "Van", "Yalova", "Yozgat", "Zonguldak",
]

# every Turkish province is a valid place (suggestions + "in Turkey" matching), not just the big cities
_tr_aliases, _tr_cities = COUNTRIES["Turkey"]
_known = {c.lower() for c in _tr_cities}
COUNTRIES["Turkey"] = (_tr_aliases, _tr_cities + [p for p in PROVINCES if p.lower() not in _known])

SPECIAL = ["Remote", "Remote - Worldwide", "Remote - Europe", "Remote - US"]


def normalize(text: str) -> str:
    """Lowercase, fold Turkish dotted/dotless i, strip diacritics."""
    text = (text or "").replace("İ", "i").replace("I", "i").replace("ı", "i")
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch)).strip()


def _build_index():
    entries = []   # (insert_text, searchable_normalized_text, rank_base, original_order)
    for country, (aliases, cities) in COUNTRIES.items():
        names = [country] + aliases
        entries.append((country, [normalize(n) for n in names], 0, len(entries)))
        for city in cities:
            base = city.split(",")[0]
            entries.append((f"{city}, {country}",
                            [normalize(city)] + [normalize(n) for n in names], 1, len(entries)))
    return entries


_INDEX = _build_index()
_COUNTRY_ALIASES = {normalize(n): c for c, (al, _) in COUNTRIES.items() for n in [c] + al}


def canonical_location(text: str) -> str:
    """Map alias spellings to the canonical English form ("Türkiye" -> "Turkey")."""
    key = normalize(text)
    if key in _COUNTRY_ALIASES and len(key) > 2:
        return _COUNTRY_ALIASES[key]
    parts = [p.strip() for p in text.split(",")]
    if len(parts) > 1 and normalize(parts[-1]) in _COUNTRY_ALIASES:
        parts[-1] = _COUNTRY_ALIASES[normalize(parts[-1])]
        return ", ".join(parts)
    return text.strip()


def suggest(query: str, limit: int = 12) -> List[str]:
    q = normalize(query)
    if not q:
        return list(SPECIAL)
    scored = []
    for text, keys, base, order in _INDEX:
        best = None
        for i, key in enumerate(keys):
            # keys[0] is the city/country name itself; the rest are country aliases
            if key.startswith(q):
                score = 0 if i == 0 else 2
            elif any(word.startswith(q) for word in key.split()):
                score = 1 if i == 0 else 3
            elif i == 0 and len(q) >= 4 and q in key:
                score = 4
            else:
                continue
            best = score if best is None else min(best, score)
        if best is not None:
            scored.append((best, base, order, text))
    for special in SPECIAL:
        if q in normalize(special):
            scored.append((0, 0, -1, special))
    scored.sort(key=lambda t: (t[0], t[1], t[2]))
    seen, out = set(), []
    for *_, text in scored:
        if text not in seen:
            seen.add(text)
            out.append(text)
        if len(out) >= limit:
            break
    return out


def country_of(text: str):
    """Best-effort country for 'Istanbul', 'Istanbul, Türkiye', 'Turkey', 'London'... or None."""
    for part in reversed([p.strip() for p in (text or "").split(",") if p.strip()]):
        key = normalize(part)
        if key in _COUNTRY_ALIASES and len(key) > 2:
            return _COUNTRY_ALIASES[key]
        for country, (_aliases, cities) in COUNTRIES.items():
            if any(normalize(c.split(",")[0]) == key for c in cities):
                return country
    return None


def _country_terms(country: str) -> List[str]:
    aliases, _cities = COUNTRIES[country]
    return [normalize(n) for n in [country] + aliases if len(normalize(n)) > 2]


def place_terms(query_location: str) -> List[str]:
    """Normalized strings a job's location must contain to count as 'in' the requested place.

    "Istanbul"           -> ["istanbul"]                (city only)
    "Istanbul, Turkey"   -> ["istanbul"]                (the city decides; the country alone would match all of Turkey)
    "Turkey" / "Turkiye" -> country names + every listed Turkish city
    """
    parts = [p.strip() for p in (query_location or "").split(",") if p.strip()]
    cities, countries = [], []
    for part in parts:
        key = normalize(part)
        if key in _COUNTRY_ALIASES and len(key) > 2:
            countries.append(_COUNTRY_ALIASES[key])
        else:
            cities.append(key)
    if cities:
        return cities
    terms: List[str] = []
    for country in countries:
        terms += _country_terms(country)
        terms += [normalize(c.split(",")[0]) for c in COUNTRIES[country][1]]
    return list(dict.fromkeys(terms))


_US_STATE_SUFFIX = re.compile(r",\s*[A-Z]{2}$")


def place_matches(query_location: str, job_location_text: str) -> bool:
    """True if the job's location text is in the requested place (accent-insensitive)."""
    terms = place_terms(query_location)
    if not terms:
        return True
    text = normalize(job_location_text or "")
    if not text:
        return False
    wanted_country = country_of(query_location)
    # "Turkey, TX" / "London, KY": US towns that share a name with the requested place
    if wanted_country not in (None, "United States") and _US_STATE_SUFFIX.search(job_location_text or ""):
        return False
    return any(re.search(rf"(?<![a-z]){re.escape(t)}(?![a-z])", text) for t in terms)
