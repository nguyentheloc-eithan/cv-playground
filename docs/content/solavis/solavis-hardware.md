Solavis

Engineering · hardware

# Hardware engineering specification

Parts, wiring, power, tamper sensors, enclosure, assembly and test for the Solavis Camera, built from ready-made parts.

- Document ID · SOL-HW-001
- Version · 0.1 draft
- Date · 23 Nov 2026
- Status · For review
- Audience · Hardware, manufacturing, QA
- Confidentiality · Internal

## 1. Scope and hardware requirements

This document defines the Solavis Camera hardware for the MVP: parts, wiring, power, enclosure, assembly and test. It uses ready-made boards, with no custom circuit board. Requirements come from SOL-SRS-001. The Platform (bring-your-own camera) product has no Solavis hardware, so it is not covered here.

| ID | Hardware requirement | From SRS |
|---|---|---|
| HW-001 | Wake the board from deep sleep on PIR motion, accelerometer interrupt, reed switch change and a 15-minute timer, using wake-capable pins. | DEV-001, TAM-010, TAM-013, TAM-015 |
| HW-002 | Camera sensor with a fixed-focus lens, about 66° field of view, 2 megapixels or better, with a sun hood. | DEV-003 |
| HW-003 | White light that switches on by software, 250 mA or less, off in deep sleep. | DEV-006 |
| HW-004 | Charge one lithium-ion cell from a 6 V solar panel, stop charging outside 0 to 45 °C, and protect the cell from overcharge, over-discharge and short circuit. | ENV-001 |
| HW-005 | Battery voltage readable by software. | DEV-013, DEV-018 |
| HW-006 | 4G modem that can be fully powered off between uses, with an antenna and a SIM slot. | DEV-008 |
| HW-007 | Motion sensing for tamper: a 3-axis accelerometer with interrupt, a compass (should have), and a reed switch with a magnet in the back plate. | TAM-010, TAM-011, TAM-013 |
| HW-008 | Average energy use of 1.5 Wh a day or less. Autonomy of 7 days with no sun. | PWR-001, PWR-002 |
| HW-009 | Enclosure stops rain from any direction (goal IPX4), is UV-stable, keeps the board at or below 60 °C, and hides the wall screws. | ENV-001 to ENV-003 |
| HW-010 | Size 125 × 90 × 79 mm or smaller including the panel. | Product definition |
| HW-011 | A reset button reachable only with the cover off. | DEV-015, TAM-041 |

## 2. Block diagram

```mermaid
flowchart LR
  PAN[Solar panel 6 V 1.5 W] --> CHG[Charger CN3791 + NTC]
  CHG --> BAT[18650 cell with protection]
  BAT --> MAIN[Main board: ESP32-S3 + 4G modem]
  MAIN --> CAMM[Camera OV2640]
  PIR[PIR AM312] --> MAIN
  ACC[Accelerometer] --> MAIN
  MAG[Compass] --> MAIN
  REED[Reed switch] --> MAIN
  MAIN --> LED[White LED via MOSFET]
  BAT --> DIV[Voltage divider] --> MAIN
  MAIN --> ANT[LTE antenna]
```

## 3. Component selection

| Part | Choice | Why | Alternative |
|---|---|---|---|
| Main board | ESP32-S3 with LTE Cat-1 modem, camera connector, SIM slot (LilyGO T-SIM7670G-S3 class) | One board for Wi-Fi, 4G and camera. Deep sleep. Wake-capable pins on GPIO 0 to 21. | ESP32-S3 camera board plus an A7670C modem board over serial |
| Camera | OV2640, 66° lens | Cheap, widely stocked, 2 MP, fits the board connector | OV5640 for autofocus and 5 MP |
| Motion | AM312 mini PIR | About 12 µA, 3.3 V output, small dome | HC-SR501 (larger, higher power) |
| Accelerometer | ADXL345 or LIS3DH module | Microamp operation with motion and inactivity interrupts that can wake the board. MPU6050 draws milliamps and is a poor fit. | ADXL362 (lowest power) |
| Compass | QMC5883L module | Sees a left-right turn that a tilt sensor cannot see. Optional. | ICM-20948 9-axis |
| Cover switch | Glass reed switch with a 6 × 3 mm neodymium magnet | Zero power, wakes the board, detects the cover leaving the back plate | Hall sensor, microswitch |
| Charger | CN3791 module, 6 V input | Panel-aware charger for one lithium cell, cheap | Board's own solar input, if it has one |
| Cell | 18650 3000 mAh, protected | Common, about 11 Wh | LiFePO4 18650 (cooler, lower voltage, needs a different charger) |
| Panel | 6 V 1.5 W, about 110 × 80 mm | Fits the sloped top | Larger panel if the box grows |
| Light | 1 W white LED, resistor, logic-level N-MOSFET | Good face colour. Infrared hurts recognition. | Warm white LED |

