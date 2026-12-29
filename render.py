#!/usr/bin/env python3
"""Render a grayscale weather dashboard PNG for an e-ink Kindle (758x1024).

Fetches from Open-Meteo (free, no API key) and draws the image with Pillow.
Edit the CONFIG block for your location. Output: output/dash.png (+ index.html).
"""
import os
import datetime as dt
from zoneinfo import ZoneInfo

import requests
from PIL import Image, ImageDraw, ImageFont

# ----------------------------- CONFIG -----------------------------
# Change these to your location. Find lat/lon at https://open-meteo.com
CITY = os.environ.get("CITY", "Casanova Lerrone")
LAT = float(os.environ.get("LAT", "44.03213"))
LON = float(os.environ.get("LON", "8.04715"))
TIMEZONE = os.environ.get("TIMEZONE", "Europe/Rome")
TEMP_UNIT = os.environ.get("TEMP_UNIT", "celsius")      # celsius | fahrenheit
WIND_UNIT = os.environ.get("WIND_UNIT", "kmh")          # kmh | mph | ms
# ------------------------------------------------------------------

W, H = 758, 1024          # Kindle Paperwhite 1 native resolution (portrait)
MARGIN = 36
BLACK, DGRAY, GRAY, LGRAY, WHITE = 0, 70, 130, 200, 255

DEG = "\u00b0"
TU = "F" if TEMP_UNIT == "fahrenheit" else "C"
WU = {"kmh": "km/h", "mph": "mph", "ms": "m/s"}[WIND_UNIT]

# WMO weather code -> (label, icon-key)
WMO = {
    0: ("Clear", "clear"), 1: ("Mainly clear", "mostly_clear"),
    2: ("Partly cloudy", "partly"), 3: ("Overcast", "cloudy"),
    45: ("Fog", "fog"), 48: ("Rime fog", "fog"),
    51: ("Light drizzle", "drizzle"), 53: ("Drizzle", "drizzle"), 55: ("Dense drizzle", "drizzle"),
    56: ("Freezing drizzle", "sleet"), 57: ("Freezing drizzle", "sleet"),
    61: ("Light rain", "rain"), 63: ("Rain", "rain"), 65: ("Heavy rain", "rain"),
    66: ("Freezing rain", "sleet"), 67: ("Freezing rain", "sleet"),
    71: ("Light snow", "snow"), 73: ("Snow", "snow"), 75: ("Heavy snow", "snow"),
    77: ("Snow grains", "snow"),
    80: ("Rain showers", "rain"), 81: ("Rain showers", "rain"), 82: ("Heavy showers", "rain"),
    85: ("Snow showers", "snow"), 86: ("Snow showers", "snow"),
    95: ("Thunderstorm", "storm"), 96: ("Thunderstorm", "storm"), 99: ("Thunderstorm", "storm"),
}


def wmo(code):
    return WMO.get(int(code), ("\u2014", "cloudy"))


