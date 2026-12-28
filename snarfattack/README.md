# My work

Everything here is mine. It adds to the upstream project (jsharkey/lxp-firmware) without editing any of its files, so `git pull` never conflicts with it.

| file | what it is |
|---|---|
| [flexboss21-faab-2727.md](flexboss21-faab-2727.md) | What FAAB-2727 does differently on a FlexBOSS21 |
| [notes-on-their-pages.md](notes-on-their-pages.md) | Short additions and corrections to upstream pages, by page |
| [battery-lp4v2-z02t05-z02t06.md](battery-lp4v2-z02t05-z02t06.md) | EG4 LifePower4 V2 communications firmware: Z02T05 against Z02T06 |
| [battery-lp4v2-s02t34.md](battery-lp4v2-s02t34.md) | EG4 LifePower4 V2 battery-management firmware: balancing and full-charge logic in S02T34 |
| [tools/reg_ram_trace_faab27.py](tools/reg_ram_trace_faab27.py) | Upstream's register tracer, taught about FAAB-27 |
| [tools/droop_latch_faab27.py](tools/droop_latch_faab27.py) | Runs the FAAB-2727 DSP into the stuck droop state, in Ghidra's emulator |
| [tools/battery/](tools/battery) | Scripts that compare the two communications images, and a disassembler for S02T34 |

## Rules

- Never edit a file outside this folder. To correct one of theirs, add it to `notes-on-their-pages.md`.
- Everything is on one branch, `main`. My fork's `main` is upstream's `main` plus this folder.
- `origin` is upstream (jsharkey) and `fork` is mine. A plain `git push` goes to `fork`; never push to `origin`.

## Commands

Get upstream's latest, then update my fork:

    git pull --no-rebase --no-edit origin main
    git push fork main

Save and back up my work:

    git add snarfattack
    git commit -m "what changed"
    git push fork main

## On a new PC

    git clone https://github.com/snarfattack/lxp-firmware.git
    cd lxp-firmware
    git remote rename origin fork
    git remote add origin https://github.com/jsharkey/lxp-firmware.git
