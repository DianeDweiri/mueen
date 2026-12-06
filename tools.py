import math
import requests
from database import get_connection


def distance_m(lat1, lon1, lat2, lon2):
    """Distance in meters between two points (haversine formula)."""
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def duplicates_check(report_id, radius_m=200, window_minutes=30):
    conn = get_connection()
    me = conn.execute(
        "SELECT * FROM reports WHERE id = ?", (report_id,)
    ).fetchone()
    if me is None:
        conn.close()
        return {"error": "report not found"}

    rows = conn.execute(
        """
        SELECT id, category, latitude, longitude, status
        FROM reports
        WHERE id != ?
          AND status != 'closed'
          AND created_at >= datetime(?, ?)
        """,
        (report_id, me["created_at"], f"-{window_minutes} minutes"),
    ).fetchall()
    conn.close()

    candidates = []
    for r in rows:
        d = distance_m(me["latitude"], me["longitude"], r["latitude"], r["longitude"])
        if d <= radius_m:
            candidates.append(
                {"id": r["id"], "distance_m": round(d), "category": r["category"]}
            )

    return {
        "report_id": report_id,
        "count": len(candidates),
        "candidates": candidates,
        "suggested_min_severity": "عالية" if len(candidates) >= 2 else None,
        "merge_requires_operator": True,
    }


NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
NOMINATIM_SEARCH = "https://nominatim.openstreetmap.org/search"

_rev_cache = {}


def reverse_geocode(lat, lon):
    key = (round(lat, 4), round(lon, 4))
    if key in _rev_cache:
        return _rev_cache[key]
    try:
        resp = requests.get(
            NOMINATIM_URL,
            params={"format": "json", "lat": lat, "lon": lon, "accept-language": "ar"},
            headers={"User-Agent": "mueen-competition-demo"},
            timeout=5,
        )
        resp.raise_for_status()
        result = resp.json().get("display_name")
    except (requests.RequestException, ValueError):
        return None
    if result:
        _rev_cache[key] = result
    return result


def search_place(query):
    try:
        resp = requests.get(
            NOMINATIM_SEARCH,
            params={"format": "json", "q": query, "limit": 3,
                    "accept-language": "ar", "countrycodes": "jo"},
            headers={"User-Agent": "mueen-competition-demo"},
            timeout=5,
        )
        resp.raise_for_status()
        return [
            {"name": x["display_name"], "lat": float(x["lat"]), "lon": float(x["lon"])}
            for x in resp.json()
        ]
    except (requests.RequestException, ValueError, KeyError):
        return []


def facility_nearest_find(latitude, longitude, agency=None):
    address = reverse_geocode(latitude, longitude)

    conn = get_connection()
    if agency:
        rows = conn.execute(
            "SELECT * FROM facilities WHERE agency = ?", (agency,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM facilities").fetchall()
    conn.close()

    best = None
    best_d = None
    for r in rows:
        d = distance_m(latitude, longitude, r["latitude"], r["longitude"])
        if best_d is None or d < best_d:
            best_d = d
            best = {"name": r["name"], "agency": r["agency"], "distance_m": round(d)}

    return {
        "address": address,
        "address_found": address is not None,
        "nearest_facility": best,
        "facility_data": "simulated",
    }