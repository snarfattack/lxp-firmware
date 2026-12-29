# EG4 LifePower4 V2: Z02T05 against Z02T06

What changed in the **communications chip's** firmware. Read in the code on 2026-12-27; nothing was run. 🔌 = matches readings from a real 12-pack stack on Z02T05.

- **Z02T05:** the RS485 image in EG4's `LifePower4-48V-v2-Firmware.zip`. **Z02T06:** the RS485 image in EG4's "Not for Auto Addressing" download.
- The app starts at file offset `0x10000` and is linked at `0x20000`. Addresses here are linked addresses. The first 64 KB (bootloader) is identical.
- Each pack also has a battery-management chip with its own firmware (`S02T34`, a PIC18 image). See [battery-lp4v2-s02t34.md](battery-lp4v2-s02t34.md): it has the balancing and
  the protection thresholds. The E-stop is probably its RA4 input (not proven).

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

## Two status blocks a second, and the restarted 0x405 burst

Z02T05 has no tasks: one main loop (`0x288c4`), with software timers polled at its end (`0x28be8`). One flag, `0x1fff80f8`, means "send the
status block" (`0x359`, `0x351`, `0x355`, `0x356`, `0x35c`, `0x35e`). Two things set it, each about once a second:

| trigger | set by | during a `0x405` burst |
|---|---|---|
| A | the 1000 ms `CanTxTimer` (`0x21ff4`) | stopped, then restarted from the end of the burst |
| B | each reply from the battery chip (`0x298ec` calls `0x2c848`), polled by the 1000 ms `BmsTimer`. Not with CAN protocol setting 6 | **not stopped** |

- Neither handles `0x405`. The receive code does (`0x23254`): it stops A, sets the frame count to `0xe0` and starts the burst.
- 🔌 **The second burst is trigger B.** Status block and burst share one buffer (`0x1fff8ff0`) and one send index (`0x1fff80ec`). B sets the index
  back to 0 while the count is still `0xe0`, so the burst starts again from its first frame.
- 🔌 **The odd first `0x400`:** B's `0x359` data under the burst's id. `0C` = 12 packs, `B0 04` = 1200 Ah. The status code never writes byte 7, so
  `C0` is left over from the burst. The burst is rebuilt on every loop pass, so only that one frame should be wrong.
- That bad frame comes after the good one, so pack 1's capacity and alarm words should stay wrong in the inverter until the next burst.
- 🔌 **A does restart when the burst ends. The end is about 22 ms after the poll** (capture c7, 2026-12-27). A's next block came
  1018.9 and 1022.2 ms after the two answered polls. 84 full frames need at least 18.6 ms at 500 kbit/s, before stuffing bits.
- 🔌 **Same in normal running** (two captures): A's blocks came 1032.0 and 1033.2 ms after the poll, then every second. The blocks at 467.9 and
  433.2 ms carried on regardless of the poll, so they are B.
- **Frame times in the captures can be late.** The sniffer stamps a frame when ESPHome handles it, not when it arrives, and logs and publishes
  each changed frame first. In c7, 1487 of 2999 gaps are shorter than a frame can be, so frames were waiting in the queue. Don't read
  burst lengths from these captures. Later blocks from A read either 22 or 33 ms after the poll's phase.
- This probably explains two blocks 25 ms apart too: B restarts the burst, the full burst runs about 22 ms, then A restarts.
- **Z02T06:** trigger B is an empty function (`0x2ca18`), so one block a second and nothing to restart the burst. The shared buffer is still
  there. Frames are now more than 10 ms apart (`0x2337c`), so 84 frames take at least 0.9 s.

### Why the inverter can go quiet (FAAB-2727)

An inverter firmware bug, summed up in the [FAAB-2727 notes](flexboss21-faab-2727.md#bug-too-many-0x305-replies-can-block-the-per-pack-poll). The details:

- The battery-CAN pass (`0x0802f268`) runs 100 ms after the last one finished. For each status frame it queues one `0x305`, so six per block.
- It counts 600 passes, about 60 s, resets the count, then sends `0x405` (`0x0802fcca`), in the same pass and after the `0x305`s.
- The CAN send (`0x08012a2c`) has three mailboxes. If all are full it drops the frame, and the `0x405` sender ignores that. The next try is
  another 600 passes later.
- 🔌 `0x305` groups are nearly always 3 frames for a 6-frame block (930 of 959 groups), which fits the three mailboxes.
- So a poll that falls in the same pass as a status block is lost. Both repeat at nearly fixed times, so it stays lost until they drift apart.
- 🔌 **Seen live** (c7): a poll was due at 24148.9 ms, 60 s before the first answered one. No poll came, and a full group of three `0x305`s
  started within 0.1 ms of that time. At both answered polls the nearest group before was 98-99 ms earlier, one pass away.
- 🔌 The drift is about 3.6 ms a minute (1000 ms in a 4 h 37 min cycle). One block then takes about 28 minutes to cross a 100 ms pass. Two
  blocks 25-34 ms apart take 35-37 minutes, close to the 40 or so seen.
- Other things that hold `0x405` back: battery brand not 1 or 6, a battery update running, or `0x300` / `0x501`-`0x505` being sent instead.
  🔌 No `0x300` or `0x501`-`0x505` was seen in the capture across the changeover (2026-12-27, 11:23:20 to about 11:24:45).
- 🔌 **Entry into the gap fits.** The first block came 28.3, 10.3, 18.8 and 0.1 ms after the last four captured polls (last answered 11:20:49.9).
  By 11:23 it came just before a pass, and at 11:35 about 57 ms before. That is about 4 ms a minute.
- 🔌 **The count keeps running through the gaps:** 60.000 s a poll over 20 polls, and nearly the same second a day apart (:46, then :49.9).
  The code pauses the count while a hold-back condition is true, so this argues against those as the cause.
- 🔌 **The return fits too.** Predicted 11:52-11:56, seen at 11:55:50.07, after 34 misses in a row on an unbroken 60 s schedule.
- **For anything that sends status frames in the battery's place:** send one per 100 ms or slower. Two per pass should still leave a
  mailbox free, but two sent together every 100 ms can put four in one pass if the timing slips. From the code, not tested. Upstream YamBMS
  already sends one per 100 ms (as reported, its code wasn't checked here).

## Before updating

Check that the file is for your packs' addressing type, and update all packs together: mixed versions weren't examined.

## Reproduce

    python snarfattack/tools/battery/fd2.py                 # compare the two images; writes fd2.pkl
    python snarfattack/tools/battery/show.py d:2cd00        # diff a function (Z02T05 address)
    python snarfattack/tools/battery/show.py 5:2cf70 6:29364  # list functions: 5 = Z02T05, 6 = Z02T06
    python snarfattack/tools/battery/xref.py 6:0x1fff8053   # who uses a literal

They need `pip install capstone`. Set `LP4V2_T05` and `LP4V2_T06` to the two `.bin` files.
