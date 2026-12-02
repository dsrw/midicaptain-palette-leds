#!/usr/bin/env python3
# Automated two-sided radio reliability harness. Drives downlink patterns via the
# Mate and reads the Captain endpoint's received-counts over serial; the endpoint
# generates uplink contention on demand. No button presses needed.
import rtmidi, serial, time, sys, os

CAP_SERIAL = "/dev/cu.usbmodem24301"
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------- deploy endpoint firmware + reload ----------
import shutil
shutil.copy(os.path.join(HERE,"radio_endpoint.py"), "/Volumes/CIRCUITPY/code.py")
os.system("sync")
ser = serial.Serial(CAP_SERIAL, 115200, timeout=0.2)
time.sleep(0.3); ser.write(b"\x03"); time.sleep(0.3); ser.read(8000)
ser.reset_input_buffer(); ser.write(b"\x04")
t0=time.time(); ready=False; bufline=b""
while time.time()-t0<10:
    d=ser.read(256)
    if d:
        bufline+=d
        if b"RADIO READY" in bufline: ready=True; break
print("endpoint:", "READY" if ready else "NO READY LINE (continuing)")
time.sleep(0.3); ser.reset_input_buffer()

# ---------- MIDI ----------
mo=rtmidi.MidiOut(); mo.open_port(next(i for i,n in enumerate(mo.get_ports()) if "Mate" in n))
mi=rtmidi.MidiIn();  mi.open_port(next(i for i,n in enumerate(mi.get_ports()) if "Mate" in n)); mi.ignore_types(False,False,False)

def send(cc,val): mo.send_message([0xB0,cc,val])
def reliable_ctrl(cc,val):
    # control messages are downlink too; spread 6 copies over ~300ms so they land
    for k in range(6):
        send(cc,val); time.sleep(0.05)
def drain_mi():
    while mi.get_message(): pass
def report():
    reliable_ctrl(104,0)              # stop uplink first so the report can get through
    time.sleep(0.15)
    ser.reset_input_buffer()
    t=time.time(); buf=b""
    for k in range(6): send(103,1); time.sleep(0.04)
    while time.time()-t<1.5:
        d=ser.read(128)
        if d:
            buf+=d
            if b"REPORT" in buf and b"\n" in buf[buf.find(b"REPORT"):]:
                line=buf[buf.find(b"REPORT"):].split(b"\n")[0].decode()
                dl=int(line.split("dl=")[1].split()[0]); ul=int(line.split("ul=")[1].split()[0])
                return dl,ul
        else: time.sleep(0.005)
    return None,None

def run(label, n, per_gap, ul_interval, spread, settle=0.6):
    # per_gap: seconds between successive pings (0=burst). spread: list of resend offsets (s).
    reliable_ctrl(103,0)                   # reset counters (reliably)
    time.sleep(0.1)
    reliable_ctrl(104, ul_interval)        # set uplink rate (reliably)
    time.sleep(0.1)
    drain_mi()
    # build schedule
    base=time.perf_counter()
    sched=[]   # (fire, seq)
    t=base
    for seq in range(n):
        for off in spread: sched.append((t+off, seq))
        t += per_gap
    sched.sort()
    ul_rx=0
    end_send=sched[-1][0]
    i=0
    while i < len(sched) or time.perf_counter() < end_send:
        now=time.perf_counter()
        while i<len(sched) and sched[i][0]<=now:
            send(100, sched[i][1]); i+=1
        m=mi.get_message()
        if m:
            d,_=m
            if len(d)==3 and d[0]==0xB0 and d[1]==101: ul_rx+=1
        else: time.sleep(0.0003)
    # settle tail (collect remaining uplink + let downlink drain)
    tend=time.time()+settle
    while time.time()<tend:
        m=mi.get_message()
        if m:
            d,_=m
            if len(d)==3 and d[0]==0xB0 and d[1]==101: ul_rx+=1
        else: time.sleep(0.001)
    dl,ul = report()
    if dl is None:
        print("  %-34s (no report from endpoint)" % label); return None,None
    dl_pct = 100.0*dl/n if n else 0
    ul_pct = 100.0*ul_rx/ul if ul else 0
    print("  %-34s DL %3d/%-3d (%3.0f%%)   UL %4d/%-4d (%3.0f%%)" %
          (label, dl, n, dl_pct, ul_rx, ul or 0, ul_pct))
    return dl_pct, ul_pct

print("\n=== RADIO RELIABILITY MATRIX  (DL=downlink pings recvd by pedal, UL=uplink recvd by host) ===")
print("-- singles (one feedback msg per event, 100ms apart), n=30 --")
run("no contention, 1x",          30, 0.10, 0,   [0.0])
run("uplink busy(30ms), 1x",      30, 0.10, 30,  [0.0])
run("uplink busy(30ms), spread2x",30, 0.10, 30,  [0.0,0.12])
run("uplink busy(30ms), spread3x",30, 0.10, 30,  [0.0,0.09,0.18])
run("uplink busy(30ms), spread4x",30, 0.10, 30,  [0.0,0.08,0.16,0.24])
print("-- bursts (full-board repaint fired at once), n=20 --")
run("burst no contention, 1x",    20, 0.0,  0,   [0.0])
run("burst uplink(30ms), 1x",     20, 0.0,  30,  [0.0])
run("burst uplink(30ms), spread4x",20,0.0,  30,  [0.0,0.08,0.16,0.24])
print("-- uplink flood (expression-pedal sim), measure UL survival while DL quiet --")
run("uplink flood(8ms), DL singles",15, 0.20, 8, [0.0])

mo.close_port(); mi.close_port(); ser.close()
print("\n(endpoint still loaded; will restore MAX next)")
