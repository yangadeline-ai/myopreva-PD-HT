# PyInstaller spec: one-folder build of MyoPREVA Cutter (windowed, no console).
# Run from the repository root:  pyinstaller packaging/myopreva_cutter.spec --noconfirm
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

root = os.path.abspath(".")
datas = [
    (os.path.join(root, "myopreva_app", "static"), os.path.join("myopreva_app", "static")),
]
datas += collect_data_files("filmcut")  # frames.json, traces, static
datas += collect_data_files("webview")
hidden = collect_submodules("serial.tools") + collect_submodules("webview") + collect_submodules("omaconvert")

a = Analysis(
    [os.path.join(root, "packaging", "launch.py")],
    pathex=[root],
    datas=datas,
    hiddenimports=hidden,
    excludes=["tkinter", "matplotlib", "numpy", "PIL", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="MyoPREVA Cutter",
    icon=os.path.join(root, "packaging", "myopreva.ico"),
    console=False,
    version=os.path.join(root, "packaging", "version_info.txt"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="MyoPREVA Cutter")
