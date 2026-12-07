# MyoPREVA Cutter: install, calibrate, use

MyoPREVA Cutter is the Windows 10 / 11 store app that cuts MyoPREVA film (193.1 × 110 mm, two
72 mm film circles 79.5 mm apart) on the CUTTER-KX5-390C, decentred for each patient's PD and
fitting height. It uses the `filmcut` and `omaconvert` code unchanged.

## 1. Install on a store PC

1. Run `MyoPREVA-Cutter-Setup-1.0.0.exe` (from the GitHub Actions "Windows build" artifact).
   Windows may warn that the installer is unsigned: choose **More info → Run anyway**.
2. The installer also installs, only if missing:
   - the **FTDI USB serial driver** for the cutter (VID 0403 / PID 6001);
   - **Microsoft Edge WebView2** for the app window (already on Windows 11).
3. Plug in the cutter. The app finds it by its USB ID, so the COM port number does not matter.

To set up a PC with a cutter that is already calibrated, put the calibration file
(**Engineer panel → Config & PIN → Export config.json**) next to the installer, named
`myopreva-cutter-config.json`. It is imported the first time the app starts. You can also import
it later from the same panel.

## 2. Calibrate a cutter (once per cutter)

Calibration is saved **per cutter**, using the serial number of the cutter's FTDI USB chip. The
same cutter therefore cuts the same way on every PC that has the config imported, and two
cutters on one PC each keep their own settings.

1. Plug in the cutter and open the engineer panel: **Ctrl + Shift + E**, PIN (default `2468`;
   change it under Config & PIN).
2. The banner at the top says which cutter is connected.
3. Lay a blue test film against the bed's stop bar. Run the **test pattern** as a **dry run**
   (knife up) and watch where the head goes.
4. Set rotation (0 / 90 / 180 / 270°) and mirroring until the arrow on the pattern points to the
   film's top edge and "L" lands on the left film circle. Set origin offset X / Y (mm) until the
   crosshairs sit on the printed circle centres. Fine-tune scale X / Y only if a measured length
   is off. **Save calibration** before each run.
5. Cut the pattern on a test film to confirm, then **Export config.json** for other PCs.

Serial settings (baud rate, flow control, chunk size) and the HPGL start / end strings are on
the Serial & HPGL tab. Defaults: 9600 baud, 8N1, no flow control, 256-byte chunks.

## 3. Daily use

1. **Fitting**: enter right and left PD and HT (±0.5 mm buttons, or the keyboard arrows), or
   switch to **Both eyes** for a total PD and one HT.
2. Choose the frame: **From Library** (search or Browse Frames), **Upload Shape** (.OMA, .svg,
   .plt), or **Standard Size** (shape, eye, bridge, optional lens height). With **Settings →
   Tracer folder** on, a new .OMA file from the tracer loads by itself.
3. **Next** shows the film preview. If a lens goes outside its film circle, a red bar explains it
   and **Start cutting** is locked.
4. Enter the order number and notes, then **Start cutting**, **Dry run**, or **Export to USB
   drive** (a .plt file with the calibration applied, for the cutter's UDisk menu).
   "Commands sent" means the PC finished sending; the cutter does not report when it finishes.
5. **History** lists every job; **Re-cut** reopens one exactly as it was.

## 4. PD and HT from a photo

With the frame chosen, add a photo of the patient wearing that frame, looking straight at the
camera, then **Measure PD/HT** and click the 8 points the bar asks for (both pupils, then each
lens's inner rim edges on the nose side and temple side, and its lowest point). The frame's lens
width A from the frame data sets the scale. Drag any mark to adjust, then **Use these values**.
Values are rounded to 0.5 mm. Turned heads give unequal lens widths, which the app flags.

## Files

| What | Where |
|---|---|
| Settings and cutter calibrations | `%APPDATA%\MyoPREVA Cutter\config.json` |
| Job history (SQLite) | `%APPDATA%\MyoPREVA Cutter\history.db` |
| Config copied in by the installer | `%ProgramData%\MyoPREVA Cutter\import-on-start.json` |

## Development

```bash
pip install ./path/to/Converting-OMA-files     # omaconvert
pip install -e '.[app,test]'
python -m pytest tests -q
python -m myopreva_app --browser                 # run in a browser (no pywebview needed)
```

The Windows installer is built by `.github/workflows/windows-build.yml` (PyInstaller +
Inno Setup). It needs a repository secret `OMACONVERT_TOKEN`: a fine-grained GitHub token with
read-only Contents access to `Converting-OMA-files`.
