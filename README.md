# Kindle Weather Display

Renders a grayscale weather dashboard (758×1024, for a Kindle Paperwhite 1) in the
cloud with GitHub Actions and publishes it to GitHub Pages. A jailbroken Kindle then
downloads the image on a schedule and shows it full-screen.

No server to run at home. No API key (uses [Open-Meteo](https://open-meteo.com)).

![example](output/dash.png)

## What's here

| File | Purpose |
| --- | --- |
| `render.py` | Fetches weather and draws `output/dash.png` |
| `requirements.txt` | Python deps (Pillow, requests) |
| `fonts/` | Bundled DejaVu fonts so output is identical everywhere |
| `.github/workflows/weather.yml` | Runs every 30 min, renders, deploys to Pages |

## Set your location

Edit the CONFIG block at the top of `render.py`:

```python
CITY = "Torino"
LAT = 45.0703
LON = 7.6869
TIMEZONE = "Europe/Rome"
TEMP_UNIT = "celsius"   # or "fahrenheit"
WIND_UNIT = "kmh"       # or "mph" / "ms"
```

Find your lat/lon at <https://open-meteo.com> (search your city, read it from the URL).

## Publish it (one-time)

1. Create a new **public** GitHub repo (public = free Pages + Actions).
2. Upload every file here **except** the `output/` folder (it's generated).
   Keep the folder structure — especially `.github/workflows/weather.yml` and `fonts/`.
3. In the repo: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
4. Go to the **Actions** tab, open **"Render weather"**, click **Run workflow** to
   generate the first image. (After that it runs itself every 30 minutes.)
5. Your image is now live at:
   **`https://<your-username>.github.io/<repo-name>/dash.png`**
   Open it in a browser to check it.

Notes:
- GitHub pauses scheduled workflows after 60 days of no repo activity; push any commit
  (or click *Run workflow*) to resume.
- Times in the image use your `TIMEZONE`; the cron schedule is in UTC.

## Kindle side (`kindle/` folder)

For a **jailbroken, permanently plugged-in** Paperwhite. No KUAL or KOReader needed.

| File | Purpose |
| --- | --- |
| `xh` | HTTPS client (ARM); the stock `curl` can't do modern TLS |
| `config.sh` | Set your `DASH_URL` and refresh interval here |
| `run.sh` | Stops the UI, then loops: fetch image → show with `eips` → sleep |
| `emergency.sh` | Autostart hook (hotfix runs `/mnt/us/emergency.sh` at boot) |

Install (over USB):
1. Set `DASH_URL` in `config.sh` to your published `…/dash.png` URL.
2. Copy the `kindle/` folder to the Kindle as **`/mnt/us/weather/`**.
3. Copy `kindle/emergency.sh` to the Kindle root as **`/mnt/us/emergency.sh`**.
4. Eject, make sure **Wi-Fi is on and joined** to your network (Airplane Mode off),
   and **restart** the Kindle. It should come up showing the weather.

To undo (return to a normal Kindle): delete `/mnt/us/emergency.sh` over USB and restart.

Note: the exact autostart hook and a few display/Wi-Fi commands vary by model and may
need one round of live testing on this 2012 device.
