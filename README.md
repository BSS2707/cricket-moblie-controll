# Real Cricket 3D

An original Python/Panda3D cricket game with a Kotlin Android motion controller. Created for Bhavya S. Solanki.

## Play

Download [RealCricket-Windows.zip](RealCricket-Windows.zip) and [MobileController.apk](MobileController.apk). Extract the ZIP and run `RealCricket/RealCricket.exe`. Keep the whole folder together. Install the APK on Android 8.0 or later.

1. Connect the PC and phone to the same Wi-Fi network.
2. On the PC choose **Mobile Controller**.
3. In the Android app choose **Scan PC QR code** and allow camera access.
4. Calibrate while holding the phone still. Use **Test vibration** to check the phone motor.
5. Swing as the ball approaches the gold pitch mark. Phone shots use timing assistance near the crease. The phone receives a hit event when the bat contacts the ball.

Bowling starts at a beginner-friendly pace. **Settings** lets you change the pace and switch beginner dismissal protection on or off.

See [INSTALL.md](INSTALL.md) for setup, controls, Bluetooth, calibration and source builds. See [TESTING.md](TESTING.md) for verification results and remaining hardware checks.

## Game modes

- **Start Game / Quick Match** opens the toss and a short two-innings match.
- **Practice** offers repeat deliveries with adjustable pace, length and delivery type. A gold pitch mark shows the predicted first bounce for each delivery and disappears on bounce or contact.
- **Challenge** awards target hits when the ball enters a marked field zone.
- **Target** is a chase of 24 runs.
- **Training** gives timing feedback after misses.
- **Career** includes three save slots, player and club creation, squad selection, training, selection trials, progression, contracts, captain tactics and match records.
- **Tournament** includes a league stage, semi-finals, a final and a super over for tied fixtures. Domestic, World Cup and IPL competitions unlock by career level.

Career formats include T20, ODI and Test. Tests use a five-day limit of 2,700 legal balls. Career progression uses completed matches, ratings and reputation. Training allows three sessions per completed fixture. A player's batting and bowling figures are tracked separately from team totals.

## Celebrations

Boundaries, consecutive sixes, batting milestones, wickets, hat-tricks and trophies trigger post-delivery presentation. Milestones are tracked per batter and innings. The career settings screen controls animation, commentary, crowd sound, replay, fireworks and duration.

Fielders move to intercept struck balls. Catches, throws and stumpings use simplified physical reach and timing rules. Captain tactics can change the field, bowling selection, strategy and future batting order.

## Source layout

- `pc_game/` contains rendering, simulation, match rules, career, UI and transports.
- `mobile_controller/android_app/` contains the Android Gradle project.
- `assets/` contains original generated textures and sounds. Stadium and player meshes are procedural.
- `tests/` contains automated tests. `tools/` contains smoke tests and asset generators.
- `RealCricket.spec` builds the Windows distribution with PyInstaller.
- `shared/protocol/` documents controller messages.

The Wi-Fi and Bluetooth paths share the same PC collision event. Phone vibration can only be requested after contact, and its arrival includes device and transport latency. No exact zero-latency guarantee is possible.