## 4. Electrical design

### 4.1 Power chain

1. Panel plus goes to the charger input through a Schottky diode. Panel minus to ground.
2. The charger output feeds the cell and the board's battery input. The cell has its own protection, or a protection board sits between cell and load.
3. A thermistor (NTC) taped to the cell goes to the charger's temperature pin so charging stops outside 0 to 45 °C.
4. The board runs from the cell through its own regulator. The modem takes peaks of about 2 A, so add a 470 µF or larger capacitor close to the modem supply.

Pin names and the regulator arrangement depend on the exact board. Fill in the pin map in section 4.3 once the board is in hand.

### 4.2 Energy budget per day (estimate)

| Item | Basis | Wi-Fi mode | 4G-only mode |
|---|---|---|---|
| Deep sleep | 1 mA at 3.7 V, 24 h (target for the ready-made board) | 0.09 Wh | 0.09 Wh |
| Armed check-ins | 96 a day on Wi-Fi at 4 s and 1.5 W. 24 a day on 4G at about 25 J | 0.16 Wh | 0.17 Wh |
| 50 events a day | Capture 2 s at 1.2 W, upload on Wi-Fi 4 s at 1.5 W. On 4G add about 25 J each | 0.12 Wh | 0.38 Wh |
| Light and sensors | Light on only while capturing in the dark | 0.04 Wh | 0.04 Wh |
| Conversion losses | About 15% | 0.06 Wh | 0.10 Wh |
| **Total** |  | **≈ 0.5 Wh** | **≈ 0.8 Wh** |

- Target is 1.5 Wh a day or less, so there is margin. A board with 5 mA sleep current would add about 0.4 Wh a day. Measure this first on the real board.
- Panel yield: about 3 Wh a day in good light, about 1.7 Wh in a Hà Nội winter. The 11 Wh cell gives about 14 days at 0.8 Wh a day with no sun, before reserve.
- Every figure here is an estimate from typical datasheet values, not a measurement.

### 4.3 Signal map (logical)

| Signal | Direction | Connection | Notes |
|---|---|---|---|
| PIR out | In | Wake-capable GPIO | 3.3 V logic, rising edge wake |
| Accelerometer INT1 | In | Wake-capable GPIO | Motion and inactivity interrupt |
| Reed switch | In | Wake-capable GPIO with pull-up | Closed with the cover on. Wake on open. |
| I2C SDA, SCL | Bus | Two GPIO with 4.7 kΩ pull-ups | Accelerometer and compass share the bus |
| Light control | Out | GPIO to MOSFET gate, 100 kΩ pull-down | LED current 250 mA or less, set by the series resistor. Check with a meter. |
| Battery sense | In | ADC pin through a divider (for example 100 kΩ and 100 kΩ) | Use a known-value divider, calibrate in test |
| Reset button | In | Board's reset or boot button | Inside the box only |
| Camera | Bus | Board camera connector | Parallel interface, board-defined pins |
| Modem | Bus | On board | Power switch or key line under software control |

### 4.4 Tamper sensors

- **Accelerometer** is fixed rigidly to the board (double-sided tape is not enough, use screws or glue) and the board is fixed to the cover. It runs in a low-power mode and wakes the board on activity above a threshold. A tilt reading comes from the gravity direction.
- **Compass** reads heading. Metal gates and wires disturb it, so only a *change from the baseline* is used, never an absolute direction.
- **Reed switch** sits in the cover and the magnet in the back plate, 8 to 12 mm apart when the cover is on. A strong magnet held outside can defeat it, which is why it is one layer of several (SOL-SRS-001 section 3.7).
- **Image check** needs no extra part. The camera sends a small grayscale frame, and the server compares it with the one taken at arming.

## 5. Mechanical design

A wedge-shaped box, **125 wide × 90 deep × 79 high** mm, 55 mm high at the front. The solar panel sits in a pocket on the 15° sloped top. Camera, motion sensor and light are on the front. The back plate screws to the post or wall, and the cover slides onto it, held by 3 screws from underneath. Source files are in `hardware/enclosure/` and `build_enclosure.py` rebuilds them. Status: **Rev B, not printed yet**.

![Front view of the cover with the camera, motion sensor and light openings and their positions](assets/solavis-hardware-1.svg)

### 5.1 Cover features

