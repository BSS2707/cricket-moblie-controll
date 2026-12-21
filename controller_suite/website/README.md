# REAL CRICKET 3D CONTROLLER website

This is a static, dependency-free download website. Deploy the contents of this folder to any static HTTPS host. Its turf image is bundled locally; Google Fonts are an optional remote enhancement with local font fallbacks.

## Release files

Place genuine, tested controller release artifacts in `downloads/` using these exact names:

- `MobileController.apk`
- `DesktopController-Setup-1.0.0.exe`

After uploading both files, update `downloads/releases.json` and set the matching `available` value to `true`. The site then checks that each matching file exists and has a positive `Content-Length` before enabling its button. Missing files remain disabled; the site never routes downloads to the unrelated cricket game binaries or to placeholder files. Configure the static host to serve `HEAD` requests for files.

The current workspace does not contain these standalone controller release artifacts. The existing root `MobileController.apk` belongs to the earlier game-linked controller, and `RealCricket.exe` is the game, so neither should be copied here as a substitute.

## Preview locally

From the repository root, run:

```powershell
py -m http.server 8000
```

Then open `http://localhost:8000/controller_suite/website/`. The download actions remain unavailable until real release files are placed in `controller_suite/website/downloads/`.