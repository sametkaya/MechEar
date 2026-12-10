# McASP0 overlay for the MechEar microphone array

The board has no stock overlay that turns McASP0 into a capture device, so ALSA shows no
input until one of these is installed. Both are written against the board's own pinmux
(`k3-am67a-t3-gem-o1-pinmux.dtsi`, `hat_NN_audio` groups) and its `mcasp0` node
(`ti,am33xx-mcasp-audio`, disabled by default).

| File | Reads | Microphones |
|---|---|---|
| `k3-am67a-t3-gem-o1-mechear-mic-2ch.dts` | AXR0 only | M1, M2 - use this first |
| `k3-am67a-t3-gem-o1-mechear-mic.dts` | AXR0..AXR3 | M1..M8 |

**Neither has been tested on hardware.**

## Single microphone first

Wiring drawing: `hardware/mic_single_wiring.png` (`_tr` for the Turkish version).

The 2-channel overlay also covers a single microphone: wire only M1 and leave the second
slot empty. Six wires, nothing else:

| INMP441 pin | Goes to |
|---|---|
| VDD | header pin 1 (3.3 V) |
| GND | header pin 6 |
| L/R | header pin 6 (GND) - puts the microphone in slot 0 |
| SCK | header pin 12 |
| WS  | header pin 35 |
| SD  | header pin 38 |

Keep the 100 kOhm pull-down from pin 38 to GND: the unused slot is then read as zeros
instead of floating. Run it with `configs/live_1mic.yaml`, which opens two slots and keeps
only slot 0. If that channel stays silent and slot 1 has the sound, L/R went to 3.3 V -
either move the wire or set `channel_map: [1]`.

## Install (on the board)

    sudo apt install device-tree-compiler
    dtc -@ -I dts -O dtb -o k3-am67a-t3-gem-o1-mechear-mic-2ch.dtbo k3-am67a-t3-gem-o1-mechear-mic-2ch.dts
    sudo cp k3-am67a-t3-gem-o1-mechear-mic-2ch.dtbo /boot/overlays/
    sudo nano /boot/uEnv.txt        # append the file name to the end of the overlays= line
    sudo reboot

`-@` matters: without it the `&mcasp0` and `&main_pmx0` references are not resolved and the
overlay silently does nothing.

## Check after reboot

    arecord -l                                   # a card named MechEar must appear
    dmesg | grep -i -E "mcasp|asoc|simple-audio" # look for probe errors
    arecord -D hw:MechEar,0 -c 2 -f S32_LE -r 16000 -d 5 /tmp/t.wav

The INMP441 sends 24 bits inside a 32-bit slot, so `S32_LE` is the native format; the low
8 bits are zero. With the 8-channel overlay use `-c 8`.

## Then through the project

Set `audio.device` in `configs/live.yaml` to `hw:MechEar,0` (or `plughw:MechEar,0`), keep
`channels` at 2 for the 2-channel overlay and 8 for the full one, and run:

    python3 scripts/board_check.py rates  --config configs/live_1mic.yaml
    python3 scripts/board_check.py record --config configs/live_1mic.yaml --seconds 10

It reports the measured sample rate, dropped blocks and the level of every channel, and
saves a wav under `recordings/` to copy to a PC and listen to.

## If it does not work

| Symptom | Likely cause |
|---|---|
| no card in `arecord -l` | overlay not loaded (missing `-@`, wrong file name in `uEnv.txt`), or the kernel has no `linux,spdif-dir` codec (`CONFIG_SND_SOC_SPDIF`) |
| card appears, all channels silent | L/R pin not wired, or SCK/WS swapped; check 3.3 V on pin 1 first |
| only one of a pair is heard | both microphones of that line have the same L/R level |
| measured rate wrong, the test tone lands at the wrong frequency | the rate asked for cannot be made exactly. The McASP clock comes from the 24.576 MHz family: 16000, 32000 and 48000 divide exactly, 44100 does not. Run `board_check.py rates` to see which rates the device really delivers, and stay on one that reads OK |
| loud buzz or clipping | missing ground return in the cable, or cable longer than about 20 cm |
