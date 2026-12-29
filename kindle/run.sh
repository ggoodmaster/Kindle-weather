#!/bin/sh
# Kindle weather display loop (for a permanently plugged-in, jailbroken PW1).
# Stops the reading UI, then every REFRESH_SECONDS downloads the cloud image
# over HTTPS (via the bundled `xh`, since the stock curl can't do modern TLS)
# and paints it full-screen with eips.
#
# Start:  sh /mnt/us/weather/run.sh &
# Stop:   pkill -f run.sh   (then reboot to get the normal Kindle UI back)

DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/config.sh"

LOG="$DIR/weather.log"
exec >>"$LOG" 2>&1
echo "=== weather display started $(date) ==="

# Make the bundled binary runnable (no-op on vfat, but harmless)
chmod +x "$DIR/xh" 2>/dev/null

# Turn Wi-Fi on (clear airplane mode) and keep the device awake
lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null
lipc-set-prop com.lab126.wifid enable 1 2>/dev/null

# Stop the stock reader UI so it won't redraw over our image
/etc/init.d/framework stop 2>/dev/null
initctl stop webreader 2>/dev/null
lipc-set-prop com.lab126.powerd preventScreenSaver 1 2>/dev/null

sleep 3
/usr/sbin/eips -c  2>/dev/null   # clear screen once

n=0
while true; do
  # Wait for Wi-Fi (up to ~60s)
  i=0
  while ! ping -c 1 "$WIFI_TEST_IP" >/dev/null 2>&1; do
    i=$((i + 1))
    [ "$i" -ge 30 ] && break
    sleep 2
  done

  # Download the latest image (cache-busted); -d download, -q quiet, -o output
  if "$DIR/xh" -d -q -o "$DIR/dash.png" get "${DASH_URL}?t=$(date +%s)"; then
    # Full refresh every 6th update to clear e-ink ghosting, partial otherwise
    if [ "$((n % 6))" -eq 0 ]; then
      /usr/sbin/eips -f -g "$DIR/dash.png"
    else
      /usr/sbin/eips -g "$DIR/dash.png"
    fi
    n=$((n + 1))
    echo "updated $(date)"
  else
    echo "fetch FAILED $(date)"
  fi

  sleep "$REFRESH_SECONDS"
done
