"""Nearest hospital and police station from OpenStreetMap (no API key needed).
Coordinates are rounded to 3 decimals (about 100 m) before leaving the server.
Tries several public Overpass servers, then falls back to Nominatim (also OSM data).
If everything fails it returns None and keeps the reason in last_error."""
import math
import threading
import time

import requests

SERVERS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.openstreetmap.fr/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
KINDS = {"hospital": '["amenity"="hospital"]', "police": '["amenity"="police"]',
         "fire_station": '["amenity"="fire_station"]'}
RADII = (8000, 30000)          
CACHE_OK_SECONDS = 3600
CACHE_FAIL_SECONDS = 60
HEADERS = {"User-Agent": "MueenStudentDemo/1.0 (student competition project)"}
_cache = {}
_lock = threading.Lock()
_nom_lock = threading.Lock()
_nom_last = 0.0
last_error = ""               


def _km(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = (math.sin((lat2 - lat1) * p / 2) ** 2
         + math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(a))


def _one_overpass(url, query):
    r = requests.post(url, data={"data": query}, timeout=8, headers=HEADERS)
    r.raise_for_status()
    j = r.json()
    remark = (j.get("remark") or "").lower()
    if "runtime error" in remark or "timed out" in remark:
        raise RuntimeError("overpass remark: " + remark[:60])
    return j.get("elements", [])


def _fetch(lat, lon, kind, radius):
    """Returns a list of elements. Asks all Overpass servers at once and takes the first good
    answer. Raises RuntimeError if every server failed."""
    global last_error
    from concurrent.futures import ThreadPoolExecutor, as_completed
    query = (f"[out:json][timeout:7];nwr{KINDS[kind]}"
             f"(around:{radius},{lat},{lon});out center tags 40;")
    errors = []
    pool = ThreadPoolExecutor(max_workers=max(1, len(SERVERS)))
    futures = {pool.submit(_one_overpass, url, query): url for url in SERVERS}
    try:
        for fut in as_completed(futures, timeout=9):
            try:
                return fut.result()
            except Exception as e:
                errors.append(futures[fut].split("/")[2] + ": " + type(e).__name__ + " " + str(e)[:80])
    except Exception as e:
        errors.append("overall: " + type(e).__name__)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    last_error = " | ".join(errors) or "no answer"
    raise RuntimeError(last_error)

EXCLUDE = ("الدفاع المدني", "civil defense", "civil defence", "مركز صحي",
           "health center", "health centre", "clinic", "عيادة",
           "check point", "checkpoint", "traffic", "سير", "حاجز", "نقطة تفتيش",
           "مركز طبي", "medical center", "medical centre")

def _pick(elements, lat, lon, kind=None):
    best = None
    for e in elements:
        elat = e.get("lat", (e.get("center") or {}).get("lat"))
        elon = e.get("lon", (e.get("center") or {}).get("lon"))
        if elat is None or elon is None:
            continue
        tags = e.get("tags") or {}
        name = tags.get("name:ar") or tags.get("name") or tags.get("name:en")
        if not name:
            continue
        if kind != "fire_station" and any(w in name.lower() for w in EXCLUDE):
            continue
        d = _km(lat, lon, elat, elon)
        if best is None or d < best["distance_km"]:
            best = {"name": name, "distance_km": round(d, 1), "lat": elat, "lon": elon,
                    "source": "OpenStreetMap"}
    return best


def _nominatim(lat, lon, kind):
    """Fallback: Nominatim structured search inside a box around the point."""
    global _nom_last
    for d in (0.1, 0.3):
        with _nom_lock:
            wait = 1.1 - (time.time() - _nom_last)
            if wait > 0:
                time.sleep(wait)
            r = requests.get(NOMINATIM_URL, headers=HEADERS, timeout=10, params={
                "amenity": kind, "format": "jsonv2", "limit": 20, "bounded": 1,
                "viewbox": f"{lon - d},{lat + d},{lon + d},{lat - d}",
                "accept-language": "ar,en"})
            _nom_last = time.time()
        r.raise_for_status()
        elements = [{"lat": float(i["lat"]), "lon": float(i["lon"]),
                     "tags": {"name": i.get("name") or i["display_name"].split(",")[0]}}
                    for i in r.json() if i.get("lat") and i.get("lon")]
        best = _pick(elements, lat, lon, kind)
        if best:
            return best
    return None


def nearest(lat, lon, kind):
    global last_error
    lat, lon = round(float(lat), 3), round(float(lon), 3)
    key = (lat, lon, kind)
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
    result = None
    try:
        for radius in RADII:
            result = _pick(_fetch(lat, lon, kind, radius), lat, lon, kind)
            if result:
                break
    except Exception:
        try:
            result = _nominatim(lat, lon, kind)
        except Exception as e:
            last_error += " | nominatim: " + type(e).__name__ + " " + str(e)[:80]
            result = None
    ttl = CACHE_OK_SECONDS if result else CACHE_FAIL_SECONDS
    with _lock:
        _cache[key] = (now + ttl, result)
    return result


def nearby(lat, lon):
    return {"hospital": nearest(lat, lon, "hospital"), "police": nearest(lat, lon, "police"),
            "fire_station": nearest(lat, lon, "fire_station")}

# وحدات أمنية متخصصة لا تُعدّ أقرب مركز شرطة
EXCLUDE = tuple(EXCLUDE) + ("تهريب", "مخدرات", "حدود", "جمارك", "سجن", "إصلاح", "اصلاح",
                            "smuggl", "narcotic", "border", "customs", "prison")

EXCLUDE = tuple(EXCLUDE) + ("pharmacy", "صيدلية", "صيدليه")

EXCLUDE = tuple(EXCLUDE) + ("مخابرات", "intelligence", "mukhabarat", "tourism", "tourist", "سياح")

EXCLUDE = tuple(EXCLUDE) + ("academy", "أكاديمية", "اكاديمية", "akademi")

EXCLUDE = tuple(EXCLUDE) + ("academy", "أكاديمية", "اكاديمية", "akademi")
