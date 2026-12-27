# EG4 LifePower4 V2: Z02T05 against Z02T06

What changed in the **communications chip's** firmware. Read in the code on 2026-12-27; nothing was run. 🔌 = matches readings from a real 12-pack stack on Z02T05.

- **Z02T05:** the RS485 image in EG4's `LifePower4-48V-v2-Firmware.zip`. **Z02T06:** the RS485 image in EG4's "Not for Auto Addressing" download.
- The app starts at file offset `0x10000` and is linked at `0x20000`. Addresses here are linked addresses. The first 64 KB (bootloader) is identical.
- Each pack also has a battery-management chip with its own firmware (`S02T34`, a PIC18 image). See [battery-lp4v2-s02t34.md](battery-lp4v2-s02t34.md): it has the balancing and
  the protection thresholds. The E-stop hasn't been traced; it would be there or in hardware (inferred).

## The 0x480 frame: count or number, depending on battery firmware

| bytes | Z02T05 | Z02T06 |
|---|---|---|
| 0-1 (IR 5016) | how many temperature sensors equal the max / min (`0x2cea8`) | position of the first match, plus 1 (`0x2930c`) |
| 2-3 (IR 5017) | how many cells equal the max / min (`0x2cf70`) 🔌 | position of the first match, plus 1 (`0x29364`) |
| 4-5 (IR 5018) | the **master's** version, for every pack | each pack's own version |

- **Live:** cells read 1/1 at a 137 mV spread, and 1 to 7 at 2-3 mV. One cell can't be both highest and lowest, so these are counts.
- The master does the counting, so its version decides the meaning for the whole stack.
- `LL100-Z02T19` and `IN280-Z03T13` weren't available. Their lookups are spaced like Z02T06's, so they probably send numbers (inferred).

## Slave sensor bug

- **Z02T05:** the slave counter (`0x31280`) takes its pack index from `r4`, which it never sets. The caller leaves the frame's pack number there, so it reads the **next** slave's
  record. 🔌 The master's two bytes always sum to 4, packs 2-11 often don't, and the last pack always reads 0/0.
- **Z02T06:** `0x30e38` reads the right pack, but returns a register index. Each register holds two sensors, so a slave can only report 1 or 2.

## The rest

| subject | Z02T05 | Z02T06 |
|---|---|---|
| `0x405` request | all-zero frame, master only, CAN protocol setting 0 or 6 | the same |
| SOH in the reply | always 100 | the real value |
| over-voltage bits in the reply | set by either of two source bits | by one of them |
| `0x300` shutdown | exactly `01 00 00 00 00 00 00 00`, same conditions. Writes `0x55AA` to register `0xFFFF` of its own battery chip and, by broadcast, of all slaves | the same |
| E-stop | no general input pin is read after start-up | the same |
| charge limit, 100 Ah pack | below 95 %: 50 A. 95-98 %: 25 A. From 99 %: 5 A | the same |
| that limit at 0 °C or less / above 50 °C | 5 A / 12 A below 99 %. Uses register `0x13`, read as unsigned | the same steps. Uses register `0x14`, signed |
| discharge blocked by a protection | sets that pack's **charge** limit to 0 | sets its discharge limit to 0 |
| discharge limit, 200 Ah and up | 200 A | 140 A |
| a full pack at 53.0 V or below | 100 % | counted as 99 % until a protection bit trips |
| bank SOC from 99.5 % | rounds to 100 % | stays 99 % |
| charge request to the inverter | follows two alarm bits | on at 0 % SOC, off from 5 % |
| registers the master asks each slave for | 45 | 54 |
| balancing code | none found | none found |

A second charge-limit formula exists in both, used when an input pin (PC4) reads high at start-up. What selects it isn't known.

## Before updating

Check that the file is for your packs' addressing type, and update all packs together: mixed versions weren't examined.

## Reproduce

    python snarfattack/tools/battery/fd2.py                 # compare the two images; writes fd2.pkl
    python snarfattack/tools/battery/show.py d:2cd00        # diff a function (Z02T05 address)
    python snarfattack/tools/battery/show.py 5:2cf70 6:29364  # list functions: 5 = Z02T05, 6 = Z02T06
    python snarfattack/tools/battery/xref.py 6:0x1fff8053   # who uses a literal

They need `pip install capstone`. Set `LP4V2_T05` and `LP4V2_T06` to the two `.bin` files.
