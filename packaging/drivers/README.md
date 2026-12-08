# Bundled drivers

The Windows build puts two installers in this folder (the GitHub Actions workflow downloads them;
for a local build, download them yourself):

| File | What | From |
|---|---|---|
| `FTDI_CDM_Setup.exe` | FTDI CDM VCP driver (USB serial for the cutter's FT232R, VID 0403 / PID 6001) | https://ftdichip.com/drivers/vcp-drivers/ ("setup executable") |
| `MicrosoftEdgeWebview2Setup.exe` | Edge WebView2 bootstrapper (the app window; already on Windows 11) | https://go.microsoft.com/fwlink/p/?LinkId=2124703 |

The installer runs each one only if it is missing on the PC. Either file can be absent: Windows
Update normally installs the FTDI driver when the cutter is first plugged in (needs internet),
and without WebView2 the app opens in the default browser instead.

The `.exe` files are not committed.
