# Device Hub

Device Hub answers one question before anyone writes code: **can this device be integrated into our control platform, and what is still missing?**

Someone uploads what they have: a hardware spec, an API document, a manual, a register map, plus the port and network details they know.
The app shows what the device is, a percentage, what is missing, what is needed, and a plan. It stops there.

**Status:** first version works on one computer ([how to run it](../../../apps/device-hub/README.md)). No real device has been integrated from its reports yet, so the percentage has not been checked against reality.

## What it gives back

| Part | Content |
|---|---|
| What it is | Name, maker, kind of device, protocol, and which command does each thing the platform needs |
| Percentage | A fixed checklist of points. Every point shows its reason and the page it came from ([Scoring](scoring.md)) |
| What to do first | Up to three steps, each with the score it leads to |
| Check again | Where documents contradict each other or what was typed, and commands that were matched without certainty |
| Missing | The gaps, worst first, each with a question ready to send to the maker. Typing in the answer changes the score at once |
| Needed | Test device, converter, network access, account, safe place to test |
| Plan | Five phases. A step that waits for missing information says so |
| All devices | Which missing driver raises the scores most, and which automations two devices could do together |
| Export | A report, and a draft [W3C Thing Description](https://www.w3.org/TR/wot-thing-description11/) for the integration work |

## Rules

1. **Nothing connects to a device.** The app only reads documents.
2. **Nothing is made up.** Every item is copied from a document and names its place there. What is not found is called missing.
3. **Documents stay on this computer.** Vendor documents can be confidential.
4. **An engineer checks before any command is sent.** Automatic reading misreads some things ([Model comparison](model-comparison.md)).

## Assumptions to confirm

The percentage is only as true as the list of what our platform supports. That list, in `apps/device-hub/config/platform.yaml`, is a
**first assumption, not a record of finished drivers**: ready for HTTP, MQTT, Modbus TCP, RTSP, ONVIF and WebSocket; partly for Modbus RTU,
serial, private TCP or UDP protocols, MAVLink, gRPC and NMEA; nothing yet for the rest.

## Out of scope for now

Connecting to devices, writing drivers, user accounts, more than one computer, and documents in languages other than English (they are read, but with gaps).
