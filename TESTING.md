# Verification report

## Passed in this workspace

- 17 Python unit tests cover ball bounce, moving-blade contacts and misses, stump crossings, shot power, pitch-mark prediction, scoring, strike rotation, extras, haptic event gating, WebSocket motion and hit messages, career saving and backup recovery, progression, captaincy, milestones, fielding and tournament trophies.
- `python -m tools.smoke_career` opened the career screens, saved training, streamed a simulated phone motion over WebSocket, detected a physical hit, received `BAT_HIT`, triggered a half-century presentation, resumed a saved fixture and exercised a tournament trophy result.
- The packaged Windows executable passed its offscreen render, QR, miss, contact and server self-test.
- Android debug and signed release builds succeeded with Gradle. APK signature verification passed. The release file is `MobileController.apk`.

## Repeat

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tools.smoke_career
.\.venv\Scripts\python.exe -m pc_game.main --self-test .\self-test.json
```

The executable also accepts `--self-test REPORT_PATH`. It writes a JSON result and exits.

## Hardware checks still required

No Android device or emulator was connected during the build. APK installation, launch, real sensor calibration, QR scanning on a phone, actual vibration intensity, Bluetooth pairing and end-to-end device latency remain unverified. The simulated WebSocket test verifies message handling through the PC collision path.

On a device, check a missed swing, a weak edge and a powerful hit. Only the two contacts should vibrate. Repeat with vibration disabled and after reconnecting. Test Bluetooth separately from Wi-Fi. Long Test matches and full tournaments have automated rule tests and accelerated result-path checks, not a manually completed full-length playthrough.

The Android release build disabled release lint because the offline build environment lacked the lint component. Run Android Studio's lint checks with a complete SDK installation before distribution.
