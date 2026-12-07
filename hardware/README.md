# MechEar hardware: 8-microphone I2S array

Eight INMP441 digital MEMS microphones are wired directly to the T3 Gemstone O1
40-pin header and read through the SoC's multichannel audio port (McASP0).
No sound card or microcontroller sits in between.

**Status: design only. Not yet tested on hardware.**

| File | Content |
|---|---|
| `mic_array_schematic.png` / `.pdf` | Circuit schematic of the microphone array |
| `wiring_diagram.png` / `.pdf` | Wiring between the microphone cylinder and the 40-pin header |
| `pinmap.csv` | Signal, header pin, McASP0 function, SoC ball, wire colour |
| `mic_single_wiring.png` / `.pdf` (+ `_tr`) | Wiring for the single-microphone bring-up test |
| `draw_diagrams.py` | Regenerates the array drawings (`--lang en` or `--lang tr`) |
| `draw_1mic_diagram.py` | Regenerates the single-microphone drawing (`--lang en` or `--lang tr`) |

## Connections

| Signal | Header pin | McASP0 function | SoC ball | Goes to |
|---|---|---|---|---|
| +3V3 | 1 | 3.3 V | - | VDD of M1-M8; L/R of M2, M4, M6, M8 |
| GND | 6 | GND | - | GND of M1-M8; L/R of M1, M3, M5, M7 |
| SCK | 12 | MCASP0_ACLKX | D25 | SCK of M1-M8 |
| WS | 35 | MCASP0_AFSX | C26 | WS of M1-M8 |
| SD0 | 38 | MCASP0_AXR0 | F23 | SD of M1 and M2 |
| SD1 | 40 | MCASP0_AXR1 | B25 | SD of M3 and M4 |
| SD2 | 11 | MCASP0_AXR2 | A26 | SD of M5 and M6 |
| SD3 | 36 | MCASP0_AXR3 | A25 | SD of M7 and M8 |

All four McASP0 data lines on the header are in use; there is no spare line.

The pin functions come from `k3-am67a-t3-gem-o1-pinmux.dtsi` in the board's kernel tree
(https://github.com/t3gemstone/linux, branch `v6.12.24-ti-arm64-r43-t3-gem-o1`),
which defines `hat_NN_audio` pin groups for these header pins.

## How it works

- SCK (bit clock) and WS (word select) are shared by all eight microphones, so every
  channel is sampled on the same clock edge. Direction finding depends on this.
- Each SD line carries two microphones. The L/R pin picks the slot: L/R to GND puts the
  microphone in the left slot, L/R to 3.3 V puts it in the right slot. The microphone
  releases the line during the other slot.
- The board is the I2S master. SCK = 64 x fs, so 1.024 MHz at 16 kHz.
- Channel order in the 8-channel stream is expected to be M1..M8, but it depends on the
  overlay's serializer order and must be confirmed with a tap test on each microphone.

## Parts

| Ref | Part | Qty | Note |
|---|---|---|---|
| U1-U8 | INMP441 breakout module | 8 | I2S MEMS microphone, bottom port, 1.8-3.3 V |
| R1-R4 | 100 kOhm resistor | 4 | Pull-down on SD0, SD1, SD2, SD3 |
| - | 100 nF capacitor | 8 | Only if the modules do not already carry one |
| - | Microphone cylinder | 1 | Rigid cylinder, 110 mm diameter (PVC pipe, 12-15 cm long, capped, filled with foam); eight ports at mid-height, 45 degrees apart |
| - | 8-wire cable | 1 | Under 20 cm |

## Geometry

Eight microphones around a rigid cylinder of 110 mm diameter, all at the same height,
M1 at 0 degrees (forward), then clockwise every 45 degrees. The rigid body lengthens the
path to the far-side microphones (larger effective aperture) and adds level differences
above roughly 1 kHz, so the direction-of-arrival code must use a cylinder delay model or a
measured calibration table (12 source positions, 30 degrees apart) instead of free-field delays. Port positions should be accurate to about 1 mm; the direction-of-arrival
code uses these coordinates. The INMP441 is a bottom-port part, so each module is mounted
with its sound hole over a hole in the cylinder wall, flush with the surface and facing outwards.

## Before powering up

1. Measure pin 1 against pin 6: it must read 3.3 V.
2. Check the logic level of the header I/O. 3.3 V is expected (Raspberry Pi compatible
   layout) but has not been confirmed for these pins.
3. Check there is no short between +3V3 and GND on the plate.

## Still missing

- Nothing has been tested on hardware yet.
- The board kernel must provide the `linux,spdif-dir` dummy codec (`CONFIG_SND_SOC_SPDIF`);
  if it does not, the overlay needs another capture-only codec node.
- Channel order in the eight-channel stream has to be confirmed with a tap test and written
  into `audio.channel_map` in `configs/live.yaml`.

The device-tree overlay that enables McASP0 as a capture device now lives in
`hardware/overlays/` together with its install and test steps. The overlay is needed only
for live operation; the jury runs the project on test-set files, so `kurulum.sh` must not
touch the board's boot configuration.
