# MIDI Captain — palette-LED mod (+ reliable 2.4 GHz wireless)

A mod for the [PaintAudio MIDI Captain](https://paintaudio.com/) foot controller
that makes **every footswitch LED a 128-colour palette driven entirely by your
host** (DAW / looper / Loopy Pro), and — optionally — makes the **PaintAudio MIDI
Mate 2.4 GHz link reliable** so that host-driven feedback actually lands on the
pedal.

Press a switch and it sends its CC, but the **LED never changes on a press**. The
colour changes only when the host sends a CC *back* on the same CC number and
channel; the value (0–127) indexes a colour table you define. If the host never
answers, the LED stays dark — so a broken feedback path is obvious instead of
looking like it works.

    press         ──▶  pedal sends  CCn = 127 / 0
    host replies  ──▶  CCn = <index>  ──▶  LED = palette[index]

It's a thin layer on top of the excellent
[**MIDI Captain MAX**](https://github.com/MC-Music-Workshop/midi-captain-max)
firmware (CircuitPython), which already does bidirectional MIDI, the display,
switch handling and USB. This repo adds the palette behaviour, the onboard-radio
bring-up MAX doesn't do, and a matching Mate bridge.

## What's in here

| File | What it is |
|------|------------|
| `palette.json` | **The colour table** (JSON) — `colors` (index → `[r,g,b]`), `brightness`, and `overrides` (per-CC value → index remaps). Edit to taste. |
| `wireless.py` | **Radio config** — turns the pedal's onboard LC12S radio on and sets its network ID (must match the Mate). |
| `config.json` | Example pedal config: 10 momentary CC switches, `midi_thru_din_to_din:false`. |
| `patches/` | The changes we make to MAX's `code.py` / `boot.py` (palette + radio bring-up). |
| `build.py` | Downloads official MAX, applies the patches, assembles `./build`. |
| `flash.py` | Flashes `./build` onto the pedal; `--mate` installs the Mate bridge. |
| `mate/code.py` | The **Mate USB↔radio bridge** (spread-retransmit downlink). |
| `tools/` | The automated two-sided radio reliability harness (how the design was measured). |
| `firmware/…7.3.1.uf2` | Adafruit CircuitPython 7.3.1 for the RP2040 (MIT-licensed). |

The patched MAX firmware is **not** checked in — `build.py` fetches MAX from its
official release and patches it on your machine, so this repo never redistributes
MAX. Same for the Mate: we ship only *our* `code.py`; the Mate keeps its vendor
`boot.py`/`Setup.txt`. See **Licensing**.

## Quick start

```bash
pip install pyserial            # for flash.py
python build.py                 # fetch MAX + apply the mod -> ./build
```

**Pedal** (first install, coming from PaintAudio OEM FW5):
```bash
python flash.py --reflash-cp
```
This 1200-baud-touches to the bootloader, flashes CircuitPython 7.3.1, then copies
`./build`. Updating a pedal that already runs this mod: `python flash.py`.

**Mate** (optional, for wireless):
```bash
python flash.py --mate          # copies mate/code.py onto the MIDIMATE drive
```

> ⚠️ **PaintAudio OEM FW5 is compiled C (arduino-pico), not CircuitPython** — no
> REPL, ignores `code.py`, which is why you must reflash CircuitPython first.
> Reflashing **erases the pedal's filesystem**; back it up first if you may want
> to return to OEM (you'll re-download PaintAudio's FW5 to go back).

## Wireless: how it works and why it's reliable

PaintAudio's MIDI Mate bridges USB-MIDI to a 2.4 GHz **LC12S** radio on the pedal.
Two things make it work well:

**1. Turning the pedal's radio on.** Stock MAX treats the pedal's GP16/GP17 UART
as plain 5-pin DIN MIDI and never enables the onboard LC12S or drives its control
pins (CS=GP4, SET=GP5). `wireless.py` + the radio patch bring it up at boot:
assert the control pins and configure the module to the **same `WIRELESS_ID` as
the Mate** (see the Mate's `/Setup.txt`). Once enabled, inbound radio MIDI is
identical to DIN MIDI, so the palette feedback just works, on battery or USB.

**2. Making the downlink reliable.** The LC12S is **hardware half-duplex** — one
transceiver, so it can't receive while the pedal is transmitting (its own button
press + release). A single feedback message sent while the pedal is transmitting
is simply lost. The Mate bridge fixes this by **spreading each downlink message
into 4 copies ~80 ms apart** (idempotent palette SETs, so duplicates are
harmless): at least one copy lands after the pedal's transmit burst clears. The
first copy is sent immediately, so there's no added latency in the common case —
the extra copies are just insurance. Uplink (pedal→host) is a raw immediate
passthrough.

Measured on the bench with the automated harness in `tools/` (an endpoint on the
pedal generates contention; the host drives downlink and counts both directions):

| Case | 1 copy | spread 4× |
|------|-------:|----------:|
| Downlink, no contention | 100% | 100% |
| Downlink singles, under uplink load | ~63% | **100%** |
| Downlink burst (full-board repaint), under load | 40% | **100%** |
| 8 switches pressed at once (16 uplink + 8 paints) | — | **100%** (20/20 trials) |

2× and 3× copies were not enough (~70%); 4× over 240 ms was the sweet spot.

> A sustained high-rate **one-way** uplink (e.g. an expression pedal sweep)
> saturates the half-duplex link and will block downlink while it's active — fine
> in practice, because the host isn't sending feedback during a sweep. Expression
> data is loss-tolerant (only the latest value matters).

### Matching IDs (important)

The pedal's `wireless.py` `WIRELESS_ID` **must equal** the Mate's `/Setup.txt`
`WIRELESS_ID` (default 8). Any devices sharing an ID hear each other, so give each
rig its own. `WIRELESS_DB` (TX power index) should match too.

## Configuring

- **Colours:** edit `palette.json`. `colors` maps an index (string key) to
  `[R, G, B]` 0–255; a received CC value is used as that index. `brightness`
  (0.0–1.0) caps all of them — keep it modest; 30 LEDs near full white can brown
  out USB power. `overrides` (`{"<cc>": {"<value>": <index>}}`) remaps specific
  received values for a CC, so a switch can follow a binary feedback (e.g. a host
  mute that only sends 0/127); any value not listed still means its own index.
- **Switches / CCs:** edit `config.json`. Each switch is a momentary CC button;
  set its `cc` and `label` (~4 chars fit on screen). `dev_mode:true` keeps the USB
  drive mounted for editing — set it `false` for performance.
- **Radio:** edit `wireless.py` (`RADIO_ENABLED`, `WIRELESS_ID`, `WIRELESS_DB`).
- **Leaf-node thru:** `config.json` sets `"midi_thru_din_to_din": false` so the
  pedal never echoes received feedback back over the air (echoes collide with the
  next message on the half-duplex link). Leave it off.
- **On the host:** send feedback on the **same CC and channel** the switch sends
  on, value = a palette index. (MAX matches inbound on the button's own channel.)

## Manual flashing (always works)

1. **Reach the bootloader.** 1200-baud touch the pedal's serial port:
   - macOS: `python -c "import serial;serial.Serial('/dev/cu.usbmodemXXXX',1200).close()"`
   - PaintAudio also ships `MIDICAPTAINBOOT.HTML` on the OEM drive (WebSerial).
   - Switch 1 does **not** reach the bootloader; it only exposes the USB drive.
   An `RPI-RP2` drive appears.
2. **Flash CircuitPython:** drag `firmware/adafruit-circuitpython-raspberry_pi_pico-en_US-7.3.1.uf2`
   onto `RPI-RP2`. The pedal reboots to a `CIRCUITPY` drive.
3. **Copy the firmware:** copy everything in `./build` onto `CIRCUITPY`. Power-cycle.
4. **Mate:** copy `mate/code.py` onto the `MIDIMATE` drive (replacing its stock
   `code.py`). The Mate reboots itself.

If macOS USB locks up after a reset, unplug/replug once.

## How the mod works

Patches to MAX's `code.py` (see `patches/code.py.patch`): load `palette.json`; make
`set_button_state` take the LED colour from inbound state only; index the palette
on inbound CC and set the LED; treat every switch as "host-led" so presses send
but never repaint; and, before the DIN UART opens, bring up the LC12S radio from
`wireless.py`. Plus a one-line `boot.py` guard (MAX's `compile()` crash-check
isn't available on Pico CircuitPython 7.3.1). The edits are additive and easy to
re-apply when MAX updates — bump `MAX_VERSION` in `build.py`, re-run, and fix a
hunk if it moved.

## tools/ — the reliability harness

`tools/radio_endpoint.py` runs on the pedal as a test endpoint (generates uplink
contention + counts received downlink). `tools/host_radiotest.py` and
`tools/simultest.py` drive downlink patterns from the host over the Mate and
report both directions' delivery. This is how the numbers above were measured; use
it to re-tune the spread (copies / spacing) or to validate at range.

## Licensing

- **This repo's own files** (`palette.json`, `wireless.py`, `config.json`,
  `build.py`, `flash.py`, `mate/`, `tools/`, `patches/`, this README) are MIT —
  see `LICENSE`.
- **MIDI Captain MAX** is © Maximilian Cascone, used for personal/commercial
  performance as its license allows; redistribution of modified versions needs his
  permission, so we ship *patches* and let `build.py` fetch MAX from the official
  source. Please support the
  [MAX project](https://github.com/MC-Music-Workshop/midi-captain-max).
- **The MIDI Mate** keeps its vendor `boot.py`/`Setup.txt`/`lib`; we replace only
  `code.py`, so no PaintAudio firmware is redistributed here.
- **CircuitPython** (the bundled `.uf2`) is MIT, © Adafruit and contributors.

Not affiliated with PaintAudio, MC Music Workshop, or Adafruit.
