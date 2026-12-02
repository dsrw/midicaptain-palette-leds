# =============================================================================
# MIDI Captain MAX - Host-driven LED color palette  (Clovis Comet)
# =============================================================================
# When PALETTE_MODE is True, every footswitch LED is driven ONLY by inbound
# MIDI. The firmware ignores local presses for the LED: a press still SENDS its
# CC (127 on press, 0 on release), but the LED colour changes only when Loopy
# sends a CC *back* on the same CC number / channel. The incoming value (0-127)
# is used as an index into PALETTE below.
#
#   switch press        ->  pedal sends  CCn = 127 / 0   (Loopy decides what to do)
#   Loopy sends back     ->  CCn = <index>  ->  LED = PALETTE[index]
#
# If Loopy never answers, the LED never lights -> a broken feedback path is
# immediately visible (that's the point: "broken beats fake-working").
#
# Edit freely. Up to 128 entries (indices 0-127). Each entry is an (R, G, B)
# tuple, 0-255 per channel; brightness is baked into the values. The global
# cap below scales them all (keep it modest: 30 LEDs at full white would pull
# far more than USB can supply and brown the board out).
# -----------------------------------------------------------------------------

PALETTE_MODE = True

# Global brightness cap applied to every palette colour (0.0-1.0).
# 0.3 matches the MAX default and is safe on USB power. Raise cautiously.
PALETTE_BRIGHTNESS = 0.35

PALETTE = [
    (0,   0,   0),     #  0  OFF / black
    (255, 255, 255),   #  1  white
    (70,  70,  70),    #  2  white (dim)
    (255, 0,   0),     #  3  red
    (70,  0,   0),     #  4  red (dim)
    (255, 45,  0),     #  5  orange  (blood orange)
    (70,  12,  0),     #  6  orange (dim)
    (255, 120, 0),     #  7  amber
    (255, 210, 0),     #  8  yellow
    (70,  55,  0),     #  9  yellow (dim)
    (0,   255, 0),     # 10  green
    (0,   70,  0),     # 11  green (dim)
    (0,   255, 120),   # 12  teal / mint
    (0,   200, 255),   # 13  cyan
    (0,   45,  70),    # 14  cyan (dim)
    (0,   40,  255),   # 15  blue
    (0,   8,   70),    # 16  blue (dim)
    (90,  0,   255),   # 17  violet
    (160, 0,   255),   # 18  purple
    (255, 0,   150),   # 19  magenta
    (255, 80,  160),   # 20  pink
]
