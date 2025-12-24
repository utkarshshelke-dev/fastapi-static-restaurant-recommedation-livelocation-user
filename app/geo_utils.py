import math

def distance_meters(lat1, lon1, lat2, lon2):
    R = 6371000  # meters

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2 +
        math.cos(math.radians(lat1)) *
        math.cos(math.radians(lat2)) *
        math.sin(dlon / 2) ** 2
    )

    return R * 2 * math.asin(math.sqrt(a))
