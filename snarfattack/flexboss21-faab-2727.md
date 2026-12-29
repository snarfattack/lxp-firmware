# FAAB-2727 on a FlexBOSS21: what differs from the 18kPV's FAAB-1Bxx

The FlexBOSS21 runs the same FAAB firmware family as the 18kPV. This note lists what `FAAB-27xx_20260330_App`, the com image of FAAB-2727, does differently from
`FAAB-1Bxx`, the 18kPV image that our [register data](../docs/wiring/ARM-UART5-dongle/data/models/18kpv.yaml) describes.

**These are differences between firmware versions.** The same image runs on an 18kPV, so expect them there too. What belongs to the FlexBOSS21 itself is under
[The unit](#the-unit). For IR 67 and IR 151, which version changed is [known](../docs/68-ocp-trip-counter.md). For the rest it was some version between 1B and 27.

**The ones that would trip up a client:**

- **HR 115 and HR 134 are now in 0.001 Hz**, ten times finer. HR 124 and HR 135, their end points, are still in 0.01 Hz.
- **IR 67 is no longer the over-current count.** That is IR 151.
- **HR 101 and 102 are no longer capped at 250 A.** A write takes up to 4000.
- **The CT ratio has two more values**, spread over four bits of HR 110.
- **HR 612-723 never give the schedule over plain Modbus**, but leftovers of the last reply ([my quirk note](notes-on-their-pages.md#faab-27-weekly-schedule-reads-return-the-wrong-registers)).

✅ = ran in emulation on this image. 📖 = read in its code only. 🔌 = seen on a real FlexBOSS21 with FAAB-2727 and a GridBOSS (one unit, December 2026, run by the
[ESPHome_EG4-BOSS](https://github.com/snarfattack/ESPHome_EG4-BOSS) project). 🟡 = the name or meaning comes from
[pylxpweb's register map](https://github.com/joyfulhouse/pylxpweb/blob/main/docs/registers/register-map.yaml), which ties EG4's website names to registers.

**How it was compared.** Every write range and switch in our 18kPV data was tried on this image, at the 18kPV's rating code. The `1Bxx` column is that data: we don't have the
older image here, so nothing was run on both side by side.

## Same register, different meaning or unit

| register | FAAB-1Bxx | FAAB-2727 |
|---|---|---|
| IR 67 | over-current trip count | battery temperature. Reads a constant 5 with most lithium brands ([docs/68](../docs/68-ocp-trip-counter.md)) 🔌 |
| IR 151 | another word | over-current trip count ✅. Reads 16 on the real unit, not compared with its LCD |
| HR 115 over-frequency derating, start | 0.01 Hz, default 5025 | **0.001 Hz**, default 50250 ✅. 5025 is refused. It must stay above 50.000 Hz and below HR 124 |
| HR 134 under-frequency response, start | 0.01 Hz, 0-6000 | **0.001 Hz**, 0-60000 ✅ (the unit is inferred from the limits: HR 135 may go up to a tenth of HR 134) |
| HR 110 b5-6 and b12-13 | b5-6 is the CT ratio, 0-2. b12-13 is rated as a PV CT ratio | one 4-bit CT ratio, b12-13 on top: 0 = 1000:1, 1 = 3000:1, 2 = 2000:1, 3 = 4000:1, 4 = 6000:1 🔌 (all five website options) |
| IR 186-245 | can echo HR 186-245 | don't 🔌 |

More registers whose usual names are wrong here: [below](#status-words-ir-105-146-152-174-and-180-185).

## Different write limits

✅ all. Limits that follow another setting were tested with that setting moved out of the way.

| register | FAAB-1Bxx | FAAB-2727 |
|---|---|---|
| HR 67 AC charge stop SOC | 1-100 | 1-**101** 🔌. The check is at `0x08046980`: HR 160 + 1 up to 101 |
| HR 99, 144 charge and float voltage | from 50.0 V | from **48.0 V** |
| HR 101, 102 charge and discharge current | 0-250 | 0-**4000**, at rating codes 6, 8 and 10 (also in [docs/67](../docs/67-firmware-family-rating-codes.md) for 2A) |
| HR 105 discharge cut-off SOC | 0-90 | 0-**100** |
| HR 119 CT power offset | any word | **-9999 to 9999** |
| HR 234 quick charge minutes | 0-65535 | **0 is refused** |
| HR 226 b10 GridBOSS enable | stored | a write is accepted, but **the bit doesn't change**. So do b11 and b12. The App sets b10 itself 📖 (`0x08051390`) while the DSP (`0x1D` or later) reports a GridBOSS and HR 19 b9-12 is 0 or 4 |
| HR 1 b3, b15 | stored | a write is accepted, but **the bit doesn't change**. The same goes for b8 and b14 |

**Grid codes.** As before, HR 1 b3 (the US version) decides which ones a write takes. It was set in RAM, followed by the boot routine:

| HR 1 b3 | register | FAAB-1Bxx | FAAB-2727 |
|---|---|---|---|
| set | HR 203 | 0, 1, 2, 5, 6 | 0, 1, 2, 5, 6, **7, 10** |
| set | HR 205 | 0, 1 | 0, 1, **5**, which also sets HR 90 to 220 |
| clear | HR 203 | 3, 4, 7 and up | 3, 4, 8, 9, 11 and up |
| clear | HR 205 | 3, 4 | **2**, 3, 4 |

This agrees with the Monitor Center's names for the new US codes: HR 203 = 7 is New England and HR 205 = 5 is 220/127 V. It gives no US name for 10.

**Defaults** after a settings restore ✅, against the 1Bxx ones, which come from a plain boot, so the method differs: HR 61 0 (was 100), HR 63 1000 (0), HR 107 600 (550),
HR 109 500 (400).

## Registers that are new

It serves IR 0-108, 113-185, 210, 232, 239 and 5000-5120, and HR 0-137, 144, 158-160, 169-170, 176-177, 179-198, 200-229, 231-234, 236-242, 244-245, 252-254,
256-261, 264-266, 268-274, 336, 500-723 and 5000-5017 ✅. Anything else reads 0, except HR 275-335, which repeat HR 274 as filler ✅ (`0x08060224`). No register that the 18kPV data lists as served is missing.

**Not served by FAAB-1Bxx:**

| registers | what it is | what we know |
|---|---|---|
| HR 256-259 | generator run windows | ✅ two windows. 📖 read by the generator logic `sub_0801c458` |
| HR 253, 254 | discharge recovery margins, SOC and voltage | ✅ 5-80 (default 5) and 20-100 (default 20). 🟡 % and 0.1 V. **No effect here** 📖: only clamped, copied to parallel units and read back. Upstream finds a use from App `0x2A` |
| HR 229 | offline timeout | ✅ 1-65535, default 360. 🟡 scale 0.1 |
| IR 85-95 | battery status | ✅🔌 [below](#battery-status-ir-85-95). FAAB-1Bxx may serve them too |
| IR 210 | 🟡 quick charge, seconds left | |
| IR 232 | smart load power | 📖 has code that writes it |

**Not in the 18kPV data at all,** so they may be older than 27:

| registers | what it is | what we know |
|---|---|---|
| HR 500-723 | weekly schedule | [below](#weekly-schedule-hr-500-723) |
| HR 269-274 | scheduled off-grid, three windows | 📖 `sub_080230e8` compares them with the clock, only while HR 110 b14 (Off-Grid Mode) is on. 🔌 times and switch match EG4's website |
| HR 233 b1 | battery backup | 🔌 turning it on sets HR 67 to 100 %, and turning it off doesn't restore it. 📖 while b0 or b1 is set the charge logic skips the clock check (`0x08018cd6`), so it charges at any hour, seen with AC charge off 🔌 |
| HR 233 b3 | weekly schedule on | 🟡 name. 📖 tested by four charge and discharge functions |
| HR 233 b12 | 🟡 sporadic charge | 📖 tested in `sub_080153a2` |
| HR 238-240, HR 226 b8 | dark start (upstream: low-battery load): a window and a power, and its switch | ✅📖 [below](#dark-start-what-blocks-off-grid-output) |
| HR 252 | 🟡 busbar current, A | ✅ 50-5000, default 240 |
| HR 260 | 🟡 bus 1 protection voltage | a wrong value could defeat a protection |
| HR 268 | 🟡 export lock power, 0.1 kW | ✅ 1-255, default 255 |
| HR 336 | normal ramp rate, in 0.1 % of rated power per second and only with soft start (HR 21 b6) on, by upstream's DSP `0x27` run | ✅ 1-1000, default 1000 |
| IR 239, HR 231, 236, 241, 242, 244, 245, 261, 264-266 | not identified | |

Time registers hold the hour in the low byte and the minute in the high byte, as on the 18kPV.

## The unit

- **Rating code 8** 🔌 (HR 0 b5-7 plus HR 1 b8), as [docs/67](../docs/67-firmware-family-rating-codes.md) inferred. Every limit above was the same at codes 6 (18kPV) and 8 ✅.
- **HR 66, 74 and 82 stop at 12.0 kW** ✅, the same as an 18kPV. 🔌 The real unit refused 16.0 kW and more. The exact edge was only seen in emulation.
- **HR 179 b9 and b10 move together** 🔌✅: changing the charge or the discharge control type changes both.
- **IR 14, 140 and 141 mean what they do on the 18kPV** 🔌: at a grid-off test IR 14 went from 144 to 146, and the grid voltages read 0.

## Weekly schedule, HR 500-723

Four tables of 56 registers: AC charge 500, forced charge 556, forced discharge 612, peak shaving 668 (✅ the first two, 🟡 the last two names). Each covers 7 days (✅ Monday first) with 2 slots a day.

**Writing ✅.** Only a dongle-frame func 0x10 (`sub_08043468`) works, with exactly 8 registers (one day of one table) starting at a multiple of 8 from the
table's first register. Func 06, plain func 0x10, any other count and any other start are refused. It is accepted with the weekly schedule (HR 233 b3) off.
The day is two slots of four registers:

| register | content |
|---|---|
| +0 | low byte power (0.1 kW), high byte SOC limit (%) |
| +1 | battery voltage limit (0.1 V) |
| +2, +3 | start, end: hour in the low byte, minute in the high byte |
| +4 to +7 | the same for slot 2 |

**EG4's own app builds the same message 📖.** The older EG4 Monitor app (Android, 1.5.0) has a func 0x10 write for its local connection (`WriteMultiCommand`): address 0, func, 10-byte serial,
first register at byte 12, count at 14, byte count at 16, data from 17, then the CRC. That is the layout we used. The app uses it only to set the clock, and it has no weekly schedule, so it
confirms the message and not the content of the table.

An all-zero slot is accepted and clears it. An end before the start is refused. Overlapping slots are accepted.
Accepted ranges at rating code 8 with default settings. Some limits move with other settings:

| table | power (0.1 kW) | SOC % | voltage (0.1 V) |
|---|---|---|---|
| AC charge | 0-120 | 6-100 | 420-590 |
| forced charge | 0-120 | 0-100 | 480-590 |
| forced discharge | 0-120 | 0-100 | 400-560 |
| peak shaving | 0-254 | 10-100 | 401-590 |

**Reading ✅ gives a different layout.** A read returns the table as stored, grouped by field and not by day. For each slot, 28 registers (slot 2 follows slot 1):
7 power bytes, 7 SOC bytes, 7 voltage registers, then 7 bytes each of start hour, start minute, end hour and end minute. Within a register the low byte comes first.

**Checked on a real FlexBOSS21 (FAAB-2727, 2026-12-26) ✅.** With the weekly mode off, one AC charge slot was set on EG4's website: Tuesday T1, 1.7 kW, 54.0 V, 89 %,
01:10-02:20. HR 500-611 had read all 0. Afterwards these changed, over plain Modbus, and HR 233 stayed 0:

| register | value | content |
|---|---|---|
| HR 500 | `0x1100` | Tuesday power, 17 = 1.7 kW |
| HR 504 | `0x0059` | Tuesday SOC, 89 % |
| HR 508 | `0x021c` | Tuesday voltage, 540 = 54.0 V |
| HR 514, 518 | `0x0100`, `0x000a` | start hour 1, start minute 10 |
| HR 521, 525 | `0x0200`, `0x0014` | end hour 2, end minute 20 |

Then a PV Charge Priority slot, Sunday T2, 2.3 kW, 55.0 V, 77 %, 03:25-04:35: HR 587 `0x0017`, 590 `0x4d00`, 597 `0x0226`, 601 `0x0003`, 604 `0x1900`, 608 `0x0004`,
611 `0x2300`. The AC charge table kept its slot.

In both tables all 56 registers are identical to the emulator's for the same slots. So the first two tables, Monday first to Sunday last, both slots, the units and the read
layout are confirmed. Not checked on a real unit: forced discharge and peak shaving, our own write message, and what the schedule does when it is on. The website calls the switch
*Week Daily Working Mode* and lists the tables as AC Charge, PV Charge Priority, Forced Discharge and PeakShaving.

**HR 612-723 can't be read over plain Modbus ✅.** They return what sat 500 numbers lower in the last block read: HR 112-223 after a read of HR 0, IR 112-223 after
a read of IR 0, and 0 right after a read of HR 500. A dongle-frame read that starts at 612 works ([my quirk note](notes-on-their-pages.md#faab-27-weekly-schedule-reads-return-the-wrong-registers)). So a plain client can't tell an empty discharge
schedule from an unreadable one.

**The LCD has no weekly schedule 📖.** None of the FlexBOSS LCD V25 pages shows one, only the daily windows. In the ARM code the table is used directly by the dongle-frame write,
the read serializer, four charge and discharge functions and the flash load and save code, and by nothing that serves the screen.

## IR 6 "Internal Fault": two packed bytes, mostly not a fault

Our 18kPV data has no source for this register, so this may hold for FAAB-1Bxx too.

Sources: ARM `FAAB-27xx_20260330_App`, DSP `Para375` and `Para075` (`20260330`; both write the same codes). DSP addresses are Para375 word
addresses. ✅ = run in the emulator, 📖 = read from the code, ❓ = inferred.

**High byte: which branch the mode logic last took while staying in its mode.** The DSP's mode handlers store a fixed number in `0x107eb`
each time they decide *not* to change mode 📖. It goes out as byte 16 of telemetry page 5 (builder `FUN_0009b089`) 📖, and the ARM copies it
unchanged to `0x2000ec71` and IR 6 ✅. Each mode has its own numbers, so the byte follows IR 0. A mode change doesn't write it, so the old
number stays until the new mode's handler stores one. Mode `10` with code `35` that lasts is a [droop fault](#droop-can-leave-the-unit-stuck-in-battery-on-grid).

| high byte | mode (IR 0) | handler |
|---|---|---|
| `01`-`15`, `43` | Standby (`00`) | `0x962aa` |
| `16`-`21` | PV on-grid (`04`) | `0x96590` |
| `22`-`26` | PV charge (`08`) | `0x967a6` |
| `27`-`2D` | PV charge + on-grid (`0C`) | `0x968cd` |
| `2E`, `2F`, `41` | Battery on-grid (`10`) | `0x96a97` |
| `30`-`33` | PV + battery on-grid (`14`) | `0x96c21` |
| `34`, `35`, `42` | AC charge (`20`) | `0x96dbe` |
| `36`, `37` | PV + AC charge (`28`) | `0x96ed8` |
| `38`, `39` | Battery off-grid (`40`) | `0x9707c` |
| `3A`-`3C` | PV + battery off-grid (`C0`) | `0x9718c` |
| `3D` | PV charge + off-grid (`88`) | `0x972b7` |
| `3E` | PV off-grid (`80`) | `0x9741b` |
| `3F` | Fault (`01`): the fault dword is still set | `0x97613` |
| `40` | Programming (`02`) | `0x97627` |

No code was found for mode `60`. Conditions behind some codes 📖 (the condition names are ❓, matched to the
[18kPV DSP's](../docs/wiring/ARM-UART5-dongle/topics/operating-state.md) tests):

| code | condition |
|---|---|
| `01` | Standby: the checks before any mode decision haven't passed |
| `05` / `06` | Standby, grid good, no PV: the battery may not discharge / it may, but nothing asks for it |
| `0D` | Standby: AC charge is requested, but the battery may not charge and there is no PV |
| `10`-`15` | Standby, no grid: [dark start](#dark-start-what-blocks-off-grid-output) |
| `22` | PV charge, no grid: the battery may charge but not discharge, so no off-grid output |
| `2E` / `2F` | Battery on-grid: PV is usable / not usable |
| `34` / `35` | AC charge: PV is usable / not usable |
| `38` / `39` | Battery off-grid: PV is usable / not usable |

**Low byte: flags.**

| bit | meaning | set by |
|---|---|---|
| 0 | warning bit 24 (GFCI module fault on the 18kPV), removed from IR 62/63 | ARM ✅ |
| 1 | fault bit 22 (hardware over-current on the 18kPV), removed from IR 60/61 | ARM ✅ |
| 2-4 | the DSP's PWM trip inputs 1-3 at the most recent trip: `EPWM1_TZCBCFLG` for a cycle-by-cycle trip, `EPWM1_TZOSTFLG` for a one-shot trip. They stay on until the next trip or a DSP restart. Which current each input watches isn't traced | DSP 📖, ARM ✅ |
| 5 | fault bit 14 (bus short circuit on the 18kPV), removed from IR 60/61 | ARM ✅ |
| 6 | `0x2000ec70` = 1. No writer found, so probably always 0 | ARM ✅ |
| 7 | the ARM's AFCI link isn't answering (❓ from its pairing with warning bit 1) | ARM 📖 |

⚠️ **Bits 0, 1 and 5 are the only trace of those three events.** The ARM strips them before the fault and warning registers. If bit 1's or
bit 5's fault is the only one, it also sets IR 0 to Standby instead of Fault ✅.

**On a real FlexBOSS21 (FAAB-2727):** the mode ranges hold. In 7 days of Home Assistant history, 487 of 491 changes of the high byte matched the
working mode. A grid-off test on 2026-12-26 showed `3D`, `3B`, `24` and `31`, each in its own mode. Not seen yet: battery off-grid, PV off-grid
and fault. Of the flags only bit 2 was seen, always on, so their meanings are unchecked.

## Dark start: what blocks off-grid output

DSP `Para375` (`20260330`), run in upstream's Ghidra emulator on 2026-12-27, plus the ARM image. ✅ = run in the emulator, 📖 = read from the code, ❓ = inferred. Nothing here
is from a real unit. The emulator has no power stage, relays or second processor, so it shows what the firmware decides, not whether the hardware then starts. Addresses are DSP
word addresses unless they start with `0x08`.

**With no grid, the battery decides, not the sun ✅** (standby handler `0x962aa`; self-test passed, off-grid output on):

| battery may | PV | result | IR 6 high byte |
|---|---|---|---|
| discharge | either | off-grid output, once the soft start is done | `15` while waiting |
| charge only | yes | PV charge (IR 0 = `08`), **no output** | `22` |
| charge only | no | stays in standby | `14` |
| neither | no | stays in standby | `12` |
| neither | yes | stays in standby, **not even charging**, unless HR 110 b0 is on | `12` |
| neither | yes, and HR 110 b0 on | PV-only output, once the bus is up | `13` while waiting |

`01` is a self-test that hasn't passed. With off-grid output off, the codes are `10` (no PV) and `11` (PV, but the battery may not charge). HR 110 b0 is the setting for running
without a battery. It does nothing while the battery may still charge.

**What sets "may" (`0x907c6`) ✅.** The DSP runs this every 30 ms 📖, from a 1 ms timer ❓, which gives the times below.

- **Above the off-grid cut-off** (HR 100, never less than 40.0 V) it follows the ARM's two permissions, which come from the BMS. A silent BMS clears both 55 to 65 s after its last
  frame (Q77 below), which leads to code `12` with a healthy battery.
- **Below the cut-off** a permission to discharge that was already there lasts up to 3 minutes. If it is lost, by that limit or by the BMS, it comes back only after the battery
  has been **above 48.0 V for as long as it was below the cut-off**, up to 3 minutes. 41.0 or 47.0 V isn't enough.
- **Below 30.1 V for 7.5 s** the battery counts as missing. Discharge is off. Charge is then forced on for 7.5 minutes and off for 90 s, over and over, even when the BMS allows
  nothing. After the voltage is back it takes about 87 s until the BMS permissions count again.

**The dark start switch, HR 226 b8,** lets a unit with a low battery try its output. The ARM (`sub_08019500`) picks the moment 📖 and the DSP (`0x8e22f`) allows it ✅:

- During a trial the DSP lets the battery feed the loads **even when the BMS allows no discharge at all**, as long as the battery is above 40.0 V. ⚠️ That overrides the BMS's
  permission. The BMS can still open its own switch.
- The ARM starts a trial off-grid, with a low battery (SOC at or below HR 125 until 5 % above it, or voltage at or below HR 100 until 2.0 V above it; HR 179 b9 selects) and inside
  the window HR 238-239. A trial lasts 10 minutes. It goes on if a power, probably battery charge power ❓, was at least HR 240 × 100 W for more than half of the time. If not,
  the output goes off and the next trial is 30 minutes later.
- **The default window, 00:00-00:00, never matches.** So the switch alone starts no trial. 00:00-23:59 is the whole day.
- Without a GridBOSS it also needs hardware version 4 or higher, or HR 233 b4-7 = 2. With a GridBOSS it needs HR 226 b11-12 set: 1 worked in the emulator, 0 doesn't. On
  version 4 and higher a relay must report back as well.
- Not traced: which hardware version a FlexBOSS21 reports, and all conditions of the ARM's off-grid test.

**When a unit won't start,** read IR 0, IR 6, IR 95 and the battery voltage before changing anything. In decimal, IR 6's high byte is IR 6 divided by 256: `12` is 18, `14` is 20
and `22` is 34.

## IEEE 1547: frequency droop and ride-through are off by default

Run on 2026-12-27: App `FAAB-27xx_20260330` set up as a US unit, and DSP `Para375`. ✅ = run in the emulator, 📖 = read, ❓ = inferred. Not tested on a real unit or a grid simulator.

**What the two switches do**

| switch | off | on |
|---|---|---|
| HR 21 b1, over-frequency load reduction | no response to frequency at all: full output is still allowed at 61.19 Hz, right up to the 61.2 Hz trip ✅ | output falls above HR 115 and rises below HR 134, by 5 % droop at HR 136 = 20 ✅ (`0x8aa6a`, `0x8d64e`). From 8000 W on a 16 kW unit: 5547 W at 60.50 Hz, 2880 W at 61.00 Hz, 10453 W at 59.50 Hz |
| HR 21 b3, LVRT | the unit keeps feeding through a sag or swell until the trip time ends ✅ | below 120.0 V or above 264.0 V it stays connected but holds its output back ✅ (`0x88f47`), to 5 % of rated or less 📖 |

⚠️ **Droop on can leave the unit stuck,** with no PV and no AC charge, [below](#droop-can-leave-the-unit-stuck-in-battery-on-grid).

**The trips are the same either way ✅:** 2 s below 120 V, 21 s below 211.2 V, 13 s above 264 V, 0.16 s above 288 V. So LVRT off doesn't make these timed trips act early. A separate fast check can, [below](#grid-settings-in-detail).
Holding back is what the
standard calls momentary cessation. Category III asks for it below 0.5 and above 1.1 of nominal, which are the same 120 and 264 V ❓.

**What each US region loads ✅** (HR 203, from a unit with both switches off):

| HR 203 | name | droop (HR 21 b1) | LVRT (HR 21 b3) |
|---|---|---|---|
| 0, 1, 2 | UL 1741, HECO, Rule 21 | off | off |
| 5, 6 | LUMA, KIUC | **on** | off |
| 7 | New England | **on** | off |
| 10 | no US name found | off | off |

Writing region 0 leaves droop on if it was on. Writing region 1 turns it off.

**What the standard says.** NERC's [guideline](https://www.nerc.com/globalassets/who-we-are/standing-committees/rstc/spiderwg/guideline-ieee_1547-2018_bps_perspectives_postpubs.pdf) (note 86)
and [NRECA's guide](https://www.nlr.gov/media/docs/libraries/grid/guide-to-ieee-1547-2018-march-2019.pdf) say that 1547-2018 doesn't allow droop to be disabled, and NRECA says the same of
ride-through. High-frequency droop is required in every category, low-frequency droop in II and III. [Unitil's settings sheet](https://unitil.com/sites/default/files/2022-09/Default_IEEE1547-2018_Settings_Requirements_Issued.pdf)
lists droop as ON. The standard itself wasn't read.

**The certificate.** [Intertek's](https://bigbattery.com/wp-content/uploads/2024/11/EG4-FlexBoss21-COC.pdf) (report 240726072GZU-002, 2024-11-08) covers `IV-16000-HYB-AW-FX-` for UL 1741 with
SA and SB, IEEE 1547:2018 and 1547.1:2020. It gives no category, firmware version or tested settings.

So the model is certified and has the functions, but with droop off it doesn't do what 1547-2018 requires. For LVRT that depends on the certified category, which we don't know.

### Droop can leave the unit stuck in battery on-grid

Seen on a real unit on 2026-12-28 🔌, then traced and run on DSP `Para375` the same day. Upstream's quirk list doesn't have it. Other versions weren't checked.

**How it looks:** IR 0 = `10`, IR 6 high byte `35`, IR 144 low byte 50. No PV, no AC charge, about 100 W of discharge, no fault. Switching AC charge off and on doesn't help.

**Why:**

1. **A droop event stays on.** In modes `20` and `10` the droop function (`0x8d64e`) marks an event after a single pass at or above HR 115 (`0x11706`) or at or below HR 134
   (`0x11705`), rounded to 0.01 Hz: 60.04 and 59.96 Hz. It then doesn't compare the frequency again until the mode is neither `20` nor `10`, or droop is off ✅.
2. **At low charge power it turns charging into discharging.** The limit starts from the AC charge power at the event and moves 53 W per 0.01 Hz (16 kW, HR 136 = 20). After an event at
   60.04 Hz, being back at 60.00 Hz adds 213 W towards discharge. With 100 W of charging that crosses zero, sets a request (`0x11a58` b2-3 = 1) and the DSP goes from `20` straight to
   `10` ✅. With 8000 W it doesn't ✅.
3. **Mode `10` then looks at nothing else.** With that request on, its handler (`0x96a97`) skips the PV and AC charge checks and stores no code ✅. So `35` is left over from AC charge.
   Entering `10` or `20` keeps the request; standby and the PV modes `04`, `08` and `0C` clear it 📖 (`0x955e8`).

**Run in the emulator ✅,** 100 W of AC charge, 400 mains cycles at 60.00 Hz after the event:

| case | mode | code | output limit |
|---|---|---|---|
| no event, or droop off | `20` | `35` | not limited |
| one cycle at 60.04 Hz | **`10`** | **`35`** | 113 W, and 219 W at 59.98 Hz |
| then PV usable, AC charge request off, on again | `10` | `35` | 113 W |
| then droop off | leaves within 3 cycles | | not limited |
| one cycle at 59.95 Hz | `20` | `35` | 0 W |

**An event during normal discharge blocks the next AC charge ✅.** Emulator only. The battery feeds a 3 kW house load in mode `10`, then one cycle, then 60.00 Hz:

| after one cycle at | 60.04 Hz | 59.96 Hz |
|---|---|---|
| request set straight away | no | no |
| output | follows the load up to about 3.2 kW, even with a load of 8 kW | follows the load up to about 2.8 kW |
| AC charge asked for | `20` for a few cycles, then back to `10` with the request set | the same |
| PV after that | **doesn't start** | **doesn't start** |
| PV, if no AC charge was asked for first | starts (`14`), and the event is cleared | the same |

- **Why:** mode `20` doesn't clear the event, so the limit still starts from 3 kW of discharge, which sets the request at once.
- **The code stays `2F`,** the normal one, so it doesn't give this case away.
- **At 100 W of load,** one cycle at 59.96 Hz sends the unit into AC charge (`20`) that nobody asked for, code still `2F`. Neither an AC charge request nor PV then changed anything.
- **Not run:** soft start (taken as finished), the measured power (taken as the smaller of load and limit) and the DSP's other limits.

**On the real unit 🔌:** droop went on at 00:04. A 200 A AC charge ended at 02:09, and from 02:10:46 to 09:55 the unit was stuck, apart from a few seconds of AC charge now and then. 30 s of
standby ended it. The inverter digit of IR 144 was 5, which is the droop limit 📖 (`0x8be25`). Output followed the grid frequency, as droop would:

| grid (Hz) | 59.95 | 59.96 | 59.98 | 60.00 | 60.02 |
|---|---|---|---|---|---|
| output, median (W) | 231 | 226 | 171 | 96 | 92 |

**The output cap, the same evening 🔌:** in normal discharge (mode `10`, code `2F`), output stayed near 2.2 kW from about 17:10 while the house used more, and the grid supplied the rest: often
200-400 W, and up to 2.1 kW with a bigger load. HR 21 b1 went off at 18:56:27, without standby. The next reading, 5 s later, showed 0 W of import, and it stayed near 0 with the
battery giving up to 4.8 kW.

**Not shown:** the event itself, on the night of the 28th. The readings around 02:10 were 59.97-60.01 Hz, but about 10 s apart. After 08:00 the output was lower than the frequency explains.

**What to do**

- **Recover:** standby (HR 21 b9 off, then on) 🔌. HR 21 b1 off frees it in the emulator ✅, and ended the output cap on the real unit 🔌. Not tried on a real unit: b1 off while an AC charge is blocked, or switching it back on.
- **Detect:** steady grid import in mode `10` while the battery could give more, or IR 0 = `10` well after an AC charge window opened. Don't use IR 144: its low byte still read 50 almost an hour
  after droop went off 🔌, so 50 doesn't mean droop is limiting now. Code `35` isn't needed either: after normal discharge it is `2F`.
- **Avoid:** only droop off is sure to. HR 115/134 at 61.000/59.000 Hz ignore one cycle at 59.01-60.99 Hz, and AC charge then starts, but at 59.00 or 61.00 Hz the fault is back ✅.
  Not tried on a real unit. IEEE 1547-2018 asks for droop on, so check what your utility requires.

### Grid settings in detail

Run on 2026-12-28 on the same App and DSP, with the same marks.

**Fast grid-loss check, HR 21 b8 (seamless transfer).** With HR 21 b0 and b8 both on, `0x8e17d` flags the grid as lost on the first pass outside its window, without waiting for a trip time ✅.
The window is roughly 96-280 V RMS ❓ (the scaling is inferred), so a deep sag could end grid operation long before 2 s. With b8 off, it does nothing ✅. The defaults have b8 off.
The DSP also has a grid-loss detector (`0x11dc7` b0-1) and phase and frequency flags, which weren't run.

**HR 97 smooths the droop response.** It isn't a time in a fixed unit: each mains cycle moves the output by 1/(1 + HR 97/5) of what is left. Time to 90 % at 60 Hz ✅:

| HR 97 | 0 | 5 | 30 | 100 | 300 | 650 |
|---|---|---|---|---|---|---|
| seconds | 0.02 | 0.07 | 0.25 | 0.80 | **2.3** | 5.0 |

So 300 isn't 5 s. 0 means no smoothing, not "no droop". This is the DSP's power limit only, not the measured output.

**HR 63 is the soft-start ramp 📖** (`0x12b0f`, at `0x8bb48`), used while HR 21 b6 is on. Each mains cycle adds rated power × HR 63 / 3,000,000, so 1000 takes 50 s from zero to full at 60 Hz.
About 167 would give 300 s. HR 23/24 are the wait before connecting, not the ramp.

**What each region loads at 60 Hz ✅** (HR 91 = 60, then HR 203 written). HR 63 and HR 336 are 1000 in all of them:

| HR 203 | HR 23/24 (s) | HR 97 | HR 115 / 134 (Hz) | HR 136 |
|---|---|---|---|---|
| 0 | 300 | 300 | 60.036 / 59.964 | 20 |
| 1 | 300 | 30 | 60.036 / 59.964 | 25 |
| 2 | 300 | **0** | **60.040 / 59.960** | 20 |
| 5 | 300 | 0 | 61.200 / 58.200 | 20 |
| 6 | 300 | 5 | 60.040 / 59.960 | 25 |
| 7 | 20 | 300 | 60.036 / 59.964 | 20 |
| 10 | 180 | 0 | 60.240 / 59.760 | 18 |

**When the table (`0x080268cc`) is loaded again 📖:** a write to HR 203, HR 91 or HR 205, a factory reset, a detected grid frequency that doesn't match HR 91, and a start-up where the saved settings are blank or fail
their check. A normal restart or update with valid settings keeps them. Start-up only converts the old 0.01 Hz droop limits (`0x08028a94`): 6004/5996 became 60040/59960 ✅. So a region 0 unit with 60.04/59.96 and
HR 97 = 0 has values kept from older firmware or from region 2 ❓.

**With a GridBOSS, both devices trip, and the inverter is set to be second.** While the CAN link is up (`0x11ec5` b3), the DSP moves its own limits outward by 10 V and 0.10 Hz ✅ (`0x88f47`, `0x8967e`):

| state | low / high voltage trip | low / high frequency trip |
|---|---|---|
| no GridBOSS | 211.2 / 264.0 V | 58.50 / 61.20 Hz |
| GridBOSS linked, on grid | 201.2 / 274.0 V | 58.40 / 61.30 Hz |
| GridBOSS reports off-grid | none | none |
| link lost after that (Q55) | **none** | **none** |

- The margin is added to every voltage and frequency limit. It is fixed, and the trip times don't change 📖.
- The reconnect wait comes from the GridBOSS then: the DSP skips its own and copies the GridBOSS's grid flag 📖.
- The GridBOSS trips on its own HR 29-53 and has its own HR 24, so set both devices to the same limits. If the GridBOSS's are wider by more than the margin, the inverter trips first.
- **Q55 is present ✅:** the lost-link clean-up (`0x9833e`) clears `0x11ec5` b3, but not b6, so the trips stay off. They come back when a GridBOSS frame clears b6.

## Status words: IR 105, 146-152, 174 and 180-185

The Modbus PDF calls IR 146-152 arc levels, IR 105 a BMS update state and IR 180-185 per-phase power. On this image only IR 152 and the two lowest bits of IR 105 fit their names. Our 18kPV data has
IR 105, 146-152 and 174 as unconfirmed and doesn't list IR 180-185, so these may hold for FAAB-1Bxx too.

✅ here means a change to the RAM behind the register showed up in the emulated read. The meanings come from the code 📖 unless noted.

| register | served from | what it is |
|---|---|---|
| IR 105 | five values added together | battery firmware update state and other flags, [below](#ir-105-bit-by-bit) ✅ |
| IR 146 | `0x2000eb34` ✅ | a word from the DSP. The [XR 60](../docs/wiring/ARM-UART5-dongle/topics/arc-fault.md) has a generator relay change count here ❓ |
| IR 147 | `0x2000ec52` ✅ | a byte from the DSP, not identified. 🔌 0 |
| IR 148 | `0x2000ec73` low byte ✅, `0x2000ec74` high byte | two bytes from the DSP, on the XR 60 a relay-open and a grid-reject reason ❓. 🔌 the high byte changed from 3 to 5 at one grid-off test and from 5 to 3 at another, which fits |
| IR 149 | `0x2000e838` ✅ | flags set by the update code at `0x080369a0`-`0x08036b9a`: bits 0-4 and 5-9 are pairs for five cases, as in the XR 60's battery firmware update result (done, failed) |
| IR 150 | `0x2000e83c` | flags set by the start-up and DSP update code. Not decoded |
| IR 151 | `0x2000eb30` | over-current trip count ([docs/68](../docs/68-ocp-trip-counter.md)) |
| IR 152 | `0x2000e562` | **maximum arc level CH4**, from the arc-fault board, with its two bytes swapped ✅: `0x0144` in the board's reply reads as `0x4401`. The XR 60 has an event counter here |
| IR 174 | `0x2000e564` ✅ | how often the ARM gave up sending its settings to the DSP after 8 tries (`0x08058412`), as on the XR 60 |
| IR 180-184 | `0x2000e570`-`0x2000e578` | working values that a routine at `0x0803c280`-`0x0803c4b0` stores: IR 180 is a small flag byte, IR 181-183 are values divided by 10. It looks like a meter calibration ❓. IR 184's writer wasn't found |
| IR 185 | `0x2000ec5e` low byte, `0x2000ec5d` high byte ✅ | **fan speed in %**, from which the ARM sets all four TIM1 PWM channels (`0x0801d30c`), and more fan-stuck flags |

The arc-fault parser (`0x08014b3a`) stores all four channels' arc and maximum arc levels, but only the CH4 maximum reaches Modbus ✅. IR 147 and 148 load
the CH3 and CH4 arc levels and then overwrite them with the DSP bytes 📖.

### IR 105, bit by bit

| bits | served from | what it is |
|---|---|---|
| 0-1 | `0x2000ec7d` | **battery firmware update over CAN**, with the Modbus PDF's codes: 1 upgrading, 2 successful, 3 failed ✅. 0 means none since boot, as no code was found that sets it back to 0 |
| 2 | `0x2000e971` b4 | set and cleared by the generator logic 📖 (`0x0801c8f0`), not named |
| 3 | `0x2000ec6d` | the generator logic wants the generator running 📖 |
| 4 | `0x20000191` | input pin PC7 ✅, read once at start-up (`0x0803fa9c`). It also picks the external flash addresses 📖 |
| 8-15 | `0x2000ec5c` | fan-stuck flags, which raise warning bit 9 📖 |

- **Mask it.** The whole register idles at `0x0010` in emulation, so comparing it with 1, 2 or 3 never matches.
- **Checked ✅** by giving the update routine (`0x0802c664`) battery replies: a good block reply gives `0x0011`, the last one `0x0012` and a bad one `0x0013`. No real update was seen.
- **Only lithium brands 1 and 6** reach that routine 📖 (`0x0802f5e4`), while the transfer state `0x2000ec57` is 8.
- **3 may not be final:** the routine starts over after a failure, up to about 1000 times 📖.

## Battery status, IR 85-95

Our 18kPV data lists these as not served, and so did an earlier version of this note. They're copied through a temporary array on the stack (filled at
`0x0805d0ba`-`0x0805d348`), which a trace of RAM reads misses. The 18kPV's FAAB-1Bxx could have been misread the same way. We don't have that image here to check.

With lithium brand 0, 1, 2, 5, 6, 18 or 19 and CAN ✅ (battery frames run through the image's own CAN task):

| register | content |
|---|---|
| IR 85-89 | 0 in these runs |
| IR 90 | battery frame `0x35C`, byte 0, unchanged |
| IR 91-94 | battery frame `0x359`, bytes 0-3: protection, then alarm bits |
| IR 95 | the ARM's summary of `0x35C` byte 0 (`0x2000c184` + `0xe5`), one bit per request |

| `0x35C` byte 0 | IR 95 |
|---|---|
| bit 7, charge allowed | `0x01` |
| bit 6, discharge allowed | `0x02` |
| bit 5 or 4, force charge | `0x10` |
| bit 3, full charge request | `0x20` |

The bit names are the usual ones for this frame, not from this image. 🔌 A real unit on brand 1 reads IR 90 = 192 (`0xC0`) and IR 95 = 3: both allowed.

- **Other brands ✅:** 8, 14 and 22 leave IR 85-94 at 0. Brand 20 fills IR 85, 86, 88 and 89 instead. Brand 21 fills IR 85-92 from other frames.
- **IR 90 with RS-485** comes from `0x2000c184` + `0x94` 📖 (inferred: `0x2000ec60` marks RS-485).
- **IR 95 📖** comes from `0x2000ec42` while `0x2000ec3a` is 1 (❓ a parallel slave using the master's battery data), and from the inverter's own flags on brands 30 and 31.

## Bug: too many `0x305` replies can block the per-pack poll

An inverter firmware bug on the battery CAN bus. Upstream's quirk list doesn't have it, and other versions weren't checked. Read in the code 📖 and matched to CAN captures 🔌, not run in emulation.

- **What:** the inverter queues one `0x305` for every battery status frame, so six per block 📖 (`0x0802f268`). About three get out 🔌, as CAN has three send mailboxes. If they are full when
  the 60 s poll for per-pack data (`0x405`) is due, that poll is dropped. The sender ignores the failure and waits another 60 s 📖 (`0x08012a2c`, `0x0802fcca`).
- **Expected:** a failed `0x405` is tried again soon. And about one `0x305` a second, as in the [Pylontech versions we read](#against-the-pylontech-can-protocol). They don't forbid more, so
  the rate alone is a timing mismatch. The lost poll is the bug.
- **Effect:** the timers drift slowly, so polls stay lost for 35-40 minutes at a time (34 in a row in one capture 🔌), and the per-pack registers (IR 5000 and up) get no new data. The
  extra replies do no other harm that we know of.
- **The battery's share:** Z02T05 sends two status blocks a second where the protocol has one, so they collide more often. Z02T06 sends one.
- **Not Pylontech:** `0x405` and its `0x4xx` replies are an EG4/LuxPower extension to the protocol, and are in no version we read. We know of no public document for them.

Timing, captures and what to do in a battery emulator: [battery notes](battery-lp4v2-z02t05-z02t06.md#why-the-inverter-can-go-quiet-faab-2727).

### Against the Pylontech CAN protocol

No version we read asks for a `0x305` per battery frame. Checked 2026-12-29 against the documents themselves:

| Version read | `0x305` from the inverter | `0x307` | `0x405` |
|---|---|---|---|
| Low voltage [V1.2](https://akkudoktor.net/uploads/short-url/oLZIl9bFdMC1doN4OnIvXbazHMl.pdf) (2018-04-08) | every second, all zeros | no | no |
| Low voltage [V1.3](https://www.photovoltaikforum.com/core/file-download/485333/) (2019-07-02) | every second, all zeros | no | no |
| Low voltage [V2.0.6](https://www.basenpower.com/wp-content/uploads/2026/07/Pylon-CAN-bus-protocol.pdf) (2022-05-10) | every second, all zeros, but optional: suggested for US2000/US3000 before V2.4 | yes, with `0x305`, to start the extra frames (`0x35A`, `0x372`-`0x377`, `0x379`) | no |
| High voltage [V1.18](https://community.openenergymonitor.org/uploads/short-url/sBX6QxEzQxjwom7b1LZWEBo6jaF.pdf) (undated) | not used. A different protocol: 29-bit ids, polled with `0x4200` | no | no |

**Not read,** as we got no copy (a forum post mentions 2.0.5, but the page would not load): low voltage 1.0, 1.1, 1.4, the 2019-12-23 beta, 1.5 (cancelled after 2.0), 1.6, 1.7, 2.0, 2.0.1, 2.0.2, 2.0.3, 2.0.4 and 2.0.5, and high voltage
1.00 to 1.17. We saw only their lines in the change tables of V2.0.6 and V1.18 (dates above are from there too). Their English text mentions no reply per frame, but not every line has any.

What each battery brand (HR 0 b10-14) does on FAAB-2727 📖. Names are from the LXP-LB-US 12K manual, and other models' lists differ:

| Brand | `0x305` | Other requests | Closest version |
|---|---|---|---|
| 0 Standard/Zetara/EG4, 5 GSL1, 18 Fortress, 19 Sunwoda | one per status frame (`0x0802c4fa`) | none found | V1.2/V1.3, with the wrong timing |
| 1 HINAESS (EG4's manual: EG4), 6 Lux Protocol | the same | `0x405` every 600 passes, about 60 s (`0x0802dfbc`) | V1.2/V1.3 with the wrong timing, plus `0x405` |
| 2 Pylontech/UZ Energy | one per frame, `0x305` and `0x307` in turn, both all zeros (`0x0802bbda`) | `0x307` | V2.0.6, with the wrong timing |
| 8 | the same code as brand 2 | not checked | not checked |
| 14 | one per frame (`0x0802d41c`) | not checked | not checked |
| 20, 21 | every 10 passes, about 1 s (`0x0802d47c`, `0x0802da3c`) | not checked | the right timing, but the rest looks like other protocols ❓ |

- The per-frame brands have no timer as well: the replies are the only `0x305`s they send.
- Brands 1 and 6 are Pylontech V1.x plus the EG4/LuxPower `0x405` extension. Brand 2 is the closest to plain Pylontech.
- Only brands 1 and 6 can lose the `0x405` poll, as no other brand sends it.

## The screen's Data › Other page, by register

From EG4's FlexBOSS screen files, LCD V25 ([public download](https://eg4electronics.com/wp-content/uploads/2026/04/FlexBOSS-Screen-Kit-LCD-Firmware.zip), sha256 `06ed0901…`). On this image
the OCP count in the third row is IR 151 📖, from VP `5080`; the 18kPV's `FAAB-1Bxx` has it at IR 67.

Labels from the page image, slots from its `14ShowFile.bin`, sources from the ARM's screen-buffer routine 📖, register bytes ✅.
Codes with two decimal digits hold two reasons in one byte. No code list was found.

| row | first value | second value |
|---|---|---|
| `T0/T1` | IR 64 | IR 65 |
| `T2/T3` | IR 66 | IR 108 |
| `OCP/Grid OnOff Cnt` | IR 151 | IR 14 |
| `ExitReason1/2` | IR 21 | IR 22 |
| `InnerFlag/Run Trace` | IR 6 low byte, bits 2-4 moved down to 0-2 | IR 6 high byte |
| `NoDis/chgReason` | IR 13 low byte, ones digit | IR 13 low byte, tens digit |
| `Dis/chg LimitReason` | IR 144 high byte, tens digit | IR 144 high byte, ones digit |
| `Dis/chg CurrLimit` (A) | IR 143 low byte | IR 143 high byte |
| `Inv/Rec LimitReason` | IR 144 low byte, tens digit | IR 144 low byte, ones digit |
| `Inv/Rec CurrLimit` (A) | IR 142 low byte | IR 142 high byte |

## Where the Modbus code is

| what | address |
|---|---|
| IR / HR serializer | `0x0805c61c` / `0x0805e73c`, buffer `0x20009dbc` |
| func 03 handler, plain / dongle frame | `0x08042510` / `0x08042c58` |
| func 04 handler, plain / dongle frame | `0x08042e10` / `0x08042f80` |
| writes: func 06 and 0x16, and plain func 0x10 | `0x08044440` |
| writes: dongle-frame func 0x10 | `0x08043468` |
| settings in RAM | from `0x2000d488` |

## Upstream's 18kPV findings, checked on this image

Upstream ran most of its 18kPV quirks ([docs/31](../docs/31-factory-quirks.md)) on other versions. These were repeated on `FAAB-27xx_20260330_App` on 2026-12-28, set up as a US unit with
rating code 8 and battery brand 1. None of this section is from a real unit.

| quirk | on FAAB-2727 |
|---|---|
| Q53 generator behind a GridBOSS | **Present** (`0x080518d8`) 📖: when the DSP starts to report the generator and HR 226 b10 is on, HR 27/28, 42/43, 46/47 and 50/51 become 45.00/65.00 Hz ✅ (block run on its own) and HR 67 becomes 100 📖. The generator's end (`0x0805193e`) restores nothing. The block changes nothing else in RAM and doesn't ask for a save ✅, so a restart should undo it ❓, unless another setting was saved meanwhile |
| Q54 Micro-grid (HR 110 b2) on, then off | **Present for the limits** ✅: the same eight go to 45/65 Hz and stay there. HR 21 didn't change. Upstream sees that at the next restart, which wasn't run here |
| Q57 unlisted grid codes | A US unit refuses them ✅. It takes only HR 203 = 0, 1, 2, 5, 6, 7 and 10 |
| Q58 HR 0 written alone with func 0x10 | **Present** ✅: HR 1 gets the frame's CRC, or the write is refused. HR 1 b3 (US) and b8 kept their values |
| Q66 factory reset (HR 11 = 2) | **Present** ✅: HR 179 b12, PV arc-fault detection, is off afterwards |
| Q72 reads inside HR 500-723 | **Present** ✅, [above](#weekly-schedule-hr-500-723) |
| Q73 read from HR 248 | **Present** ✅, only with HR 1 b1-2 = 1: no reply. A read from 247 answers |
| Q74 read across register 5000 | **Present** ✅, in both kinds of frame: the last reply's data, without an error |
| Q77 battery silent | **Present** ✅ on brand 1: SOC, voltage, current and limits stay for good. IR 62 b0 comes on and IR 95 goes to 0 between 55 and 65 s |
| Q83 refused func 0x10 | HR 65-67 with a bad last value: nothing stored ✅. The clock wasn't tried |
| Q90 house load | **Same structure** 📖: IR 114 and 153 are worked out only in `sub_080327a0`, which only the screen task calls, for some pages. Which pages wasn't found |
| Q91 GridBOSS bit | **Present** in parts: a 0 is taken ✅, and the DSP parser sets the bit again 📖 |
| Q95 arc board lost | **Present** 📖 (`0x08015040`): IR 6 b7 and the warning are set only while a factory-test variable is on |
| Q110 new battery brand | **Present** ✅: brand 1 to 2 kept every value for the 5 s tried |
| Q111 one frame kind missing | **Partly different** ✅: with no `0x355` for 75 s the SOC stayed, with no IR 62 b0. The run also had IR 62 = `0x288`, but so did total silence, so it isn't a sign of this |
| Q113 SOC above 100 | **Present** ✅: 101 and 200 come through unchanged |
| Q118 writing the present value | **Different** ✅: HR 203 and 205 ask for a restart even with the same value. **HR 0 doesn't**, nor does a new battery brand or type. Changing HR 0 b0 does |

Q55 is present too, [above](#grid-settings-in-detail). Not checked: the other quirks in the DSP (Q56, Q60, Q64, Q78, Q86, Q89).

**Against the real unit 🔌:** what we saw agrees with upstream on IR 67 (5), IR 151, IR 147 (0), IR 148's high byte (a code for why the grid isn't accepted), HR 67 up to 101, the five CT
ratios, HR 179 b9-10 and battery backup setting HR 67 to 100.

## Reproduce

    python3 snarfattack/tools/reg_ram_trace_faab27.py hr 200 256

The range comparison, write, weekly-table and gating checks used throwaway scripts that aren't in the repo. They write one register at a time through the image's own handler
and read it back. The boot routine `sub_08027f04` must run first, or HR 66, 74 and 82 refuse every value. Images and hashes: [image table](notes-on-their-pages.md#faab-2727-images).

The stuck droop event: `python3 snarfattack/tools/droop_latch_faab27.py` for AC charge, with `discharge` for the 3 kW case, under a minute each, with a Ghidra project of `Para375` ([setup](../docs/56-6000xp-dsp-ingest-vs-12000xp.md#ghidra-setup-used)).

## Open

1. Read HR 115 and HR 134 on a real unit. A 60 Hz unit should show five digits in HR 115, such as 60250.
2. Run the same comparison on an image between 1B and 27, to date each change.
3. Read the weekly forced discharge and peak shaving tables on a real unit. That needs a dongle-frame read.
4. Trace the 🟡 bits of HR 226 and 233.
5. On a real unit, compare IR 185's low byte with the fans' speed.
6. Compare the DSP images with `fAAB-xx1C`. Only the parts behind IR 6, 14 and 151 were read.
7. On a real unit, read HR 27, 28, 42, 43, 46, 47, 50 and 51 before and after a generator run (Q53). 45.00/65.00 afterwards means the grid limits are open.
8. On a real unit, see whether IR 114 stands still while the screen is on a settings page (Q90).
9. On a real unit that won't start off-grid, or in a planned test, compare IR 6 with the [dark start table](#dark-start-what-blocks-off-grid-output).
10. On a real unit, read HR 21: is b8 (seamless transfer) on? That decides whether a deep sag can end grid operation before the trip time.
11. Ask EG4 which category the FlexBOSS21 is certified to, and with which settings of HR 21 b1 and b3.
12. On a real unit stuck in mode `10` with code `35` or `2F`, see whether HR 21 b1 off, then on, lets AC charge and PV start without standby (off did end the output cap). Then report the fault to EG4.
13. Report the [dropped `0x405` poll](#bug-too-many-0x305-replies-can-block-the-per-pack-poll) to EG4.
