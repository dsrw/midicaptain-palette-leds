# =============================================================================
# PaintAudio MIDI Mate - USB <-> 2.4GHz (LC12S) MIDI bridge   [palette-leds]
# Spread-retransmit downlink bridge.
# =============================================================================
# Uplink (air -> USB host): raw passthrough, immediate.
# Downlink (USB host -> air): each *channel* message is sent COPIES times, spread
#   over COPIES*GAP_MS. The pedal's radio is half-duplex, so a single downlink
#   copy is lost whenever it coincides with the pedal transmitting (its own button
#   press + release, encoder, etc.). Spreading the copies past that ~tens-of-ms
#   window guarantees one lands while the pedal is listening. Bench-validated:
#   1 copy ~40-63% under contention; 4 copies spread over 240ms = 100%.
#   Feedback (palette SET) is idempotent, so duplicate copies are harmless.
#   The FIRST copy is sent immediately, so there is no added latency in the common
#   (no-collision) case - the extra copies are just insurance.
#
# SysEx and realtime bytes pass through once (not spread). Pedal config must set
# "midi_thru_din_to_din": false so the pedal never echoes feedback back over air.
import board, busio, time, usb_midi, microcontroller
from digitalio import DigitalInOut, Direction

COPIES = 4
GAP_NS = 80 * 1_000_000      # 80 ms between copies -> 240 ms total span

# Private Mate command SysEx:  F0 7D 4D 52 <cmd> F7
#   0x7D       = non-commercial / private manufacturer id
#   0x4D 0x52  = "MR" (Mate)
#   <cmd>      0x01 = reset self
# cmd 0x01 reboots the Mate (microcontroller.reset) — a *programmatic replug*: the
# USB re-enumerates, so the host (Loopy) re-sends ALL state feedback and the whole
# board snaps to current state. These commands are intercepted here, never aired.
MATE_CMD = b'\xf0\x7d\x4d\x52'

# LC12S: CS(GP4) low = enabled, SET(GP5) high = run/transparent (boot.py set the ID).
cs = DigitalInOut(board.GP4); cs.direction = Direction.OUTPUT; cs.value = False
setp = DigitalInOut(board.GP5); setp.direction = Direction.OUTPUT; setp.value = True
time.sleep(0.1)

uart = busio.UART(board.GP16, board.GP17, baudrate=31250, timeout=0.001,
                  receiver_buffer_size=256)
midi_in = usb_midi.ports[0]     # host -> Mate (USB in)
midi_out = usb_midi.ports[1]    # Mate -> host (USB out)


def body_len(status):
    h = status & 0xF0
    if h == 0xC0 or h == 0xD0:
        return 1
    if h == 0xF0:
        if status == 0xF1 or status == 0xF3:
            return 1
        if status == 0xF2:
            return 2
        return 0
    return 2


ubuf = bytearray(256)
abuf = bytearray(256)
sched = []                      # [fire_ns, bytes] pending downlink copies
cur = bytearray()
need = 0
running = 0
in_sysex = False

# Startup "ready" ping: after a reset (or any boot) tell the host we're back so it
# can resync state that ISN'T feedback-driven (the SEL switch). CC119 ch16 val 127,
# sent a few times over the first seconds from the loop (non-blocking — a startup
# sleep would stall the relay and drop the host's auto-resync feedback). The SEL
# retrigger it fires is idempotent, so repeats are harmless; multiple sends cover
# not knowing when the host finishes re-detecting the port.
READY_CC = 119
_ready_msg = bytes((0xB0 | 15, READY_CC, 127))
_start_ns = time.monotonic_ns()
_ready_at_ns = [800_000_000, 1_800_000_000, 2_800_000_000, 3_800_000_000]
_ready_i = 0


def schedule(msg):
    now = time.monotonic_ns()
    b = bytes(msg)
    # key = channel+type and first data byte (CC number / note). A new value for
    # the same CC SUPERSEDES the old one: drop its still-pending copies so a
    # stale colour can never repaint after the new one (e.g. a fast re-sync).
    key = (b[0], b[1]) if len(b) >= 2 else (b[0],)
    i = 0
    while i < len(sched):
        if sched[i][2] == key:
            sched.pop(i)
        else:
            i += 1
    for k in range(COPIES):
        sched.append([now + k * GAP_NS, b, key])


while True:
    # ---- host -> air: parse into whole messages, schedule spread copies ----
    n = midi_in.readinto(ubuf)
    if n:
        for i in range(n):
            b = ubuf[i]
            if b >= 0xF8:                       # realtime: once, now
                uart.write(bytes((b,))); continue
            if in_sysex:
                cur.append(b)
                if b == 0xF7:
                    if len(cur) == 6 and bytes(cur[:4]) == MATE_CMD:
                        # Our private command — act on it, don't forward to air.
                        if cur[4] == 0x01:          # 0x01 = reset self
                            microcontroller.reset()
                        # (reserved: other cmds; unknown cmds are simply dropped)
                    else:
                        uart.write(bytes(cur))      # normal SysEx -> air
                    cur = bytearray(); in_sysex = False
                continue
            if b >= 0x80:
                if b == 0xF0:
                    cur = bytearray(b'\xf0'); in_sysex = True; running = 0; need = 0
                    continue
                running = b; need = body_len(b); cur = bytearray((b,))
                if need == 0:
                    uart.write(bytes(cur)); cur = bytearray()
                continue
            if need == 0:
                if not running:
                    continue
                cur = bytearray((running,)); need = body_len(running)
            cur.append(b); need -= 1
            if need == 0:
                if 0x80 <= cur[0] <= 0xEF:
                    schedule(cur)               # spread-retransmit channel msgs
                else:
                    uart.write(bytes(cur))      # F1/F2/F3: once
                cur = bytearray()

    # ---- fire due downlink copies ----
    if sched:
        now = time.monotonic_ns()
        i = 0
        while i < len(sched):
            if sched[i][0] <= now:
                uart.write(sched[i][1]); sched.pop(i)
            else:
                i += 1

    # ---- air -> host: raw passthrough ----
    k = uart.readinto(abuf)
    if k:
        midi_out.write(abuf[:k])

    # ---- startup "ready" ping(s) to the host (non-blocking) ----
    if _ready_i < len(_ready_at_ns) and (time.monotonic_ns() - _start_ns) >= _ready_at_ns[_ready_i]:
        midi_out.write(_ready_msg)
        _ready_i += 1
