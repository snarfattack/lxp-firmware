#!/usr/bin/env python3
"""Upstream's tools/reg_ram_trace.py with the FAAB-27 (FlexBOSS21 / 18kPV App 27) addresses added.

  python3 snarfattack/tools/reg_ram_trace_faab27.py hr 200 256      (same arguments as upstream's)

Uses reference/FAAB-27xx_20260330_App.bin unless LXP_FACTORY_IMAGE is set. App vectors at 0x08010000.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("LXP_FACTORY_IMAGE", os.path.join(ROOT, "reference", "FAAB-27xx_20260330_App.bin"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import reg_ram_trace  # noqa: E402

if "FAAB-27xx" in os.path.basename(reg_ram_trace.IMG):
    reg_ram_trace.BANK = ({"ir": 0x0805c61c, "hr": 0x0805e73c}, 0x20009dbc)

if __name__ == "__main__":
    reg_ram_trace.main()
