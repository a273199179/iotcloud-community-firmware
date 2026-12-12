# Daikin air quality monitor (G1)

Check the label for **BRY88AA151K**. The experimental G1 build targets ESP32 boards with 4 MB of flash. Hardware validation is pending. See separate guides for [G2 BRY88AB151K](daikin-guide) and [G3 BRY88BBA15G](daikin-g3-guide).

## Serial installation

1. Use a 3.3 V USB serial adapter, cross TX and RX and connect ground. Hold GPIO0 low at power-on to enter download mode. Check the chip and flash capacity with esptool. Save a full flash backup of your unit first.
2. Verify the SHA-256 of `daikin_BRY88AA151K.all.bin` and use esptool to write it at `0x0`. The full image includes the bootloader and partition table. Stock partitions and wireless migration await verification.
3. Release GPIO0 and cycle power. Check the hotspot name, model and firmware version.

## Setup and readings

Join `BRY88AA151K-AP-<last six MAC digits in uppercase>` and open `http://192.168.0.1/` to configure Wi-Fi. Hold the setup button for five seconds to reopen the hotspot. After joining your network, enable MQTT or LAN control in the web interface. See [Connect to IoTCloud](iotcloud-connect).

The dashboard shows PM2.5, PM10, CO₂, temperature, humidity and VOC level. The default corrections are −2 °C and +1 %RH. After about five minutes of warmup, the TGS2602 reports relative changes adjusted for temperature and humidity. Levels 1, 2 and 4 indicate an increasing need for ventilation. The scale is unitless.

## Updates and recovery

Upload the matching `daikin_BRY88AA151K.ota.bin.signed` in the web interface. Check the version and readings after reboot. If the page is unreachable, enter download mode and restore your backup or reinstall the AA full image over serial. Historical AX files target G2.
