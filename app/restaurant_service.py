import httpx
import time

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
]

CACHE = {}
CACHE_TTL = 60  # seconds


async def get_restaurant_recommendations(lat: float, lng: float, radius: int):
    key = (round(lat, 3), round(lng, 3), radius)

    # Serve from cache
    if key in CACHE:
        ts, data = CACHE[key]
        if time.time() - ts < CACHE_TTL:
            return data

    query = f"""
    [out:json][timeout:20];
    node["amenity"="restaurant"]
    (around:{radius},{lat},{lng});
    out;
    """

    data = None

    for url in OVERPASS_URLS:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(url, data=query)
                resp.raise_for_status()
                data = resp.json()
                break
        except Exception:
            continue

    if not data:
        return []  # ✅ NEVER crash websocket

    restaurants = []

    for el in data.get("elements", []):
        tags = el.get("tags", {})
        name = tags.get("name")
        if not name:
            continue

        restaurants.append({
            "name": name,
            "latitude": el["lat"],
            "longitude": el["lon"],
            "cuisine": tags.get("cuisine")
        })

    result = restaurants[:5]
    CACHE[key] = (time.time(), result)
    return result
