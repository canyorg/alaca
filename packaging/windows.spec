# PyInstaller recipe; run from the repository root: pyinstaller packaging/windows.spec
import os
root = os.path.abspath(os.path.join(SPECPATH, ".."))
a = Analysis(
    [os.path.join(root, "alaca.py")], pathex=[root], hiddenimports=["winapi", "i18n"],
    datas=[(os.path.join(root, "data"), "data"), (os.path.join(root, "fonts"), "fonts"),
           (os.path.join(root, "LICENSE"), ".")],
    hooksconfig={"gi": {"module-versions": {"Gtk": "4.0", "Gdk": "4.0", "Adw": "1"},
                        "icons": ["Adwaita"], "themes": [], "languages": ["en_US", "tr", "de", "ru"]}},
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name="Alaca", console=False,
          icon=os.path.join(root, "packaging", "alaca.ico"))
coll = COLLECT(exe, a.binaries, a.datas, name="Alaca")
