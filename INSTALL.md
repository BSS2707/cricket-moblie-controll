# Installation and controls

## Windows

1. Extract `RealCricket-Windows.zip` to a folder you can write to.
2. Run `RealCricket/RealCricket.exe`. Keep `_internal` alongside the executable.
3. Choose a mode from the match centre. The packaged build requires a Windows 10/11 64-bit PC with OpenGL graphics support.

Career saves default to `%LOCALAPPDATA%\RealCricket\careers`. Each slot has a previous-save backup. Set `REAL_CRICKET_SAVE_DIR` to use another folder. Progress is saved after each completed delivery. An interrupted delivery is replayed when you resume.

## Keyboard

- **Space** swings the selected shot or releases a delivery while bowling.
- **1–6** play defensive, straight, cover, cut, pull and lofted shots. When bowling, these keys select line and length presets.
- **L** cycles full, good and short lengths. The gold circle marks the predicted first bounce. Watch the ball approach the circle, then time your shot.
- **T** cycles seam, spin and straight deliveries. The pitch mark follows the selected delivery and its simulated spin.
- **= / -** changes bowling pace.
- The game starts at a slower bowling pace with beginner protection on. In **Settings**, use **Change bowling speed** to adjust the pace and **Beginner protection** to turn protected dismissals on or off. Protection turns bowled, caught, run-out and stumping dismissals into dot balls while you are batting.
- **C** cycles batting, bowler, ball-follow and boundary cameras.
- **R** replays the last delivery.
- **V** opens the recent ball-by-ball commentary.
- **N** toggles daylight and floodlights.
- **Esc** pauses or resumes. The pause screen also provides captain tactics in career mode.

## Android and Wi-Fi

1. Install `MobileController.apk` on a compatible Android device.
2. Connect the phone and PC to the same Wi-Fi network.
3. Open **Mobile Controller** on the PC.
4. In the app select **Scan PC QR code**, grant camera permission and scan the displayed code. If camera access was previously denied, enable it in the app's Android settings. You can also enter the displayed WebSocket address.
5. Hold the phone securely in both hands, away from people and objects. Select **Calibrate neutral position** while holding still in your comfortable batting stance.
6. Adjust sensitivity and impact vibration in the app. Use short movements. The status line displays the connection and round-trip latency.
7. Use **Test vibration** in the app to check the phone motor. During play, wait for the ball to approach the gold pitch mark, then make a short swing. Phone shots use assisted timing near the crease. The phone vibrates when the bat contacts the ball.

The game prefers port 8765 and automatically chooses an available port if it is already in use. Scan the QR shown in the current game. Close older copies of the game if you have several open. If the QR shows the wrong PC address, start the game with `--ip YOUR_PC_LOCAL_ADDRESS` using a shortcut's target field. Network conditions and Android hardware affect latency and vibration strength.

## Bluetooth

The optional transport uses Android Bluetooth SPP and a Windows incoming Bluetooth COM port. Pair the phone and PC using their system Bluetooth settings. On Windows, open the Bluetooth COM Ports settings and create or identify the incoming port. Start the game with `RealCricket.exe --bluetooth-com COM7`, replacing COM7 with that port. In the Android app select **Connect via Bluetooth**, grant the requested nearby-device permissions and choose the paired PC. Older Android versions may request location permission for discovery.

The PC retries an unavailable COM port and the app retries a disconnected link. Wi-Fi remains available. Physical Bluetooth pairing and SPP support have not been verified on hardware in this environment.

## Career

Choose **Career Mode** and a save slot. Edit personal details, an optional local avatar image, appearance, role and ratings. Team management changes the club, ground, colours, crest, squad and playing XI. The first squad entry is your player. A player must be in the XI to start a fixture.

Use **Training** to improve attributes. Selection trials remain available when selection requirements are unmet. Complete matches to earn reputation and unlock the next level. Captaincy requires the relevant India or IPL achievement and leadership rating. Once earned, pause during a match to change tactics. Field and bowling changes apply to the next eligible delivery or over.

Tournament results and individual awards use completed match scorecards. Career history retains match results, achievements, contracts and captaincy records. Manual saving is also available from the dashboard.

## Build the PC game from source

Install 64-bit Python 3.11 and open PowerShell in the project directory.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pc_game.main
```

To package Windows:

```powershell
.\scripts\build-windows.ps1
```

The output is `dist\RealCricket\RealCricket.exe` with its accompanying `_internal` directory. Python 3.10+ can run the source, while the tested Windows package used Python 3.11.9.

## Build the Android release

Install Android Studio, JDK 17 or 21 and Android SDK Platform 35 with build tools. Set `ANDROID_HOME` and `JAVA_HOME` if they are not already configured. The Gradle wrapper uses Gradle 8.7 and Android Gradle Plugin 8.6.1.

For a signed release, set `CRICKET_KEYSTORE`, `CRICKET_STORE_PASSWORD` and `CRICKET_KEY_PASSWORD` in the build environment. The key alias is `cricket`. Then run:

```powershell
.\scripts\build-android.ps1
```

The script builds `mobile_controller/android_app/app/build/outputs/apk/release/app-release.apk` and copies it to `MobileController.apk`. The supplied APK uses a release key that is not included in this repository. To publish your own builds, use your own release key and keep a private backup. Android requires the same signing key for updates to an installed app.

To build a debug APK without release signing, run `mobile_controller\android_app\gradlew.bat -p mobile_controller\android_app assembleDebug` from the project root.
