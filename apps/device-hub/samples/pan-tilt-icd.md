# Orbit PT-90 pan-tilt unit: interface control document

Copyright 2026 Orbit Example Robotics. The PT-90 turns a camera or an antenna in azimuth and elevation.

## 1. Connection
The unit has one Ethernet port (RJ45). It listens on TCP port 5005. Default IP address: 192.168.0.90.
Only one client can be connected. No authentication: put the unit on a closed network.

## 2. Frame format
Every frame starts with the header bytes 0xAA 0x55. All numbers are little-endian.

| Offset | Field | Type | Description |
|---|---|---|---|
| 0 | header | uint16 | always 0x55AA |
| 2 | command | uint8 | see section 3 |
| 3 | length | uint8 | number of payload bytes |
| 4 | payload | bytes | depends on the command |
| 4+n | crc | uint16 | CRC-16 of all bytes before it |

## 3. Commands

| Command | Code | Payload | Description |
|---|---|---|---|
| MOVE_ABS | 0x01 | azimuth, elevation, speed | Turn to an absolute position |
| MOVE_REL | 0x02 | azimuth, elevation | Turn by an angle |
| STOP | 0x03 | | Stop turning at once |
| HOME | 0x04 | | Go to the home position |
| GET_STATUS | 0x10 | | Ask for the current position |

## 4. Status answer

| Offset | Field | Type | Unit | Range |
|---|---|---|---|---|
| 0 | azimuth | int16 | 0.01 deg | -18000..18000 |
| 2 | elevation | int16 | 0.01 deg | -3000..9000 |
| 4 | speed | uint8 | deg/s | 0..60 |
| 5 | fault | uint8 | | see error codes |

Status is sent on request only. Polling interval: 100 ms or slower.

## 5. Error codes
0 = no fault, 1 = motor blocked, 2 = position limit reached.
