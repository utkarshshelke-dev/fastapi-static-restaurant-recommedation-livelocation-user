from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from app.websocket_manager import manager
from app.restaurant_service import get_restaurant_recommendations
from app.geo_utils import distance_meters
import json
import time

app = FastAPI()

MIN_DISTANCE_METERS = 150
MIN_SECONDS_BETWEEN_QUERIES = 20


@app.websocket("/ws/location")
async def location_ws(websocket: WebSocket):
    await manager.connect(websocket)
    await manager.send(websocket, {"status": "connected"})

    last_location = None
    last_query_time = None

    try:
        while True:
            message = await websocket.receive()

            text = message.get("text")
            if not text:
                continue

            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                await manager.send(websocket, {"error": "Invalid JSON"})
                continue

            lat = data.get("latitude")
            lng = data.get("longitude")

            if lat is None or lng is None:
                await manager.send(websocket, {
                    "error": "latitude and longitude required"
                })
                continue

            now = time.time()

            # First location
            if last_location is None:
                radius = 1000
            else:
                moved = distance_meters(
                    last_location["lat"],
                    last_location["lng"],
                    lat,
                    lng
                )

                if moved < MIN_DISTANCE_METERS:
                    continue

                if last_query_time and (now - last_query_time) < MIN_SECONDS_BETWEEN_QUERIES:
                    continue

                speed = moved / max(now - last_query_time, 1)

                if speed < 1.5:
                    radius = 800
                elif speed < 6:
                    radius = 1500
                else:
                    radius = 2500

            try:
                restaurants = await get_restaurant_recommendations(lat, lng, radius)
            except Exception:
                await manager.send(websocket, {
                    "warning": "Restaurant service temporarily unavailable"
                })
                continue

            await manager.send(websocket, {
                "latitude": lat,
                "longitude": lng,
                "radius_used": radius,
                "count": len(restaurants),
                "recommendations": restaurants
            })

            last_location = {"lat": lat, "lng": lng}
            last_query_time = now

    except WebSocketDisconnect:
        manager.disconnect(websocket)
