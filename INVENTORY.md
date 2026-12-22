# Hardware inventory

Last updated: 2026-12-10. Where this came from: a photo of the ELEGOO kit's lid card, plus a verbal list of everything else.
Items marked *(?)* were hard to read in the photo or are unconfirmed.

## Relevance to the photonic-MEMS project

| Need | Have it? | Notes |
|---|---|---|
| Accelerometer / IMU breakout | **No.** The ELEGOO kit has no GY-521 | Buy an LSM6DSOX (and optionally a ~£4 GY-521 as a cheap comparison) |
| IMU on a flight controller | Yes: ICM-20602 on the Matek F405-OSD | Readable via the Betaflight blackbox (onboard microSD) or MSP over USB, not via the Pi's I2C. Betaflight low-pass filters the accel data and doesn't log IMU temperature |
| Pi to sensor wiring | Yes | Jumper wires (M-M, F-F, M-F), breadboard |
| Independent temperature reference | Partly | Kit thermistor (analogue, so it needs the Uno's ADC; the Pi has none). DHT11 is too coarse (1 °C resolution) |
| Tilt-calibration jig | Print it | 3D printer |
| Unattended logging host | Yes | Raspberry Pi 3B |

## Compute and tools

- Raspberry Pi 3B
- Laptop
- 3-node Proxmox homelab
- RunPod (cloud GPUs)
- 3D printer

## ELEGOO UNO R3 starter kit (contents from the lid card)

Note: this card lists about 35 component types and **no GY-521/MPU-6050**. That fits the ELEGOO *Super Starter Kit*
better than the *Most Complete Starter Kit*, which advertises 63 component types including a GY-521. Check the box label.

| Item | Qty |
|---|---|
| UNO R3 controller board | 1 |
| LCD1602 module (with pin header) | 1 |
| Prototype expansion module | 1 |
| Power supply module | 1 |
| ULN2003 stepper motor driver module | 1 |
| Stepper motor | 1 |
| Servo motor (SG90) | 1 |
| 5V relay | 1 |
| IR receiver module | 1 |
| Joystick module | 1 |
| DHT11 temperature and humidity module | 1 |
| Ultrasonic sensor | 1 |
| Fan blade and 3-6V motor | 1 |
| Active buzzer | 1 |
| Passive buzzer | 1 |
| 74HC595 IC | 1 |
| L293D motor driver IC | 1 |
| Button (small) | 5 |
| Potentiometer 10K | 1 |
| 1-digit 7-segment display | 1 |
| 4-digit 7-segment display | 1 |
| Tilt ball switch | 1 |
| IR remote control | 1 |
| 830 tie-point breadboard | 1 |
| USB cable | 1 |
| Female-to-male Dupont wire | 10 |
| Breadboard jumper wire | 65 |
| 9V battery with snap-on connector clip | 1 |
| Resistors (assorted) | 120 |
| LEDs (assorted) | 25 |
| RGB LED | 1 |
| Thermistor | 1 |
| Diode rectifier | 2 |
| Photoresistor (photocell) | 2 |
| NPN transistor (PN2222) | 5 |

## Second pack (source unknown)

| Item | Qty | Notes |
|---|---|---|
| KeeYees Pro Micro | 2 | ATmega32U4, Arduino Leonardo-compatible, native USB. Most are 5 V / 16 MHz: **do not connect their I/O directly to the Pi's 3.3 V I2C** without a level shifter |
| Jumper wires, male-male | many | |
| Jumper wires, female-female | many | |
| Jumper wires, female-male | many | |
| Tongling relay modules (JQC-3FF-S-Z relay), 5 V DC, low-level trigger | several *(count?)* | Yes, relays: SPDT, the coil switched by a transistor on the module; input is active-low (pull IN to GND to energise) |
| Breadboard | 1 *(?)* | |
| Prototyping PCBs (perfboard/stripboard) | many | Useful for a soldered, vibration-free IMU mount |

## FPV parts (old 5" quad)

| Item | Qty | Notes |
|---|---|---|
| Flight controller: Mateksys F405-OSD | 1 | STM32F405, **ICM-20602 6-axis IMU on SPI**, microSD blackbox slot, AT7456E OSD, no barometer. Discontinued (end of life) |
| Motors | 4 *(?)* | Brushless |
| PDB/PDU (power distribution) | 1 | |
| Antennas | several | |
| Other 5" build parts | — | ESCs, VTX, camera, frame, receiver *(?)*: confirm what's actually there |
