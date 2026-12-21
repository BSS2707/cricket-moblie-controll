"""Collect installed component licence files for distribution."""
from importlib import metadata
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"licenses"


def main():
    OUT.mkdir(exist_ok=True)
    for name in ("panda3d","websockets","qrcode","pillow","pyserial","pyinstaller"):
        dist=metadata.distribution(name)
        for entry in dist.files or ():
            if "license" in str(entry).lower() or "copying" in str(entry).lower():
                source=Path(dist.locate_file(entry))
                if source.is_file():
                    (OUT/(name+"-"+source.name)).write_bytes(source.read_bytes())
    libs=ROOT/"mobile_controller/android_app/app/libs"
    for jar in libs.glob("*.jar"):
        with ZipFile(jar) as z:
            for name in z.namelist():
                if name.upper().startswith("META-INF/") and ("LICENSE" in name.upper() or "NOTICE" in name.upper()) and not name.endswith("/"):
                    (OUT/(jar.stem+"-"+Path(name).name)).write_bytes(z.read(name))


if __name__=="__main__": main()
