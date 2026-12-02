# =============================================================================
# MIDI Captain MAX - 2.4GHz wireless (LC12S radio) bring-up config
# =============================================================================
# Stock MAX treats GP16/GP17 as plain 5-pin DIN MIDI and never enables the
# onboard LC12S 2.4GHz radio. The palette-leds mod enables it at boot: it drives
# the module's control pins (CS=GP4, SET=GP5) and configures the radio to share
# the SAME wireless ID as your PaintAudio MIDI Mate, so the Mate's USB<->radio
# bridge reaches the pedal wirelessly. The radio rides the same GP16/GP17 UART,
# so once it's enabled, inbound radio MIDI is identical to DIN MIDI.
#
#   Mate (USB on your host)  ──2.4GHz──▶  Captain (battery or adapter)
#
# These MUST match the Mate's /Setup.txt:
#     WIRELESS_ID   = [8]      <-- same number here
#     WIRELESS_dB   = [6]      <-- same number here
# Any devices sharing a WIRELESS_ID hear each other, so give each rig its own.
# -----------------------------------------------------------------------------

RADIO_ENABLED = True

# Network id. Must equal the Mate's WIRELESS_ID. Devices sharing an id talk.
WIRELESS_ID = 8

# Transmit power index (from the Mate's Readme):
#   0:12dBm 1:10 2:9 3:8 4:6 5:3 6:0 7:-2 8:-5 9:-10 10:-15 ...
# 6 (0 dBm) matches the Mate's default and is plenty for stage distances.
WIRELESS_DB = 6
