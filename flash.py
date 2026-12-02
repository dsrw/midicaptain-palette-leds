#!/usr/bin/env python3
"""
Flash the built firmware (./build) onto a MIDI Captain.

    python flash.py --reflash-cp   # FIRST install (coming from PaintAudio OEM FW5):
                                    #   1200-baud touch -> RP2040 bootloader ->
                                    #   flash CircuitPython 7.3.1 -> copy ./build
    python flash.py                # UPDATE (already on MAX/CircuitPython):
                                    #   copy ./build to the drive and reload

macOS is the tested path; Linux is best-effort. Requires pyserial:
    pip install pyserial
If anything here misbehaves, the manual steps in README.md always work.

Why the OEM step matters: PaintAudio FW5 is compiled C (arduino-pico), not
CircuitPython — it has no REPL and ignores code.py on the drive. The 1200-baud
touch is the one thing it and CircuitPython both honour to reach the bootloader.
"""
import glob
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
CP_UF2 = os.path.join(HERE, "firmware",
                      "adafruit-circuitpython-raspberry_pi_pico-en_US-7.3.1.uf2")

IS_MAC = sys.platform == "darwin"


def volumes():
    if IS_MAC:
        return ["/Volumes"]
    user = os.environ.get("USER", "")
    return [p for p in ("/media/%s" % user, "/run/media/%s" % user, "/media") if os.path.isdir(p)]


def find_mount(names):
    for root in volumes():
        for n in names:
            p = os.path.join(root, n)
            if os.path.isdir(p):
                return p
    return None


def wait_mount(names, timeout=40, label=""):
    print("     waiting for %s …" % (label or "/".join(names)))
    t = time.time()
    while time.time() - t < timeout:
        p = find_mount(names)
        if p:
            return p
        time.sleep(1)
    return None


def serial_ports():
    return sorted(glob.glob("/dev/cu.usbmodem*") if IS_MAC
                  else glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))


def touch_1200(port):
    """Open the port at 1200 baud and close it -> reboots RP2040 to bootloader."""
    try:
        import serial
        s = serial.Serial(port, 1200)
        time.sleep(0.1)
        try:
            s.setDTR(False)
        except Exception:
            pass
        time.sleep(0.1)
        s.close()
    except ImportError:
        # Fallback via stty (no pyserial)
        flag = "-f" if IS_MAC else "-F"
        subprocess.run(["stty", flag, port, "1200"])
    except Exception as e:
        # A reset mid-open is normal
        print("     (touch note: %s)" % e)


def copy_tree_to_drive(drive):
    """Copy everything in ./build onto the CIRCUITPY drive, code.py last.

    Held at the REPL by the caller so CircuitPython autoreload can't fire mid-copy.
    """
    env = dict(os.environ, COPYFILE_DISABLE="1")
    entries = sorted(os.listdir(BUILD))
    # deploy.* scripts and docs aren't firmware
    skip = {"deploy.sh", "deploy.ps1", "deploy.bat", "INSTALL.md", "firmware.md5"}
    entries = [e for e in entries if e not in skip]
    # code.py last so the device is only "complete" once everything else is present
    entries.sort(key=lambda e: e == "code.py")
    for e in entries:
        src = os.path.join(BUILD, e)
        dst = os.path.join(drive, e)
        if os.path.isdir(src):
            subprocess.run(["cp", "-Xr", src + "/", dst + "/"], env=env)
        else:
            subprocess.run(["cp", "-X", src, dst], env=env)
        print("     + %s" % e)
    subprocess.run("find %r -name '._*' -delete" % drive, shell=True)
    subprocess.run(["sync"])


def repl(port):
    import serial
    return serial.Serial(port, 115200, timeout=0.3)


def reflash_cp():
    if not os.path.exists(CP_UF2):
        sys.exit("Missing %s — re-clone the repo." % CP_UF2)
    ports = serial_ports()
    if not ports:
        sys.exit("No serial port found. Plug the Captain into USB.\n"
                 "(If it's on OEM FW5 and no port appears, hold Switch 1 while plugging in.)")
    port = ports[0]
    print("1/3  1200-baud touch on %s -> RP2040 bootloader" % port)
    touch_1200(port)
    rp2 = wait_mount(["RPI-RP2"], timeout=30, label="RPI-RP2 bootloader")
    if not rp2:
        sys.exit("     RPI-RP2 never appeared. See README 'manual bootloader entry'.")
    print("2/3  Flashing CircuitPython 7.3.1")
    shutil.copy(CP_UF2, rp2)
    cpy = wait_mount(["CIRCUITPY", "MIDICAPTAIN"], timeout=40, label="CIRCUITPY")
    if not cpy:
        sys.exit("     CIRCUITPY never remounted. Replug USB and run `python flash.py`.")
    time.sleep(2)
    deploy(cpy, first=True)


def deploy(drive=None, first=False):
    drive = drive or find_mount(["CIRCUITPY", "MIDICAPTAIN"])
    if not drive:
        sys.exit("No CIRCUITPY/MIDICAPTAIN drive mounted. Plug in the Captain "
                 "(hold Switch 1 while plugging in if the drive is hidden).")
    try:
        import serial  # noqa: F401
        have_serial = True
    except ImportError:
        have_serial = False

    s = None
    if have_serial:
        ports = serial_ports()
        if ports:
            try:
                s = repl(ports[0])
                time.sleep(0.3)
                for _ in range(3):
                    s.write(b"\x03")          # Ctrl-C: hold at REPL, no autoreload
                    time.sleep(0.2)
                s.read(2000)
            except Exception:
                s = None

    print("%s  Copying ./build -> %s" % ("3/3" if first else "1/1", drive))
    copy_tree_to_drive(drive)

    if s is not None:
        s.reset_input_buffer()
        s.write(b"\x04")                      # Ctrl-D: reload
        time.sleep(0.5)
        s.close()
        print("     reloaded via REPL")
    else:
        print("     NOTE: no serial REPL — power-cycle the Captain to load the new firmware.")
    print("\nDone. If macOS USB locks up after a reset, just unplug/replug the Captain once.")


def mate_install():
    """Install the spread-retransmit bridge onto a PaintAudio MIDI Mate.

    The Mate keeps its own vendor boot.py / Setup.txt / lib (which configure the
    LC12S radio from Setup.txt's WIRELESS_ID) — we only replace code.py, so no
    vendor firmware is redistributed. The Mate auto-reboots when the file changes.
    Make sure the Mate's /Setup.txt WIRELESS_ID matches the pedal's wireless.py.
    """
    src = os.path.join(HERE, "mate", "code.py")
    if not os.path.exists(src):
        sys.exit("Missing mate/code.py — re-clone the repo.")
    drive = find_mount(["MIDIMATE"])
    if not drive:
        sys.exit("No MIDIMATE drive mounted. Plug the MIDI Mate into USB.")
    env = dict(os.environ, COPYFILE_DISABLE="1")
    subprocess.run(["cp", "-X", src, os.path.join(drive, "code.py")], env=env)
    subprocess.run("find %r -name '._*' -delete" % drive, shell=True)
    subprocess.run(["sync"])
    print("Installed bridge -> %s/code.py" % drive)
    print("The Mate reboots itself on file change. Done.")


def main():
    if "--mate" in sys.argv:
        mate_install(); return
    if not os.path.isdir(BUILD):
        sys.exit("No ./build yet. Run:  python build.py")
    if "--reflash-cp" in sys.argv:
        reflash_cp()
    else:
        deploy()


if __name__ == "__main__":
    main()
