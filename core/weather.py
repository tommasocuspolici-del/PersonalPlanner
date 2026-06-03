"""
Meteo via OpenWeatherMap API (gratuita, fino a 1000 call/giorno).
Cache da 30 minuti per evitare di sprecare le chiamate.
"""
import threading
import time
from datetime import datetime
from core.database import setting_get, setting_set

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

BASE_URL   = "https://api.openweathermap.org/data/2.5/weather"
CACHE_MINS = 30

WEATHER_ICONS = {
    "01": "☀️", "02": "⛅", "03": "🌥️", "04": "☁️",
    "09": "🌧️", "10": "🌦️", "11": "⛈️", "13": "❄️",
    "50": "🌫️",
}


def _icon(code: str) -> str:
    return WEATHER_ICONS.get(code[:2], "🌤")


def get_weather(on_result=None):
    """
    Recupera meteo in background.
    Chiama on_result(data: dict | None) quando pronto.
    data = {"temp": "22°C", "desc": "Sereno", "icon": "☀️", "city": "Milano"}
    """
    def _run():
        # Controlla cache
        cached_time = setting_get("weather_cache_time", "")
        cached_data = setting_get("weather_cache_data", "")
        if cached_time and cached_data:
            try:
                ts = datetime.strptime(cached_time, "%Y-%m-%d %H:%M")
                diff = (datetime.now() - ts).total_seconds() / 60
                if diff < CACHE_MINS:
                    import json
                    if on_result:
                        on_result(json.loads(cached_data))
                    return
            except Exception:
                pass

        api_key = setting_get("weather_api_key", "")
        city    = setting_get("weather_city", "")
        if not api_key or not city:
            if on_result: on_result(None)
            return

        if not REQUESTS_AVAILABLE:
            if on_result: on_result(None)
            return

        try:
            resp = requests.get(
                BASE_URL,
                params={"q": city, "appid": api_key,
                        "units": "metric", "lang": "it"},
                timeout=5)
            if resp.status_code != 200:
                if on_result: on_result(None)
                return

            j    = resp.json()
            data = {
                "temp":  f"{j['main']['temp']:.0f}°C",
                "feels": f"{j['main']['feels_like']:.0f}°C",
                "desc":  j["weather"][0]["description"].capitalize(),
                "icon":  _icon(j["weather"][0]["icon"]),
                "city":  j["name"],
                "humidity": f"{j['main']['humidity']}%",
            }
            import json
            setting_set("weather_cache_data", json.dumps(data))
            setting_set("weather_cache_time",
                        datetime.now().strftime("%Y-%m-%d %H:%M"))
            if on_result: on_result(data)
        except Exception:
            if on_result: on_result(None)

    threading.Thread(target=_run, daemon=True).start()
