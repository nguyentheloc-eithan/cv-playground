# Scoring

The percentage is a **checklist, not a prediction**. It does not say "84% chance of success"; it says "84% of the points on this list are covered".
The points are our own judgment. They have not been compared with real integrations yet.

`score = points earned / points that apply to this device`. A check is worth all its points when covered, half when partly covered, none when missing.

| Check | Points | Covered when | Applies to |
|---|---|---|---|
| Know what the device is | 5 | Name and kind are known | all |
| Protocol | 15 | A protocol is named. Half if the variant is unclear, such as "Modbus" without RTU or TCP | all |
| Address and port, or serial settings | 10 | A port is known; for serial: speed, parity, stop bits, and the device address for Modbus | not wireless |
| Login | 10 | The way to log in is stated, "none" included | network devices |
| Commands | 20 | Two or more commands, topics or registers. Half for one | all |
| Data types and units | 10 | Types and units. Half without units | all |
| Message layout | 10 | Frame, byte order and checksum, or text commands | private protocols |
| Errors and timing | 5 | Two of: error codes, timeout, heartbeat, rate | all |
| Safe stop | 10 | What happens when the connection or power is lost. Half if there is only a stop command | devices that can hurt someone |
| A way to test | 5 | A real device, a simulator or a test server. Half for sample code | all |
| Platform supports the protocol | 25 | Driver ready. Half when a part must be written | all |
| Functions the platform needs | 20 | In proportion to the required functions found | all |

The first ten show how complete the **documents** are, the last two how ready **our platform** is. The app shows both next to the total.

## Limits

Some gaps cannot be made up for by other points:

| Gap | Score at most |
|---|---|
| Protocol unknown | 25% |
| No commands | 40% |
| Our platform has nothing for this protocol | 55% |
| Private protocol without a message layout | 60% |
| Device can hurt someone, nothing known about stopping | 75% |

## Verdicts

80 and above: ready to integrate, or "very feasible, driver work needed" when the driver is not complete. 55 to 79: possible, more information needed.
30 to 54: high risk. Below 30: not enough information.

## Answers from people

An answer typed in for a missing item counts as covered and is marked "you entered". The app does not check whether it is true.

## How a command is matched to a function

`find` in `platform.yaml` gives the candidates. Then: a read-only item never counts as a control, a value whose unit does not fit is dropped, and `not` removes
lookalikes such as `power_source` for on/off. A name counts more than a description. A match on the description alone, or a control whose access is unknown,
still counts in the score but is marked "needs confirmation".

The kind of device is the one the document defines. Without a definition it is the number of mentions, weighted by how many required functions
of that kind were found. A close second is shown as a doubt.

## What to do first

The steps come from the same arithmetic as the score: each gap is closed in turn and the one that raises the score most comes first. An unknown protocol
and missing commands always come before the rest. A step assumes its answer is complete and the steps above it are done.

## Tune it

- What the platform supports and what each kind of device must do: `apps/device-hub/config/platform.yaml`.
- Points and limits: `apps/device-hub/device_hub/planner.py`.
- After each real integration, compare its effort with the score it had. After about ten, change the points to match.
