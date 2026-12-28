#!/usr/bin/env python3
"""FAAB-2727: the frequency droop event that latches and leaves the DSP in battery on-grid (IR 0 = 0x10) with IR 6 code 35.

Runs the DSP's own droop function and mode handlers in a loop, one pass per mains cycle, with tools/dsp_emu.py (setup: docs/56).
  charge      (default) one event during AC charge
  discharge   one event while the battery feeds a 3 kW house load, then a bigger load, AC charge and PV

Needs GHIDRA_HOME and DSP_PROJECT = a project with DSP375_fAAB-xx27_Para375_20260330.bin. About 30 seconds.

Seeded, not produced by the firmware: grid good, battery may charge and discharge, AC charge requested, 16 kW ratings, HR 115/134 =
60.04/59.96 Hz, HR 136/193 = 20, HR 97 = 300, and a soft start that is always finished. In "discharge" the output is taken as the
smaller of the house load and the droop limit; the DSP's other limits and its power control aren't run.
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
        self.load = None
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
            if self.load is not None:                   # discharge power that the DSP measures
                d.wl(0x119A8, self.output())
            d.call(DROOP, freq)
            d.call(HANDLER[d.r(MODE)])
            if d.r(MODE) == 0x20:
                d.w(0x127E0, 9)
            elif d.r(MODE) == 0x10:
                d.w(0x127E3, 6)
                d.wl(0x119B2, 0)

    def limit(self):
        return struct.unpack("<f", struct.pack("<I", self.d.rl(LIMIT)))[0]

    def output(self):
        return int(max(0, min(self.load, self.limit()))) if self.d.r(MODE) in (0x10, 0x14) else 0

    def show(self, what):
        d = self.d
        limit = self.limit()
        print("  %-34s IR 0 = %02x, code %02x, event high/low %d/%d, request %d/%d, output limit %5.0f W%s" % (
            what, d.r(MODE), d.r(CODE), d.r(HIGH), d.r(LOW), d.r(REQ) >> 2 & 3, d.r(REQ) & 3, limit,
            "" if self.load is None else ", load %d, output %d" % (self.load, self.output())), flush=True)


def discharge(d, u):
    def begin(name, load, freq):
        print(name)
        u.reset(1, 0)
        for a, v in ((MODE, 0x10), (CODE, 0x2F), (0x127E0, 0), (0x127E3, 6), (0x11A56, 0)):
            d.w(a, v)
        d.wl(LIMIT, f32(16000.0))
        u.load = load
        u.run(6000, 20)
        u.run(freq, 1)
        u.run(6000, 200)
        u.show("200 cycles at 60.00 Hz")

    for name, load, freq in (("3 kW, no event", 3000, 6000), ("3 kW, one cycle at 60.04 Hz", 3000, 6004),
                             ("3 kW, one cycle at 59.96 Hz", 3000, 5996), ("100 W, one cycle at 59.96 Hz", 100, 5996)):
        for path in ("AC charge, then PV", "PV first"):
            begin(name + ": " + path, load, freq)
            if path == "AC charge, then PV":
                if load == 3000:
                    for w in (1000, 8000, 3000):
                        u.load = w
                        u.run(6000, 60)
                        u.show("load %d W" % w)
                d.w(0x11A56, 0x380)
                for n in (1, 5, 200):
                    u.run(6000, n)
                    u.show("AC charge asked, +%d cycles" % n)
                d.w(0x11A56, 0)
                u.run(6000, 50)
                u.show("AC charge window over")
            d.w(0x127D0, 1)
            u.run(6000, 100)
            u.show("PV usable")


def main():
    with dsp_emu.DspSim() as d:
        u = Unit(d)
        if sys.argv[1:] == ["discharge"]:
            return discharge(d, u)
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
