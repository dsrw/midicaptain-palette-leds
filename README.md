# MIDI Captain — palette-LED mod

A small mod for the [PaintAudio MIDI Captain](https://paintaudio.com/) foot
controller that makes **every footswitch LED a 128-colour palette that your host
(DAW / looper / Loopy Pro / etc.) drives directly** — and *only* the host drives
it.

Press a switch and it sends its CC, but the **LED never changes on a press**.
The colour changes only when the host sends a CC *back* on the same CC number
and channel; the value (0–127) is an index into a colour table you define. If
the host never answers, the LED stays dark — so a broken feedback path is
obvious instead of looking like it works.

    press         ──▶  pedal sends  CCn = 127 / 0
    host replies  ──▶  CCn = <index>  ──▶  LED = palette[index]

It's a thin layer on top of the excellent
[**MIDI Captain MAX**](https://github.com/MC-Music-Workshop/midi-captain-max)
firmware (CircuitPython), which already does bidirectional MIDI, the display,
switch handling and USB. This repo adds the palette behaviour and a colour
table — nothing more.

## What's in here

| File | What it is |
|------|------------|
| `palette.py` | **The colour table** — up to 128 `(r,g,b)` entries. Edit this to taste. |
| `config.json` | Example config: 10 momentary CC switches. |
| `patches/` | The handful of changes we make to MAX's `code.py` / `boot.py`. |
| `build.py` | Downloads official MAX, applies the patches, assembles `./build`. |
| `flash.py` | Flashes `./build` onto the pedal (macOS/Linux). |
| `firmware/…7.3.1.uf2` | Adafruit CircuitPython 7.3.1 for the RP2040 (MIT-licensed). |

The patched firmware is **not** checked in — `build.py` fetches MAX from its
official release and patches it on your machine, so this repo never
redistributes MAX. See **Licensing** below.

## Quick start

```bash
pip install pyserial            # for flash.py
python build.py                 # fetch MAX + apply the mod -> ./build
```

Then flash it:

- **First install** (pedal is on PaintAudio OEM FW5):
  ```bash
  python flash.py --reflash-cp
  ```
  This does a 1200-baud touch to reach the RP2040 bootloader, flashes
  CircuitPython 7.3.1, then copies `./build` onto the pedal.

- **Updating** (pedal already runs this mod / CircuitPython):
  ```bash
  python flash.py
  ```

> ⚠️ **PaintAudio OEM FW5 is compiled C (arduino-pico), not CircuitPython** — it
> has no REPL and ignores `code.py` on the drive, which is why you must reflash
> CircuitPython first. Reflashing **erases the pedal's filesystem**; back up the
> drive first if you might want to return to OEM (you'll re-download PaintAudio's
> FW5 to go back).

## Manual flashing (always works)

1. **Reach the bootloader.** 1200-baud touch the pedal's serial port:
   - macOS: `python -c "import serial;serial.Serial('/dev/cu.usbmodemXXXX',1200).close()"`
     (or `stty -f /dev/cu.usbmodemXXXX 1200`)
   - PaintAudio also ships `MIDICAPTAINBOOT.HTML` on the OEM drive (WebSerial).
   - Switch 1 does **not** reach the bootloader; it only exposes the USB drive.
   An `RPI-RP2` drive appears.
2. **Flash CircuitPython:** drag `firmware/adafruit-circuitpython-raspberry_pi_pico-en_US-7.3.1.uf2`
   onto `RPI-RP2`. The pedal reboots to a `CIRCUITPY` drive.
3. **Copy the firmware:** copy everything in `./build` onto `CIRCUITPY`
   (replace existing files). Power-cycle the pedal. Done.

If macOS USB locks up after a reset, unplug/replug the pedal once.

## Configuring

- **Colours:** edit `palette.py`. Each entry is `(R, G, B)` 0–255; brightness is
  baked in (a dim red is just low numbers). `PALETTE_BRIGHTNESS` (0.0–1.0) caps
  all of them — keep it modest, 30 LEDs near full white can brown out USB power.
- **Switches / CCs:** edit `config.json`. Each switch is a plain momentary CC
  button; set its `cc` and `label` (labels fit ~4 chars on screen). `dev_mode:true`
  keeps the USB drive mounted for editing — set it `false` for performance.
- **On the host:** send feedback on the **same CC and channel** the switch sends
  on, with the value set to a palette index. (MAX matches inbound on the button's
  own channel, so feedback rides the same channel the switch uses.)

## How the mod works

Five small edits to MAX's `code.py` (see `patches/code.py.patch`):
load `palette.py`; make `set_button_state` take the LED colour from inbound
state only; in the inbound CC handler, index the palette and set the LED; and
treat every switch as "host-led" so presses send but never repaint. Plus a
one-line `boot.py` guard (MAX's `compile()` crash-check isn't available on Pico
CircuitPython 7.3.1). The edits are additive and easy to re-apply when MAX updates
— bump `MAX_VERSION` in `build.py`, re-run, and fix the patches if a hunk moved.

## Licensing

- **This repo's own files** (`palette.py`, `config.json`, `build.py`, `flash.py`,
  `patches/`, this README) are MIT — see `LICENSE`.
- **MIDI Captain MAX** is © Maximilian Cascone, used for personal/commercial
  performance as its license allows; redistribution of modified versions needs
  his permission, so we ship *patches* and let `build.py` fetch MAX from the
  official source rather than redistributing it. Please support the
  [MAX project](https://github.com/MC-Music-Workshop/midi-captain-max).
- **CircuitPython** (the bundled `.uf2`) is MIT, © Adafruit and contributors.

Not affiliated with PaintAudio, MC Music Workshop, or Adafruit.