| Feature | Size | Position (mm) |
|---|---|---|
| Walls | 3.5 thick, top wall 6.5 | Outer 125 × 90, 55 at front, 79.1 at back |
| Panel pocket | 110 × 80, 3.2 deep | Centred on the 15° slope |
| Panel cable hole | Ø6.5, vertical | x 103, y 12 from the back |
| Camera opening | Ø16, window recess Ø20.4 × 1.6 | x 62.5, z 27 on the front face |
| Lens hood | OD 28, ID 20.8, 12 long (separate part) | Glued around the window |
| PIR opening | Ø12 | x 22.5, z 27 |
| Light opening | Ø8.2 | x 102.5, z 27 |
| Board posts | 4 × Ø7, 8 high, Ø2.2 pilot | 50 × 28 pitch around the camera, **placeholder** |
| Battery cradle | Wall 2, 6 high, inside 80 × 22 | Centre x 62.5, y 42 on the floor |
| Floor screw holes | 3 × Ø3.4 | x 18, 62.5, 107 at y 8 |
| Vent hole | Ø12.2 (optional vent plug) | x 62.5, y 72 on the floor |

### 5.2 Back plate features

| Feature | Size | Position (mm) |
|---|---|---|
| Plate | 125 × 79.1 × 5 | Matches the cover outline |
| Tongue ring | 8 high, 3 wall, 0.4 clearance | Enters the cover opening |
| Screw shelves | 3 × (14 × 16 × 10), Ø3.2 hole, Ø4.2 insert pocket | x 18, 62.5, 107 at y 0 to 16 |
| Wall screw holes | 4 × Ø5.5, counterbore Ø10.5 × 3 | x 32 and 93, z 24 and 50, hidden under the cover |

### 5.3 Rev C changes (not yet modelled)

- Magnet pocket (Ø6.2 × 3.2) in a small boss on the back plate, and a reed switch holder in the cover that lines up with it. Needed for TAM-013.
- A way to reach the reset button with the cover off, and a rule that using it while armed counts as tamper (TAM-041).
- Board post pattern, panel pocket and battery cradle set to the real parts.
- A tighter seal groove for a round cord or foam gasket on the cover rim.

### 5.4 Fasteners and materials

| Item | Spec | Qty |
|---|---|---|
| Cover screws | M3 × 12, stainless | 3 |
| Heat-set inserts | M3, 4.2 mm outside diameter | 3 |
| Board screws | M2.5 self-tapping | 4 |
| Wall screws and plugs | 4 mm, stainless, length for the wall | 4 |
| Window disc | 20 mm clear acrylic or glass, 1.5 mm | 1 |
| Seal | 2 mm closed-cell foam tape or silicone bead on the cover rim | 1 |
| Sealant | Neutral-cure silicone for window, PIR, panel and cable hole | 1 |
| Printed parts | ASA, 0.2 mm layers, 4 perimeters, 30% infill, light grey or black | 3 |

Print the cover front face down and the back plate back face down. The battery cradle needs small supports. PLA is not suitable.

## 6. Thermal and environment

- A closed box in the Vietnamese sun can pass 60 °C inside. Use a light colour, keep the box in shade where the site allows, and let the panel shade the top.
- Fit a vent plug if tests show condensation. Add a silica gel pack.
- Place the cell away from the board and out of direct sunlight. Charging stops above 45 °C by design.
- Use stainless screws and coat exposed board edges with conformal spray.
- Rain: no rating is claimed. The goal is splash-proof (IPX4), proven only by the test in section 10.

## 7. Assembly procedure

1. Press the 3 inserts into the shelves of the back plate with a soldering iron. Let cool.
2. Glue the magnet into its pocket (Rev C) with the correct pole facing the reed holder. Mark the pole.
3. Glue the window disc into the cover recess with silicone. Glue the hood around it. Fit the PIR and the light and seal them.
4. Fit the solar panel into its pocket with silicone. Pass its cable through the hole and seal the hole.
5. Mount the main board on its posts. Connect the camera, accelerometer, compass, reed, light and battery sense.
6. Fit the cell in its holder inside the cradle, with the NTC taped to the cell.
7. Run the provisioning and end-of-line test (sections 8 and 9) before closing.
8. Fit the foam tape on the cover rim, slide the cover onto the plate, fit 3 screws from underneath.
9. Apply the serial and QR label inside the cover, and a second copy in the packing.

## 8. Provisioning and labels

- A provisioning script flashes the firmware, creates the device ID and key, writes them to protected storage, registers the camera in the server inventory with a claim code, and prints the QR label.
- The label shows the serial, the QR claim code, the model (Lite or 4G) and the firmware version.
- The claim code is shown only on the label and in the box. It is not stored on the camera.
- Target: 3 minutes of machine time per camera, under 30 minutes per assembled unit.

