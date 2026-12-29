#!/bin/sh
# Autostart hook. The universal hotfix runs /mnt/us/emergency.sh at boot
# (after the framework is ready). Copying this file to the Kindle root as
# /mnt/us/emergency.sh makes the weather display start on every boot.
#
# To stop the device being a weather station and get the normal Kindle back:
# delete /mnt/us/emergency.sh over USB and reboot.
/mnt/us/weather/run.sh &
