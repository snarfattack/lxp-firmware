#!/usr/bin/env python3
"""FAAB-2727: the frequency droop event that latches and leaves the DSP in battery on-grid (IR 0 = 0x10) with IR 6 code 35.

Runs the DSP's own droop function and mode handlers in a loop, one pass per mains cycle, with tools/dsp_emu.py (setup: docs/56).
Needs GHIDRA_HOME and DSP_PROJECT = a project with DSP375_fAAB-xx27_Para375_20260330.bin. About 30 seconds.

Seeded, not produced by the firmware: grid good, battery may charge and discharge, AC charge requested, 16 kW ratings, HR 115/134 =
60.04/59.96 Hz, HR 136/193 = 20, HR 97 = 300, and a soft start that is always finished.
"""
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "tools")
sys.path.insert(0, TOOLS)
import dsp_emu  # noqa: E402

if os.name == "nt":                                     # dsp_emu.py starts the Unix launcher
    popen = subprocess.Popen

    def start(cmd, **k):
        cmd = list(cmd)
        if cmd[0].endswith("analyzeHeadless"):
            cmd[0] += ".bat"
            cmd[cmd.index("-scriptPath") + 1] = os.path.abspath(os.path.join(TOOLS, "ghidra"))
        return popen(cmd, **k)
    dsp_emu.subprocess.Popen = start

DROOP, MODE, CODE = 0x8D64E, 0x107E2, 0x107EB
HIGH, LOW, REQ, LIMIT = 0x11706, 0x11705, 0x11A58, 0x11998
HANDLER = {0x00: 0x962AA, 0x04: 0x96590, 0x08: 0x967A6, 0x0C: 0x968CD, 0x10: 0x96A97, 0x14: 0x96C21, 0x20: 0x96DBE, 0x28: 0x96ED8}


def f32(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


class Unit:
    def __init__(self, d):
        self.d = d
        d.snapshot()

    def reset(self, droop, watts):
        d = self.d
        d.restore()
        for a, v in {0x12B1A: 1, 0x12B03: 0x400, REQ: 0x200, 0x11A56: 0x380, 0x127D1: 3, 0x12B01: 8, 0x12B02: 2 * droop,
                     0x12B23: 6004, 0x12B27: 5996, 0x12B36: 20, 0x12B37: 20, 0x12B2F: 300, 0x127D0: 3,
                     MODE: 0x20, CODE: 0x35, 0x127E0: 9}.items():
            d.w(a, v)
        for a in (0x12B84, 0x12B86, 0x12B88, 0x12B8A):
            d.wl(a, 16000)
        for a in (0x1196E, 0x11990):
            d.wl(a, f32(16000.0))
        d.wl(0x119B2, watts)                            # AC charge power

    def run(self, freq, n):
        d = self.d
        for _ in range(n):
            d.call(DROOP, freq)
            d.call(HANDLER[d.r(MODE)])
            if d.r(MODE) == 0x20:
                d.w(0x127E0, 9)
            elif d.r(MODE) == 0x10:
                d.w(0x127E3, 6)
                d.wl(0x119B2, 0)

    def show(self, what):
        d = self.d
        limit = struct.unpack("<f", struct.pack("<I", d.rl(LIMIT)))[0]
        print("  %-34s IR 0 = %02x, code %02x, event high/low %d/%d, request %d, output limit %5.0f W" % (
            what, d.r(MODE), d.r(CODE), d.r(HIGH), d.r(LOW), d.r(REQ) >> 2 & 3, limit), flush=True)


def main():
    with dsp_emu.DspSim() as d:
        u = Unit(d)
        for name, droop, watts, freq in (("no event", 1, 100, 6000), ("droop off, one cycle at 60.04 Hz", 0, 100, 6004),
                                         ("8000 W, one cycle at 60.04 Hz", 1, 8000, 6004),
                                         ("100 W, one cycle at 59.95 Hz", 1, 100, 5995),
                                         ("100 W, one cycle at 60.04 Hz", 1, 100, 6004)):
            print(name)
            u.reset(droop, watts)
            u.run(6000, 20)
            u.run(freq, 1)
            u.run(6000, 400)
            u.show("400 cycles at 60.00 Hz")
        # the last case is stuck: what frees it?
        for what, a, v in (("PV usable", 0x127D0, 1), ("AC charge request off", 0x11A56, 0), ("AC charge request on", 0x11A56, 0x380)):
            d.w(a, v)
            u.run(6000, 50)
            u.show(what)
        u.run(5998, 300)
        u.show("59.98 Hz")
        d.w(0x12B02, 0)
        u.run(6000, 3)
        u.show("droop off, 3 cycles")


if __name__ == "__main__":
    main()
