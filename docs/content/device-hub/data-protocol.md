# Data protocol

No public benchmark for "read a device document, list its interface" was found, so this is a small one of our own.

## Documents

20 public documents, one scanned copy and 2 made-up samples. They belong to their makers, so the repository holds only their addresses and hashes
(`cores/document-analysis/evaluation/sources.yaml`); `python -m evaluation.fetch` downloads them.

| Group | Documents | Use |
|---|---|---|
| Development | SDM120 meter (also as a scan), Tello drone, Tasmota MQTT, ODrive CAN, TFmini lidar, WLED UDP, 2 samples | Seen while the rules were written |
| First held-out | SDM630 meter, Frigate MQTT, Powerwall API, UR robot RTDE, LabJack Modbus | Measured once unseen, then used for development |
| Final held-out | Dynamixel servo, Waveshare relay, Elgato light, Pelco-D camera head, WLED JSON, Zigbee2MQTT, SDM230 meter, BME280 sensor, OpenEVSE charger | Opened only after the reader was frozen |

## Answers

Written by reading each document: protocol, kind of device, ports, serial settings, login, behaviour topics, and every command and register.
For long documents a sample is marked as such in the file. A name that is right but not on the list goes under `also_right`, so it is not counted as wrong.

**Who wrote them:** the same author as the reader, before running it on that document. No second person has checked them yet. That is the main weakness of this set.

## Measures

| Measure | Meaning |
|---|---|
| Found | Share of the hand-written facts that the reader reported. A unit counts as its own fact |
| Wrong | Commands, values, ports and settings it reported that are not in the answer |
| Invented | Wrong items whose words are nowhere in the document. Counts worst: an invented command could move real hardware |
| Seconds | Time for the whole document on a MacBook with an M5 chip and 24 GB of memory |

## Rules

1. A held-out document is opened only when the reader is frozen. After it has been measured it becomes a development document.
2. The first result on a held-out document is the one reported, however bad.
3. Adding a document: put its address in `sources.yaml`, write `answers/<name>.yaml` before running the reader, then measure.