_HERE = os.path.dirname(os.path.abspath(__file__))


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    paths = [
        os.path.join(_HERE, "fonts", name),                      # bundled (deterministic)
        "/usr/share/fonts/truetype/dejavu/" + name,              # Linux / GitHub runner
        "C:/Windows/Fonts/" + ("arialbd.ttf" if bold else "arial.ttf"),
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def fetch():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT, "longitude": LON, "timezone": TIMEZONE,
        "temperature_unit": TEMP_UNIT, "wind_speed_unit": WIND_UNIT,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
                   "is_day,precipitation,weather_code,wind_speed_10m",
        "hourly": "temperature_2m,precipitation_probability,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,"
                 "precipitation_probability_max,sunrise,sunset",
        "forecast_days": 6,
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


# ------------------------- icon drawing ---------------------------
def _sun(d, cx, cy, r, col=BLACK):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=max(2, r // 8))
    import math
    for a in range(0, 360, 45):
        rad = math.radians(a)
        x1, y1 = cx + math.cos(rad) * (r + 5), cy + math.sin(rad) * (r + 5)
        x2, y2 = cx + math.cos(rad) * (r + 16), cy + math.sin(rad) * (r + 16)
        d.line([x1, y1, x2, y2], fill=col, width=max(2, r // 9))


def _cloud(d, cx, cy, r, col=BLACK, fill=WHITE):
    w = r * 2.6
    d.ellipse([cx - w * 0.5, cy - r * 0.6, cx - w * 0.5 + r * 1.2, cy + r * 0.6], outline=col, fill=fill, width=3)
    d.ellipse([cx - r * 0.6, cy - r, cx + r * 0.7, cy + r * 0.5], outline=col, fill=fill, width=3)
    d.ellipse([cx + w * 0.5 - r * 1.2, cy - r * 0.6, cx + w * 0.5, cy + r * 0.6], outline=col, fill=fill, width=3)
    d.rectangle([cx - w * 0.5 + r * 0.3, cy, cx + w * 0.5 - r * 0.3, cy + r * 0.6], outline=fill, fill=fill)
    d.line([cx - w * 0.5 + r * 0.3, cy + r * 0.6, cx + w * 0.5 - r * 0.3, cy + r * 0.6], fill=col, width=3)


def draw_icon(d, key, cx, cy, s):
    """Draw weather icon centered at (cx, cy); s ~ overall radius."""
    if key in ("clear",):
        _sun(d, cx, cy, int(s * 0.6))
    elif key in ("mostly_clear", "partly"):
        _sun(d, cx - s * 0.35, cy - s * 0.35, int(s * 0.42))
        _cloud(d, cx + s * 0.15, cy + s * 0.2, int(s * 0.5))
    elif key in ("cloudy", "fog"):
        _cloud(d, cx, cy, int(s * 0.6))
        if key == "fog":
            for i in range(3):
                yy = cy + s * 0.55 + i * 10
                d.line([cx - s * 0.6, yy, cx + s * 0.6, yy], fill=GRAY, width=3)
    elif key in ("drizzle", "rain", "storm", "sleet"):
        _cloud(d, cx, cy - s * 0.2, int(s * 0.55))
        for i, dx in enumerate((-s * 0.35, 0, s * 0.35)):
            x = cx + dx
            y0 = cy + s * 0.45
            d.line([x, y0, x - 6, y0 + s * 0.35], fill=BLACK, width=3)
        if key == "storm":
            d.polygon([cx - 6, cy + s * 0.45, cx + 10, cy + s * 0.45,
                       cx, cy + s * 0.75, cx + 12, cy + s * 0.75,
                       cx - 8, cy + s * 1.15, cx - 2, cy + s * 0.82,
                       cx - 14, cy + s * 0.82], fill=BLACK)
    elif key == "snow":
        _cloud(d, cx, cy - s * 0.2, int(s * 0.55))
        for dx in (-s * 0.35, 0, s * 0.35):
            x = cx + dx
            y = cy + s * 0.6
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=BLACK)
    else:
        _cloud(d, cx, cy, int(s * 0.6))


# ----------------------------- layout -----------------------------
def ctext(d, xy, text, fnt, fill=BLACK, anchor="la"):
    d.text(xy, text, font=fnt, fill=fill, anchor=anchor)


def main():
    data = fetch()
    tz = ZoneInfo(TIMEZONE)
    now = dt.datetime.now(tz)

    cur = data["current"]
    daily = data["daily"]
    hourly = data["hourly"]

    img = Image.new("L", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    # ---- Header ----
    upd = "Updated " + now.strftime("%a %d %b  %H:%M")
    upd_f = font(20)
    upd_w = d.textlength(upd, font=upd_f)
    city_maxw = (W - MARGIN) - upd_w - 28 - MARGIN
    sz = 44
    cf = font(sz, True)
    while sz > 22 and d.textlength(CITY, font=cf) > city_maxw:
        sz -= 2
        cf = font(sz, True)
    ctext(d, (MARGIN, MARGIN + (44 - sz) // 2), CITY, cf)
    ctext(d, (W - MARGIN, MARGIN + 10), upd, upd_f, fill=DGRAY, anchor="ra")
    d.line([MARGIN, MARGIN + 66, W - MARGIN, MARGIN + 66], fill=LGRAY, width=2)

    # ---- Current conditions ----
    label, ikey = wmo(cur["weather_code"])
    cy = 200
    draw_icon(d, ikey, MARGIN + 110, cy, 95)
    temp = round(cur["temperature_2m"])
    ctext(d, (300, cy - 70), "%d%s" % (temp, DEG), font(150, True))
    ctext(d, (305, cy + 70), label, font(34))
    ctext(d, (305, cy + 112),
          "Feels %d%s   Humidity %d%%" % (round(cur["apparent_temperature"]), DEG,
                                          round(cur["relative_humidity_2m"])),
          font(22), fill=DGRAY)
    ctext(d, (305, cy + 146),
          "Wind %d %s   Precip %.1f mm" % (round(cur["wind_speed_10m"]), WU, cur["precipitation"]),
          font(22), fill=DGRAY)

    # ---- Today summary ----
    ty = 376
    d.line([MARGIN, ty, W - MARGIN, ty], fill=LGRAY, width=2)
    hi, lo = round(daily["temperature_2m_max"][0]), round(daily["temperature_2m_min"][0])
    pop = daily["precipitation_probability_max"][0]
    sr = daily["sunrise"][0][11:16]
    ss = daily["sunset"][0][11:16]
    ctext(d, (MARGIN, ty + 16),
          "Today  H %d%s   L %d%s   Rain %s%%" % (hi, DEG, lo, DEG, pop if pop is not None else 0),
          font(26, True))
    ctext(d, (W - MARGIN, ty + 20), "\u2191 %s   \u2193 %s" % (sr, ss),
          font(24), fill=DGRAY, anchor="ra")

    # ---- Hourly strip (next 12h) ----
    hy = 470
    ctext(d, (MARGIN, hy), "NEXT HOURS", font(20, True), fill=GRAY)
    # find current hour index
    times = hourly["time"]
    start = 0
    nowkey = now.strftime("%Y-%m-%dT%H:00")
    for i, t in enumerate(times):
        if t >= nowkey:
            start = i
            break
    cols = 6
    step = 2  # every 2 hours
    colw = (W - 2 * MARGIN) / cols
    for c in range(cols):
        i = start + c * step
        if i >= len(times):
            break
        x = MARGIN + colw * c + colw / 2
        hh = times[i][11:16]
        ctext(d, (x, hy + 40), hh, font(22), fill=DGRAY, anchor="ma")
        _, hk = wmo(hourly["weather_code"][i])
        draw_icon(d, hk, x, hy + 92, 26)
        ctext(d, (x, hy + 128), "%d%s" % (round(hourly["temperature_2m"][i]), DEG),
              font(24, True), anchor="ma")
        pp = hourly["precipitation_probability"][i]
        if pp:
            ctext(d, (x, hy + 158), "%d%%" % pp, font(18), fill=GRAY, anchor="ma")

    # ---- Daily strip (next 5 days) ----
    dyt = 672
    d.line([MARGIN, dyt, W - MARGIN, dyt], fill=LGRAY, width=2)
    ctext(d, (MARGIN, dyt + 14), "5-DAY FORECAST", font(20, True), fill=GRAY)
    rowy = dyt + 54
    rowh = 52
    for day in range(1, 6):
        if day >= len(daily["time"]):
            break
        y = rowy + (day - 1) * rowh
        date = dt.date.fromisoformat(daily["time"][day])
        ctext(d, (MARGIN + 6, y), date.strftime("%a"), font(28, True))
        ctext(d, (MARGIN + 110, y + 2), date.strftime("%d %b"), font(22), fill=DGRAY)
        _, dk = wmo(daily["weather_code"][day])
        draw_icon(d, dk, 360, y + 18, 22)
        dp = daily["precipitation_probability_max"][day]
        if dp:
            ctext(d, (410, y + 4), "%d%%" % dp, font(20), fill=GRAY)
        dh = round(daily["temperature_2m_max"][day])
        dl = round(daily["temperature_2m_min"][day])
        ctext(d, (W - MARGIN, y), "%d%s" % (dh, DEG), font(30, True), anchor="ra")
        ctext(d, (W - MARGIN - 70, y + 4), "%d%s" % (dl, DEG), font(26), fill=GRAY, anchor="ra")
        d.line([MARGIN, y + rowh - 10, W - MARGIN, y + rowh - 10], fill=240, width=1)

    # ---- Footer ----
    ctext(d, (MARGIN, H - 26), "Data: Open-Meteo", font(18), fill=GRAY)
    ctext(d, (W - MARGIN, H - 26), now.strftime("%Y-%m-%d %H:%M %Z"),
          font(18), fill=GRAY, anchor="ra")

    os.makedirs("output", exist_ok=True)
    img.save("output/dash.png")
    # cache-busting copy name is handled by the Kindle (adds ?t=)
    with open("output/index.html", "w") as f:
        f.write(
            "<!doctype html><meta name=viewport content='width=device-width'>"
            "<title>%s weather</title>"
            "<body style='margin:0;background:#444;text-align:center'>"
            "<img src='dash.png?x=%s' style='max-width:100%%;height:auto'>"
            "</body>" % (CITY, now.strftime("%H%M"))
        )
    print("Wrote output/dash.png  (%s, %d%sC)" % (label, temp, DEG))


if __name__ == "__main__":
    main()
