# S02T34 (LifePower4 V2 BMS chip): first findings

File: `51.2V100Ah S02T34 RS232 Firmware.hex`, SHA-256 `f44c34e5...ad71`, from EG4's
"Not for Auto Addressing" RS232 package. Read from disassembly only. Nothing was run, and no older S
version was available to compare. The version installed in the packs is not known yet.

## Image
- PIC18, 64 KB flash. EG4's updater (Zetara V1.33) says it is for "66/67K22", so probably PIC18F66K22.
- Strings: `ZTR-16S100A-5KW-STD2`, `S02T34`.
- The hex also carries 1 KB of data EEPROM at 0xF00000, all FF. Not known: does the updater write it?
  If so, stored settings, SOC or cycle counts could reset.

## RAM names used below (inferred)
| Address | Meaning |
|---|---|
| 0x95A + 2n | cell voltages, mV |
| 0x9AA / 0x9AC | highest / lowest cell, mV |
| 0x9AE | pack voltage, mV |
| 0x9B0 | current, 10 mA units |
| 0x84C | balance start voltage |
| 0x858 / 0x85A | full voltage / full current |
| 0x75 (bank 0) | state code |
| RD1 | charge enable (inferred) |

## Balancing: 0x4FAC, called from 0x46F8
- Runs only if state code <= 10, highest cell <= 4100 mV and lowest cell >= 500 mV.
- A cell is bled when BOTH are true:
  - cell > [0x84C]: default 3400 mV, accepted range 3100-4200, EEPROM 0x32/0x34;
  - cell > lowest cell + 40 mV. The 40 is a literal at 0x506C and 0x51EE.
- 0x84E (default 40, range 20-500, EEPROM 0x36/0x38) looks like the matching setting, but the balancing code
  does not read it.
- 0xF0A flips on every call, so odd and even cells are bled alternately.
- No charge-current condition found, so it also runs while a pack rests at the top.

## Full-charge handling
- Full voltage [0x858]: default 55500 mV. Full current [0x85A]: default 500 = 5.00 A.
- 0x9F7C: pack > full voltage AND current < full current -> 0x9BAE, which sets the full flag and turns charging off.
- 0x9C9A: same voltage test while idle (state 0), without the current test.

### What turns charging back on
53.32 V is only one of the ways. The full flag is RAM 0x83 (bank 0) and the event number is RAM 0x6E.
While full, the pack sits in state 0, handled at 0x9C12:

| Event | Code | Condition | Result |
|---|---|---|---|
| 3, voltage check | 0x9CB0-0x9CE4 | pack below 53320 mV | flag cleared, RD1 on |
| 2, discharging | 0x9C82 | none: **voltage is not checked** | flag cleared, RD1 on |
| 1, charging | 0x9C42 | charge current at least 1.00 A | flag cleared, RD1 on (0x5306) |

- Event 2 is posted at 0x4E98 for any discharge of at least 12 raw current counts (0x4BBC). That is roughly 0.05 A, assuming the
  same scaling as the charge side. So 53.32 V only holds charging off while the pack rests with no discharge.
- After a high-voltage trip (state 7, then 0x0A) there is a separate release at 0xA60C and 0xA65A: pack at or below 55200 mV AND highest
  cell at or below 3450 mV. It turns RD1 on but leaves the full flag set.

## Shutdown command (RSD)
- The handler is at **0xC772**. It accepts only function 6, register 0xFFFF, value 0x55AA, checksum bytes `36 C1`, which is the correct
  Modbus checksum for `01 06 FF FF 55 AA` (address 1). This is the write that Z02T05 and Z02T06 make for the CAN `0x300` shutdown.
- It sets RAM 0x8B to 0x55 and echoes the frame. The main loop calls 0x8582, which sees 0x8B at 0x85B2, pulses RG3, turns off RD1 and the other
  outputs, and goes to state 0x1D.
- 0x8582 does the same if input RA4 stays high for 100 polls. What RA4 is wired to is not known: a button, or possibly the E-stop.
- 0x8DF0 and 0x9100 are **not** shutdown code. They load 0xAA and 0x55 as two separate one-byte values for RAM 0x70, a flag kept in EEPROM
  address 2. 0x8DB2 sets it to AA or 55 depending on whether a serial-bus read succeeds, so it probably records which hardware is fitted.

## Protection defaults, table at 0xD9DE (high labels match the code; low labels inferred from order)
59200, 60000, 55200 (pack high: alarm, protect, release)
46500, 44800, 48000 (pack low: alarm, protect, release)
3700, 3800, 3450 (cell high: alarm, protect, release)
2500, 2300, 3100 (cell low: alarm, protect, release)

## Check against the live packs
- Two nights of data fit the balancing rule. Packs 7-11 rest at about 30 mV spread, under 40, and did not change.
  Packs 1-6 and 12 sit above 40; five of those seven fell by 5-13 mV overnight, 5 by 3 mV, 4 not at all.
- Live packs resume charging at 55.00 V, not 53.32 V. That doesn't show a different installed version: a small discharge re-enables charging at
  any voltage, and the high-voltage release is at 55.20 V. Nothing found here uses 55.00 V itself, so why it is that figure is still open.
  To test: see whether pack current goes negative, or a high-voltage trip clears, just before charging resumes.

## Questions
1. What sets the 55.00 V resume point on the live packs?
2. Is RA4 the E-stop input, or a button?
3. Is there a way to read the installed S version over RS485 or CAN?
4. Is an older S image available to compare? EG4's guide mentions S02T24.

## Reproduce

    python snarfattack/tools/battery/s02t34.py 4fac:5306     # balancing
    python snarfattack/tools/battery/s02t34.py 9bae:9ce6     # full-charge handling
    python snarfattack/tools/battery/s02t34.py c772:c812 8582:860e   # shutdown command
    python snarfattack/tools/battery/s02t34.py =3400 @84c    # find a value, or uses of a RAM address
    python snarfattack/tools/battery/s02t34.py w:d9de:12     # protection table

It needs only Python. Set `LP4V2_S34` to the `.hex` file.
