#!/usr/bin/env python3
# Simultaneous multi-press stress: N downlink paints (Mate spreads each 4x) while
# the pedal fires a burst of 2N uplink msgs (N presses + N releases at once).
# Measures how many of the N paints land. Mate must have the spread bridge loaded.
import rtmidi, serial, time, os, shutil

CAP="/dev/cu.usbmodem24301"; HERE=os.path.dirname(os.path.abspath(__file__))
shutil.copy(os.path.join(HERE,"radio_endpoint.py"), "/Volumes/CIRCUITPY/code.py"); os.system("sync")
ser=serial.Serial(CAP,115200,timeout=0.2)
time.sleep(0.3); ser.write(b"\x03"); time.sleep(0.3); ser.read(8000)
ser.reset_input_buffer(); ser.write(b"\x04")
t=time.time(); buf=b""
while time.time()-t<10:
    d=ser.read(256)
    if d: buf+=d
    if b"RADIO READY" in buf: break
print("endpoint:", "READY" if b"RADIO READY" in buf else "??"); time.sleep(0.4); ser.reset_input_buffer()

mo=rtmidi.MidiOut(); mo.open_port(next(i for i,n in enumerate(mo.get_ports()) if "Mate" in n))
mi=rtmidi.MidiIn();  mi.open_port(next(i for i,n in enumerate(mi.get_ports()) if "Mate" in n)); mi.ignore_types(False,False,False)
def send(cc,v): mo.send_message([0xB0,cc,v])
def rctrl(cc,v):
    for _ in range(6): send(cc,v); time.sleep(0.05)
def report():
    ser.reset_input_buffer(); t=time.time()
    for _ in range(6): send(103,1); time.sleep(0.04)
    b=b""
    while time.time()-t<1.5:
        d=ser.read(128)
        if d:
            b+=d
            if b"REPORT" in b and b"\n" in b[b.find(b"REPORT"):]:
                ln=b[b.find(b"REPORT"):].split(b"\n")[0].decode()
                return int(ln.split("dl=")[1].split()[0]), int(ln.split("ul=")[1].split()[0])
        else: time.sleep(0.005)
    return None,None

def trial(N):
    rctrl(103,0); time.sleep(0.1)
    while mi.get_message(): pass
    ul_rx=0
    # fire N paints once each, then the simultaneous uplink burst ~40ms in
    for seq in range(N): send(100,seq)
    time.sleep(0.04)
    send(105, 2*N)                     # one dedup'd burst of 2N uplink
    # collect uplink + let spread window drain
    tend=time.time()+0.9
    while time.time()<tend:
        m=mi.get_message()
        if m:
            d,_=m
            if len(d)==3 and d[0]==0xB0 and d[1]==101: ul_rx+=1
        else: time.sleep(0.001)
    dl,ul=report()
    return dl,ul,ul_rx

for N in (4,8):
    print("\n=== %d switches pressed at once (downlink %d paints + uplink burst %d) ===" % (N,N,2*N))
    ok=0; rows=[]
    for i in range(10):
        dl,ul,ulrx=trial(N)
        s = "%d/%d" % (dl if dl is not None else -1, N)
        if dl==N: ok+=1
        rows.append("DL %s  UL %s/%s" % (s, ulrx, ul))
    for i,r in enumerate(rows): print("  trial %2d: %s" % (i+1,r))
    print("  -> %d/10 trials delivered ALL %d paints" % (ok,N))

mo.close_port(); mi.close_port(); ser.close()
print("\n(endpoint loaded; restore MAX next)")
