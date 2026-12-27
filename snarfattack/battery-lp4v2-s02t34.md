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
- 0x8582 does the same if input RA4 stays high for 100 polls. It is the only input that does this. What it is wired to is not
  proven; the live test below fits the E-stop.
- RG3 is pulsed in only three places: this shutdown, current still flowing with the outputs off (0x9708), and a serial command (0x18EE). That would
  suit a breaker trip coil (inferred).
- **Live:** bridging pins 3 and 6 of a pack's Battery-Comm jack tripped that pack and the neighbour cabled to it.
- **No firmware path found that passes an RA4 shutdown to another pack.** S02T34 only reports it, as 0x0400 in register 0x1C, when polled. Z02T05 has a
  shutdown broadcast for the other packs (`0x255ec`), but only the CAN `0x300` command starts it (`0x23246`). So pins 3 and 6 are probably
  wired from pack to pack, and each pack trips on its own input (inferred).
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
- Live packs 2-12, two holds, 48 recharge events: every one at 54.99-55.00 V, with no resting reading below 55.00 V, no negative current in
  the 5-minute block before, and the highest cell still up to 3.484 V. That is a fixed 55.00 V threshold in each pack. S02T34 with default
  settings can't do it: 53.32 V is fixed in the code, and the release needs the highest cell at or below 3.450 V.
- Two explanations are left: another S version with a different fixed value, or S02T34 with changed release settings (0x48 = 5500 and
  0x45 at least 3484). Register 0x1B during a hold tells them apart, see below.

## Settings and registers
The chip answers Modbus function 3 for registers 0 to 0xBD, address 1, 115200 baud (assuming its 8 MHz internal clock), on two serial ports.
One goes to the communications chip. The other is presumably the RS232 port.

| Register | Meaning | Default | Accepted | EEPROM |
|---|---|---|---|---|
| 0x43 / 0x44 / 0x45 | cell high: alarm / protect / release, mV | 3700 / 3800 / 3450 | 101-4499 | release: 0x44, 0x46 |
| 0x46 / 0x47 / 0x48 | pack high: alarm / protect / release, 10 mV | 5920 / 6000 / 5520 | 3001-6399 | release: 0x1C, 0x1E |
| 0x49 | full voltage, 0.1 V | 555 | 480-639 | 0x150, 0x152 |
| 0x69-0x74 | model text | | read only | |
| 0x75-0x77 | version text, `S02T34` | | read only | |

- The 53.32 V restart has no setting: it is a constant at 0x9CC2.
- **Not readable through Z02T05.** It polls only registers 0-0x2E and 0xC1-0xC2 (`0x21c58`, `0x21bcc`) and answers RS485 from its own copy, so
  the settings aren't in it. It also writes its own text, `Z02T05`, over 0x75 (`0x29e4c`). Nothing found forwards other requests.
- Register 0x1B **is** polled. Bit 12 (0x1000) = holding off because full. Bit 0 = pack high protection, bit 1 = cell high protection.
  Bit 12 during a hold means the full route, so a different S version. Bit 0 or 1 means the release route, so changed settings.

Read requests for the battery chip's own port (not for the RS485 port):

    01 03 00 43 00 07 F5 DC     # settings 0x43-0x49
    01 03 00 75 00 03 14 11     # version

### Full record before an update
Four reads cover the whole register map, 0 to 0xBD. Function 3 only reads. 115200 8N1, address 1, one pack at a time, wait for each reply:

    01 03 00 00 00 30 45 DE     # 0x00-0x2F  live values, status        101-byte reply
    01 03 00 30 00 30 45 D1     # 0x30-0x5F  settings                   101 bytes
    01 03 00 60 00 30 45 C0     # 0x60-0x8F  settings, version, serial  101 bytes
    01 03 00 90 00 2E C5 FB     # 0x90-0xBD  running totals             97 bytes

| Registers | Stored values | EEPROM |
|---|---|---|
| 0x38, 0x39, 0x3A | three single settings, meaning not traced | 0x32-0x38, 0xC3 |
| 0x3D-0x48, 0x50, 0x51, 0x53, 0x54 | voltage thresholds | 0x00-0x2A, 0x3C-0x52 |
| 0x49, 0x4A | full voltage, and one not traced | 0x150-0x156 |
| 0x4C-0x4F, 0x55-0x58 | eight one-byte settings | 0x170-0x17E |
| 0x5A-0x68, 0x80-0x87 | 23 one-byte settings, meaning not traced | 0xA0-0xB6 |
| 0x78-0x7F | 16-character serial text | 0xC8-0xD7 |

- **Not readable:** two current calibration factors, EEPROM 0x110-0x112 and 0x114-0x116 (one per current direction, default 1000,
  accepted 900-1100). No register returns them. Registers 0xA1 and 0xA2 only write them, and read back as 0.
- Also not returned exactly: the hardware flag (0x200) and some running counters. The stored event log is separate and isn't covered here.
- **The `.hex` contains all 1024 bytes of EEPROM, blank (FF).** If the updater writes them, every setting, the serial text and the current
  calibration go back to defaults. Whether it does isn't known.
- The image's configuration bits leave EEPROM unprotected, so a PIC programmer could read all of it, if the fitted chip is set the same way.
- This is S02T34's map. Another S version may differ, so read the version first.

## Questions
1. Which is it on the live packs: another S version, or changed release settings?
2. Is RA4 the E-stop input, and are pins 3 and 6 wired straight through each pack? A meter can answer the second part.
3. Does Z02T06, or the RS232 connector, expose the installed S version? (Z02T05's RS485 doesn't.)
4. Is an older S image available to compare? EG4's guide mentions S02T24.

## Reproduce

    python snarfattack/tools/battery/s02t34.py 4fac:5306     # balancing
    python snarfattack/tools/battery/s02t34.py 9bae:9ce6     # full-charge handling
    python snarfattack/tools/battery/s02t34.py c772:c812 8582:860e   # shutdown command
    python snarfattack/tools/battery/s02t34.py =3400 @84c    # find a value, or uses of a RAM address
    python snarfattack/tools/battery/s02t34.py w:d9de:12     # protection table

It needs only Python. Set `LP4V2_S34` to the `.hex` file.
