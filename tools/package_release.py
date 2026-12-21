"""Package the Windows distribution and source, excluding local build credentials."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent.parent
SKIP={"build",".gradle",".idea","__pycache__",".cxx",".tools",".venv",".venv311"}


def source_file(path):
    rel=path.relative_to(ROOT)
    return (path.is_file() and not any(part in SKIP for part in rel.parts)
            and path.name!="local.properties" and path.suffix.lower() not in
            {".pyc",".jks",".keystore",".tmp",".iml"})


def main():
    windows=ROOT/"dist"/"RealCricket"
    if not (windows/"RealCricket.exe").is_file():
        raise SystemExit("Build the Windows game first.")
    with ZipFile(ROOT/"RealCricket-Windows.zip","w",ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(windows.rglob("*")):
            if path.is_file(): z.write(path,Path("RealCricket")/path.relative_to(windows))
        for name in ("README.md","INSTALL.md","TESTING.md","THIRD_PARTY_NOTICES.md"):
            z.write(ROOT/name,name)
        for path in (ROOT/"licenses").rglob("*"):
            if path.is_file(): z.write(path,path.relative_to(ROOT))
    files=["README.md","INSTALL.md","TESTING.md","THIRD_PARTY_NOTICES.md","requirements.txt",
           "RealCricket.spec","launch.py",".gitignore"]
    folders=["pc_game","mobile_controller/android_app","assets","tests","tools","scripts","shared","licenses"]
    with ZipFile(ROOT/"RealCricket-Source.zip","w",ZIP_DEFLATED,compresslevel=6) as z:
        for name in files: z.write(ROOT/name,name)
        for folder in folders:
            for path in sorted((ROOT/folder).rglob("*")):
                if source_file(path): z.write(path,path.relative_to(ROOT))
    print("Created Windows and source archives.")


if __name__=="__main__": main()