## 9. End-of-line test

| Step | Check | Pass |
|---|---|---|
| 1 | Battery voltage reads correctly against a meter | Within 50 mV |
| 2 | Sleep current | Within the target in SRS PWR-003 |
| 3 | Wave a hand in front of the PIR | Board wakes |
| 4 | Tilt the board by hand | Accelerometer wakes the board |
| 5 | Remove and refit the cover | Reed wakes the board, state reads closed when refitted |
| 6 | Capture a test frame | Image is sharp at 1.5 m, no stray light |
| 7 | Light on and off | LED lights, current 250 mA or less |
| 8 | Upload over Wi-Fi, then over 4G | Both reach the server |
| 9 | Charge from a lamp or sun | Charger status shows charging |
| 10 | Claim from the app with the QR | Camera appears in the owner's account |

## 10. Hardware verification plan

| Test | Method | Pass |
|---|---|---|
| Power | USB power meter, then 7 days outdoors | 1.5 Wh a day or less. Battery never under 30%. |
| Autonomy | Cover the panel for 7 days from a full cell | Camera still reporting on day 7 |
| Heat | Temperature log in sun, closed box | Board 60 °C or less at midday |
| Charge limits | Warm the cell above 45 °C and cool it below 0 °C | Charging stops |
| Water | Hose from above and from each side for 10 minutes | No water inside |
| Tilt | Tilt by 5°, 8°, 15°, 30° | Detected at the set threshold |
| Turn | Rotate by 10°, 15°, 30° with the compass | Detected at the set threshold |
| Lift and carry | Lift the whole unit off the post and walk away | Alert and lock |
| Cover removal | Remove the cover slowly and quickly | Alert and lock before the board is out |
| Covered lens | Cover the lens with cloth and paper | Detected within 5 minutes |
| False alarms | Wind, a bird landing, door slam, heavy truck, 2 weeks outdoors | No lock. Count knocks and tune. |
| Magnet bypass | Hold a strong magnet beside the reed while removing the cover | Other layers still catch it |
| Failover | Switch Wi-Fi off during an event | Delivered over 4G |

## 11. Regulatory and safety

- Wi-Fi and 4G radios need Vietnamese type approval for the finished product before public sale. Pilot with known users only.
- Use protected cells from a known supplier, and ship by ground. Lithium cells have air freight limits.
- Fuse the battery lead. Keep the cell out of direct sun and away from the board.
- The label shall carry the model, serial, and the contact details of the seller.

## 12. Bill of materials, 4G version

| Part | Spec | Qty | ≈ VND |
|---|---|---|---|
| Main board | ESP32-S3 + LTE Cat-1, camera connector | 1 | 1,100,000 |
| Camera | OV2640 66° | 1 | 80,000 |
| PIR | AM312 | 1 | 15,000 |
| Accelerometer | ADXL345 or LIS3DH module | 1 | 50,000 |
| Compass | QMC5883L module | 1 | 30,000 |
| Reed switch and magnet | Glass reed, 6 × 3 mm magnet | 1 set | 15,000 |
| Light | 1 W LED, MOSFET, resistors | 1 | 15,000 |
| Charger | CN3791 module with NTC | 1 | 40,000 |
| Cell and holder | Protected 18650 3000 mAh | 1 | 70,000 |
| Panel | 6 V 1.5 W | 1 | 70,000 |
| Small parts | Screws, inserts, window, silicone, foam, capacitor, diode | set | 70,000 |
| Wiring | Wire, connectors | set | 20,000 |
| Enclosure | 3 printed parts, about 140 g ASA | 1 set | 420,000 |
| Total | ≈ 1,995,000 |  |  |

The Lite version drops the modem board (about 1.1 M ₫) for a plain ESP32-S3 camera board (about 350 k ₫). Prices are estimates for about 10 units.

## 13. Custom board, later

After the pilot, one custom board can replace the boards and modules. Its goals: 200 µA sleep, one board with modem, camera connector, sensors and charger, the same enclosure footprint, and a smaller, cheaper box. It also allows a hardware cell-removal alarm with a small backup capacitor to send a last alert. It is outside this document.

## 14. Open items

| Item | Needed for |
|---|---|
| Confirm board model, price, stock, camera connector, sleep current, solar input | Everything |
| Real sizes of panel, battery holder and board | Enclosure fit |
| Rev C enclosure: magnet and reed, reset access, seal groove | Tamper layer 3 |
| Tamper thresholds from outdoor tests | Fewer false alarms |
| Print service and quote | Cost |
| Radio type approval plan | Public sale |
