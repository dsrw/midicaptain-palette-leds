#!/usr/bin/env python3
"""
Build a flashable MIDI Captain MAX firmware with the palette-LED mod.

This downloads the OFFICIAL, unmodified MIDI Captain MAX firmware from its
GitHub release, applies the small patches in ./patches, and drops in our
palette.py + config.json. The result lands in ./build, ready to flash.

It never redistributes MAX itself — your machine fetches it from the official
source. MIDI Captain MAX is (c) Maximilian Cascone; see README.md / LICENSE.

Usage:  python build.py
Requires: the `patch` command (preinstalled on macOS and Linux).
"""
import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

MAX_VERSION = "v1.15.0"
FW_ZIP = "midicaptain-firmware-%s.zip" % MAX_VERSION
FW_URL = (
    "https://github.com/MC-Music-Workshop/midi-captain-max/releases/download/"
    "%s/%s" % (MAX_VERSION, FW_ZIP)
)

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build")
PATCHES = [("code.py", "patches/code.py.patch"), ("boot.py", "patches/boot.py.patch")]
OURS = ["palette.json", "config.json", "wireless.py"]


def main():
    print("MIDI Captain palette-LED mod — building on MIDI Captain MAX %s\n" % MAX_VERSION)

    print("1/4  Downloading official MAX firmware:\n     %s" % FW_URL)
    try:
        data = urllib.request.urlopen(FW_URL).read()
    except Exception as e:
        sys.exit("     ERROR: download failed (%s).\n"
                 "     Grab '%s' from the MAX releases page manually and unzip it into ./build."
                 % (e, FW_ZIP))

    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(BUILD)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(BUILD)
    print("     extracted to ./build")

    print("2/4  Applying patches")
    for target, patchfile in PATCHES:
        tpath = os.path.join(BUILD, target)
        ppath = os.path.join(HERE, patchfile)
        r = subprocess.run(["patch", "-f", "-s", tpath, ppath],
                            capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("     ERROR patching %s:\n%s%s\n"
                     "     (Is the downloaded MAX version still %s?)"
                     % (target, r.stdout, r.stderr, MAX_VERSION))
        orig = tpath + ".orig"
        if os.path.exists(orig):
            os.remove(orig)
        print("     patched %s" % target)

    print("3/4  Adding palette.py + config.json")
    for f in OURS:
        shutil.copy(os.path.join(HERE, f), os.path.join(BUILD, f))
        print("     added %s" % f)

    print("4/4  Done.\n")
    print("Flashable firmware is in:  ./build")
    print("Flash it:")
    print("  - automatic (macOS/Linux):  python flash.py")
    print("  - manual:                   see README.md  (CircuitPython reflash + copy ./build to the drive)")


if __name__ == "__main__":
    main()
