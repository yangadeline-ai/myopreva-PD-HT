# CUTTER-KX5-390C — protocol, findings and next steps

Working notes from bringing up the cutter with the MyoPREVA Cutter app. The cutter is a
clone of the **X390C** platform (same board sold as Mycut / Cuyi / KROMIKA / YINGHE /
Cutting Plotter / T-CUT X390C). Everything below is taken from the vendor's own SignMaster
software profile (`ccdmm_com_base.dat`) plus live testing on the real machine.

## 1. Confirmed facts

- **PC side is fine.** FTDI USB-serial adapter (VID 0403 / PID 6001), driver installed,
  the cutter enumerates on COM9.
- **Serial settings (confirmed live):** `38400` baud, **hardware RTS/CTS** flow control,
  8 data bits, no parity, 1 stop bit. The cutter reacts within seconds at these settings
  and completely ignores the old 9600/no-flow default.
- **Scale:** 40 plotter units per mm on **both** axes (`XU=40`, `YU=40`). The app already
  uses this. 0.025 mm command resolution.
- **No mirror or axis swap** in the base profile (`MR=0`, `LR=0`, `PR=0`).

## 2. The vendor's exact command protocol (X390C / ccdmm_com_base)

| Role | String |
|------|--------|
| Arm / begin job | `JKARMS;IN;` |
| Job header | `IN;PA;` + force + speed, i.e. `IN;PA;FS<force>;VS<speed>;` |
| Move (pen up) | `PU<x>,<y>;` |
| Cut segment | `PU<x>,<y>;PD<x>,<y>;PU;` |
| End of plot | `PU0,0;PG;`  ← returns to origin **and advances/ejects the media** |
| Force command | `FS<n>;`  (force group range 0–800, vendor default 200) |
| Speed command | `VS<n>;`  (speed group range 0–1000, vendor default 60) |
| Feed / page advance | `PG;` |

Key point: **`JKARMS;` arms the motors.** Without it the carriage servo can stay
disengaged. `PA` puts the cutter in plot-absolute mode. `PG` is a deliberate
page-advance that presents/ejects the finished piece — fine on a roll, but it pushes a
small 110 mm film sheet all the way out.

The `CM=JK_SCAN=…CCD…` line is camera registration-mark contour cutting (SignMaster's
optical alignment). Not used by our blind-cut workflow.

## 3. What the app now sends (matches the vendor)

Built into `myopreva_app/hpgl.py` (`HpglOptions`):

- Startup: `JKARMS;IN;PA;FS<force>;VS<speed>;` — composed from the `arm`, `init`,
  `force`, `speed` fields.
- Per shape: `PU<x>,<y>;` then `PD…;PU;`.
- End: `PU0,0;` (return to origin). **`PG;` is deliberately omitted** (`feed_out=False`)
  so the small film sheet is **not** ejected. Turn `feed_out` on if a roll is used.
- Defaults: force 120, speed 40 (gentler than the vendor's vinyl defaults of 200/60,
  since optical film is thin). All tunable per cutter in the Engineer panel.

Serial defaults in `config.py` are now 38400 / RTS-CTS / 8-N-1.

## 4. The one open question

In live testing **before** the operator reported fixing a mechanical issue:

- At 38400 + RTS/CTS, a job starting with `IN;` made the **rollers feed the film out the
  front while the knife carriage stayed still**.
- A move sent **without** `IN;` did nothing.

We did **not** send `PG`, so that eject was **not** the page-advance. It was either (a) the
cutter's own media-registration feed on reset, or (b) the mechanical fault the operator
later fixed, or (c) the missing `JKARMS;` arm (carriage servo disengaged, only the always-on
grit roller moved). These were not yet retested with the armed startup because testing was
paused.

## 5. Next step when testing resumes — the decisive test

**Cut a simple shape from the vendor's own SignMaster software on the same film.**

- If SignMaster cuts it cleanly → the cutter is mechanically fine and we only need to match
  its command sequence (we now do). Then run the app's **Dry run (knife up)** and watch the
  carriage trace the outline.
- If SignMaster **also** feeds the film out → it is the cutter / media loading, and it is a
  question for the vendor (see §7).

Then, in the app:

1. Engineer panel → confirm 38400 + RTS/CTS (now the default).
2. **Dry run** a lens shape first (knife never lowers). Confirm the carriage traces it and
   the film stays in.
3. Calibrate origin offset / rotation / mirror on the blue test film.
4. First real cut at low force, increasing until it scores cleanly without cutting the
   backing.

## 6. Tuning without a rebuild (Engineer panel)

The Engineer panel (Ctrl+Shift+E + PIN) now exposes, per cutter:

- **Arm command** (`JKARMS;`), **Init command** (`IN;PA;`), **Return / end** (`PU0,0;`).
- **Cutting force (FS)** and **Blade speed (VS)** — leave blank to omit the command.
- **Eject film at end** — off by default; on sends `PG;` for roll media.

So the command sequence and cut parameters can be matched to SignMaster live, saved per
cutter (keyed by USB serial), and exported/imported between PCs — no reinstall needed.

## 7. If it goes to the vendor

Useful facts to give them:

- Model: X390C-class cutter (CUTTER-KX5-390C).
- Confirmed serial: 38400 baud, RTS/CTS flow control, 8-N-1, standard HPGL.
- Symptom: "on receiving `IN;` the rollers feed the sheet out the front and the knife
  carriage does not move." Ask whether there is a sheet-vs-roll media mode or an
  auto-feed/registration setting, and whether the carriage servo needs an arm/enable
  command before it will move.
