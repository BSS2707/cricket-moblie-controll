# Windows desktop build. Run with pyinstaller RealCricket.spec.
from pathlib import Path
import panda3d
panda_dir=Path(panda3d.__file__).parent
plugins=[(str(panda_dir/name),"panda3d") for name in
         ("libpandagl.dll","libp3openal_audio.dll")]
a=Analysis(["launch.py"],pathex=["."],binaries=plugins,datas=[("assets","assets")],
           hiddenimports=["websockets.asyncio.server","serial","serial.tools.list_ports"],
           hookspath=[],runtime_hooks=[],excludes=[])
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name="RealCricket",debug=False,
        bootloader_ignore_signals=False,strip=False,upx=False,console=False)
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name="RealCricket")
