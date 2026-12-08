import requests

from tools import distance_m

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
AMENITY = {"police": "police", "hospital": "hospital"}
RADII_M = (5000, 20000)
HEADERS = {"User-Agent": "mueen-competition-demo"}


def nearby(lat, lon, kind, radius_m):
    amenity = AMENITY.get(kind)
    if amenity is None:
        return []
    query = (
        "[out:json][timeout:10];("
        f'node["amenity"="{amenity}"](around:{radius_m},{lat},{lon});'
        f'way["amenity"="{amenity}"](around:{radius_m},{lat},{lon});'
        ");out center 40;"
    )
    for url in OVERPASS_URLS:
        try:
            resp = requests.post(url, data={"data": query}, headers=HEADERS, timeout=8)
            resp.raise_for_status()
            elements = resp.json().get("elements", [])
        except (requests.RequestException, ValueError):
            continue
        places = []
        for el in elements:
            tags = el.get("tags") or {}
            point = el if "lat" in el else el.get("center")
            if not point:
                continue
            name = tags.get("name:ar") or tags.get("name") or tags.get("name:en")
            if not name:
                name = "مستشفى (بلا اسم في الخريطة)" if kind == "hospital" else "مركز أمني (بلا اسم في الخريطة)"
            d = distance_m(lat, lon, point["lat"], point["lon"])
            places.append({"name": name, "distance_km": round(d / 1000, 2), "lat": point["lat"], "lon": point["lon"]})
        return places
    return None


def nearest(lat, lon, kind):
    for radius in RADII_M:
        found = nearby(lat, lon, kind, radius)
        if found is None:
            return None
        if found:
            return min(found, key=lambda p: p["distance_km"])
    return None