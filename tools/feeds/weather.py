"""Chelmsford forecast for edition.weather, from Open-Meteo (free, no key; the same source the front page's live
weather box uses). Run hourly by the feed collector, written to the feed-data branch as weather.json; tools/publish.py
copies it into edition.weather when the edition's copy is older. Added 7 Dec 2026 (owner: the audio bulletin had lost
its weather because edition.weather had not been refreshed since 30 Nov)."""
import json, sys, urllib.request
from datetime import datetime, timezone
U = ("https://api.open-meteo.com/v1/forecast?latitude=51.7356&longitude=0.4685"
     "&current=temperature_2m,apparent_temperature,weather_code,wind_gusts_10m,wind_direction_10m,precipitation_probability,is_day"
     "&daily=temperature_2m_max,temperature_2m_min,weather_code,precipitation_probability_max,wind_gusts_10m_max,wind_speed_10m_max"
     "&hourly=temperature_2m,weather_code"
     "&timezone=Europe%2FLondon&wind_speed_unit=mph&forecast_days=7")
CODES = {0: ("Clear", "sun"), 1: ("Mostly sunny", "sun"), 2: ("Partly cloudy", "cloudsun"), 3: ("Overcast", "cloud"),
         45: ("Fog", "fog"), 48: ("Fog", "fog"), 51: ("Drizzle", "rain"), 53: ("Drizzle", "rain"), 55: ("Drizzle", "rain"),
         56: ("Freezing drizzle", "rain"), 57: ("Freezing drizzle", "rain"), 61: ("Light rain", "rain"), 63: ("Rain", "rain"),
         65: ("Heavy rain", "rain"), 66: ("Freezing rain", "rain"), 67: ("Freezing rain", "rain"), 71: ("Light snow", "snow"),
         73: ("Snow", "snow"), 75: ("Heavy snow", "snow"), 77: ("Snow grains", "snow"), 80: ("Showers", "rain"),
         81: ("Showers", "rain"), 82: ("Heavy showers", "rain"), 85: ("Snow showers", "snow"), 86: ("Snow showers", "snow"),
         95: ("Thunderstorms", "storm"), 96: ("Thunderstorms", "storm"), 99: ("Thunderstorms", "storm")}
NIGHT = {"Mostly sunny": "Mostly clear", "Sunny": "Clear"}
DIRS = ["north", "north-north-east", "north-east", "east-north-east", "east", "east-south-east", "south-east", "south-south-east",
        "south", "south-south-west", "south-west", "west-south-west", "west", "west-north-west", "north-west", "north-north-west"]
def main(out):
    req = urllib.request.Request(U, headers={"User-Agent": "TheSeax/1.0 (+https://theseax.com)"})
    j = json.load(urllib.request.urlopen(req, timeout=20))
    c, d = j["current"], j["daily"]
    desc, icon = CODES.get(c["weather_code"], ("Cloudy", "cloud"))
    # owner, 24 Dec 2026 ("Weather looks wrong - says mostly sunny and it's 0205"): after dark it is "clear", never "sunny"
    if str(c.get("is_day")) == "0":
        desc = NIGHT.get(desc, desc)
    w = {"place": "Chelmsford", "source": "Open-Meteo", "url": "https://open-meteo.com/",
         "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "now": {"temp": round(c["temperature_2m"]), "feels": round(c["apparent_temperature"]), "desc": desc, "icon": icon,
                 "wind": f"Gusts to {round(c['wind_gusts_10m'])}mph from the {DIRS[round(c['wind_direction_10m'] / 22.5) % 16]}",
                 "rain": f"{c.get('precipitation_probability') or 0}%" if (c.get("precipitation_probability") or 0) >= 5 else "<5%"},
         "days": []}
    for i, day in enumerate(d["time"]):
        ds, ic = CODES.get(d["weather_code"][i], ("Cloudy", "cloud"))
        w["days"].append({"date": day, "hi": round(d["temperature_2m_max"][i]), "lo": round(d["temperature_2m_min"][i]), "desc": ds,
                          "icon": ic, "rain": d["precipitation_probability_max"][i] or 0, "gust": round(d["wind_gusts_10m_max"][i]),
                          "wind": round(d["wind_speed_10m_max"][i])})
    # tonight (owner, 12 Dec 2026: the strip showed the day's minimum, which was the frosty early morning, as "Tonight"):
    # the lowest hourly temperature from 6pm today (or now, if later) to 8am tomorrow, with the most common weather then
    h = j.get("hourly") or {}
    hrs = list(zip(h.get("time", []), h.get("temperature_2m", []), h.get("weather_code", [])))
    if hrs and d["time"]:
        today = d["time"][0]
        tmrw = d["time"][1] if len(d["time"]) > 1 else today
        nowloc = (c.get("time") or "")[:13]
        start = max(f"{today}T18", nowloc)
        night = [x for x in hrs if start <= x[0][:13] <= f"{tmrw}T08" and x[1] is not None]
        if night:
            codes = [x[2] for x in night]
            ds, ic = CODES.get(max(set(codes), key=codes.count), ("Cloudy", "cloud"))
            ds = NIGHT.get(ds, ds)
            w["tonight"] = {"lo": round(min(x[1] for x in night)), "desc": ds, "icon": ic, "until": f"{tmrw}T08:00"}
    json.dump(w, open(out, "w"), ensure_ascii=False, indent=1)
    print("weather", w["updatedAt"], w["days"][0])
if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "weather.json")
