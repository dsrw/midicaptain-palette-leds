# TEMPORARY Captain-side radio test endpoint (replaces MAX code.py during testing).
# Reproduces real press contention WITHOUT physical presses: it transmits uplink
# traffic over the radio at a host-controllable rate (that TX is what a button press
# does to the half-duplex radio), and it counts the downlink test pings it receives.
#
# Control (host -> us, over the radio, MIDI CC on any channel):
#   CC100 val=seq  : downlink test ping; we record seq in a 0..127 bitmap
#   CC103 val=0    : reset counters   |  val=1 : print "REPORT dl=<n> ul=<n>"
#   CC104 val=k    : uplink interval = k ms (0 = uplink off). We emit CC101=ctr every k ms.
import board, busio, time
from digitalio import DigitalInOut, Direction

# --- radio bring-up (match the Mate: ID=8, dB=6) ---
cs = DigitalInOut(board.GP4); cs.direction = Direction.OUTPUT
setp = DigitalInOut(board.GP5); setp.direction = Direction.OUTPUT
cs.value = False; setp.value = False
time.sleep(0.08)
_u = busio.UART(board.GP16, board.GP17, baudrate=9600, timeout=0.4)
_f = [0xAA,0x5A,0x22,0x44,0x11,0x33,0x00,0x06,0x00,0x05,0x00,0x64,0x00,0x00,0x00,0x12,0x00,0x2f]
_f[2] = 8; _f[7] = 6; _f[17] = sum(_f[0:17]) % 256
_u.write(bytes(_f)); time.sleep(0.3); _u.read(32); _u.deinit()
setp.value = True; time.sleep(0.1)

uart = busio.UART(board.GP16, board.GP17, baudrate=31250, timeout=0, receiver_buffer_size=512)
print("RADIO READY")

recv = bytearray(128)       # downlink ping bitmap
dl_distinct = 0
ul_ctr = 0
ul_interval_ns = 0          # 0 = off
last_ul = time.monotonic_ns()
last_burst = time.monotonic_ns() - 1_000_000_000

buf = bytearray(256)
# minimal MIDI parser: resync on status byte, collect CC (0xB0-0xBF) + 2 data
st = 0; d1 = -1

while True:
    n = uart.readinto(buf)
    if n:
        for i in range(n):
            b = buf[i]
            if b >= 0x80:
                st = b; d1 = -1
                continue
            if 0xB0 <= st <= 0xBF:
                if d1 < 0:
                    d1 = b
                else:
                    cc = d1; val = b; d1 = -1
                    if cc == 100:
                        if recv[val] == 0:
                            recv[val] = 1; dl_distinct += 1
                    elif cc == 103:
                        if val == 0:
                            for j in range(128): recv[j] = 0
                            dl_distinct = 0; ul_ctr = 0
                        elif val == 1:
                            print("REPORT dl=%d ul=%d" % (dl_distinct, ul_ctr))
                    elif cc == 104:
                        ul_interval_ns = val * 1_000_000
                    elif cc == 105:
                        # emit a burst of `val` uplink msgs back-to-back NOW
                        # (simulates pressing `val/2` switches at once: press+release).
                        # Deduped over 300ms so the Mate's spread copies fire ONE burst.
                        _nb = time.monotonic_ns()
                        if _nb - last_burst >= 300_000_000:
                            last_burst = _nb
                            for _bk in range(val):
                                uart.write(bytes((0xB0, 101, ul_ctr & 0x7F)))
                                ul_ctr += 1
    # uplink generator (the contention source)
    if ul_interval_ns:
        now = time.monotonic_ns()
        if now - last_ul >= ul_interval_ns:
            uart.write(bytes((0xB0, 101, ul_ctr & 0x7F)))
            ul_ctr += 1
            last_ul = now
