# =============================================================================
# MIDI Captain MAX - Host-driven LED colour palette  (Clovis Comet, page 0)
# =============================================================================
# Every footswitch LED is driven ONLY by inbound MIDI. A press SENDS its CC but
# never changes the LED; the LED changes only when the host (Loopy) sends a CC
# back on the SAME CC/channel, with the value (0-127) used as an index into
# PALETTE below. If Loopy never answers, the LED stays dark.
#
#   switch press     ->  pedal sends  CCn = 127 / 0
#   Loopy sends back ->  CCn = <index>  ->  LED = PALETTE[index]
#
# INDEX SCHEME (easy to remember):
#   0            = OFF
#   1 / 2        = selector ORANGE / BLUE   (selector "clear" = OFF = 0)
#   10 + n       = pedal n BRIGHT  (effect ON)      n = 1..9
#   20 + n       = pedal n DIM     (effect available/off)
#
#   pedal n :  1 Reverb(CC1)  2 Trem(CC2)   3 Echo(CC3)    4 BassBst(CC4)
#              5 GtrMuff(CC20) 6 BasMuff(CC21) 7 Guitar(CC22) 8 Bass(CC23)
#              9 Coconut(CC24)
#   (SEL/CC5 is the 3-position selector: clear=0, orange=1, blue=2)
# -----------------------------------------------------------------------------

PALETTE_MODE = True

# Global brightness cap applied to every colour below (0.0-1.0). Bright/dim
# contrast is baked into the values; this just scales the whole board.
PALETTE_BRIGHTNESS = 0.5

_OFF = (0, 0, 0)

PALETTE = [
    _OFF,              #  0  OFF
    (255, 90,  0),     #  1  selector ORANGE
    (0,   70,  255),   #  2  selector BLUE
    _OFF,              #  3  (unused)
    _OFF,              #  4  (unused)
    _OFF,              #  5  (unused)
    _OFF,              #  6  (unused)
    _OFF,              #  7  (unused)
    _OFF,              #  8  (unused)
    _OFF,              #  9  (unused)
    _OFF,              # 10  (unused)
    # ---- 11..19 : the 9 pedal colours, BRIGHT (effect ON) ----
    (255, 255, 255),   # 11  Reverb  white
    (255, 210, 0),     # 12  Trem    yellow
    (0,   200, 255),   # 13  Echo    cyan
    (255, 0,   0),     # 14  BassBst red
    (0,   255, 0),     # 15  GtrMuff green
    (255, 90,  0),     # 16  BasMuff orange
    (255, 0,   255),   # 17  Guitar  magenta
    (0,   70,  255),   # 18  Bass    blue
    (255, 255, 255),   # 19  Coconut white
    _OFF,              # 20  (unused)
    # ---- 21..29 : the same 9 colours, DIM (effect available / off) ----
    (36,  36,  36),    # 21  Reverb  white   (dim)
    (36,  30,  0),     # 22  Trem    yellow  (dim)
    (0,   28,  36),    # 23  Echo    cyan    (dim)
    (40,  0,   0),     # 24  BassBst red     (dim)
    (0,   40,  0),     # 25  GtrMuff green   (dim)
    (40,  14,  0),     # 26  BasMuff orange  (dim)
    (36,  0,   36),    # 27  Guitar  magenta (dim)
    (0,   10,  40),    # 28  Bass    blue    (dim)
    (36,  36,  36),    # 29  Coconut white   (dim)
]
