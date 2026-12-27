# Notes on upstream pages

What I'd add to each upstream page. Details and evidence are in [flexboss21-faab-2727.md](flexboss21-faab-2727.md). Carried over on 2026-12-27; upstream may have
changed a page since.

| upstream page | my note |
|---|---|
| [docs/65](../docs/65-monitor-center-working-mode.md), the 18kPV's weekly schedule ("We know no registers for it") | It is HR 500-723 on FAAB-2727 ([format](flexboss21-faab-2727.md#weekly-schedule-hr-500-723)). Other versions weren't checked. |
| [battery-setup](../docs/wiring/ARM-UART5-dongle/topics/battery-setup.md), HR 132-143 | On FAAB-2727, HR 134 is in 0.001 Hz (0-60000), while HR 135 stays in 0.01 Hz ([details](flexboss21-faab-2727.md#same-register-different-meaning-or-unit)). |
| [discharge-limits](../docs/wiring/ARM-UART5-dongle/topics/discharge-limits.md), writes | On FAAB-2727, HR 115 is in 0.001 Hz, default 50250, while HR 124 stays in 0.01 Hz. The page's 5001-5199 range is for FAAB-1Bxx. |
| [function-switches](../docs/wiring/ARM-UART5-dongle/topics/function-switches.md), CT ratio (HR 110 bits 5-6) | A FlexBOSS21 on FAAB-2727 has five values, with bits 12-13 as the code's upper half. |
| [grid](../docs/wiring/ARM-UART5-dongle/topics/grid.md), newer grid codes (HR 203 = 7, HR 205 = 5) | In emulation FAAB-2727 takes both with HR 1 bit 3 set ([write limits](flexboss21-faab-2727.md#different-write-limits)). |
| [schedules](../docs/wiring/ARM-UART5-dongle/topics/schedules.md), writes on the 18kPV | FAAB-2727 also has a weekly schedule, HR 500-723, set apart from the daily windows. HR 233 bit 3 is said to switch to it (name from pylxpweb). |
| [battery-packs](../docs/wiring/ARM-UART5-dongle/topics/battery-packs.md), IR 5016 and 5017 | Count or number, depending on battery firmware ([details](battery-lp4v2-z02t05-z02t06.md)). |
| [battery-packs](../docs/wiring/ARM-UART5-dongle/topics/battery-packs.md), IR 5018 | With Z02T05 every pack shows the master's version, not its own. |
| [tools/perpack_fields.py](../tools/perpack_fields.py) | It replaces the cell and sensor lookups with stubs, so it doesn't test what those bytes mean. |

## FAAB-27: weekly schedule reads return the wrong registers

This was "Q48" on my branch. Upstream now uses Q48 for something else.

- **Area:** Modbus function 3 on `FAAB-27xx_20260330_App`.
- **Observed** (emulated, table seeded with its own register numbers): the HR serializer `sub_0805e73c` fills one page of 112 registers, 500-611 or
  612-723, always from the start of its buffer. The plain handler `sub_08042510` indexes that buffer from 500, so 500-611 read
  correctly and **612-723 always read 0**. The dongle-frame handler `sub_08042c58` adds no offset at all, so a read of 556 returns 500 and up.
- **Expected:** the registers that were asked for.
- **For a client:** trust plain reads of 500-611, and dongle-frame reads that start at 500 or 612.
- **Status:** 612-723 is confirmed in emulation only. On a real FlexBOSS21, plain reads of 500-611 returned what was set on EG4's website.

## FAAB-2727 images

Three images, fetched from EG4's local-update list (records 252-254) on 2026-12-23. The flat files are padded with `0xFF`.

| file | md5 (flat .bin) | what |
|---|---|---|
| `reference/FAAB-27xx_20260330_App.bin` | `49f19a27014d74ca56d768daf1b03c87` | ARM com. App vectors at **`0x08010000`**, flat from `0x08000000` |
| `reference/DSP075_FAAB-xx27_Para075_20260330.bin` | `261d9fea6904825dabda00a2220970b8` | C28x DSP, word base `0x80000` |
| `reference/DSP375_fAAB-xx27_Para375_20260330.bin` | `8fa1f21cda731d682e76af14ff119685` | C28x DSP, word base `0x80000` |

Words in the two DSP files are byte-swapped: swap each pair before importing. Only the mode logic and telemetry page 5 have been read. The server also sends a
`crc32`, but no common CRC-32 variant reproduces it, so it wasn't used as a check. No `FAAB-1Bxx` address transfers to the ARM image.
