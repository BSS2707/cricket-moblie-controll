# Controller messages

Messages are JSON objects. Wi-Fi uses WebSocket text frames. Bluetooth SPP uses one UTF-8 JSON object per line.

## Phone to PC

```json
{"type":"MOTION_UPDATE","speed":1.1,"direction":-0.3,"loft":0.1,"shot":"Cover Drive","active":true,"swing":4}
```

Speed is normalized to 0–2, direction to -1–1, and loft to 0–0.6. The swing number changes for each detected motion. The PC uses the latest active swing to animate the bat.

```json
{"type":"PING","time":1730000000000}
```

## PC to phone

```json
{"type":"PONG","time":1730000000000}
{"type":"BAT_HIT","id":"session:1","grade":"perfect"}
```

Hit grades are edge, normal, power and perfect. The PC emits one event on a confirmed collision. Android deduplicates event IDs and immediately requests the corresponding vibration when enabled.
