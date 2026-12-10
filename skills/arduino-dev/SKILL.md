---
name: arduino-dev
description: Builds, uploads and debugs Arduino projects headlessly with arduino-cli (PlatformIO as an alternative). Detects the board, installs cores and libraries, compiles and uploads with the correct FQBN, reads serial output with a timeout, reports memory usage and fixes common errors such as port permissions, wrong FQBN or missing libraries. Use when the user says "upload this sketch", "compile for Arduino", "which board is connected", "serial monitor", "install the library", "Arduino error" or "make this non-blocking".
---

# Arduino development

Work with Arduino boards from the terminal using `arduino-cli`. Never block the session on an interactive tool.

## Safety rules
- Never run a serial monitor without a timeout; always wrap it in `timeout`.
- Never upload without confirming the detected port and FQBN with the user when more than one board is connected.
- Do not use `sudo` for uploads; fix port permissions with group membership instead.
- Do not overwrite an existing sketch folder or `sketch.yaml`; edit in place.
- Warn before uploading code that drives motors, relays or mains-connected hardware.

## Procedure

### 1. Check the toolchain
```bash
arduino-cli version
arduino-cli config dump
arduino-cli core update-index
```
If `arduino-cli` is missing, tell the user to install it from the distribution package or the official install script and stop.

### 2. Detect the board
```bash
arduino-cli board list
```
- Note the port (`/dev/ttyACM0`, `/dev/ttyUSB0`) and the matching FQBN column.
- `Unknown` board: the core is not installed or the board uses a generic USB-serial chip; ask the user which board it is.
- Find an FQBN by name: `arduino-cli board listall uno`.

### 3. Install cores and libraries
```bash
arduino-cli core search esp32
arduino-cli core install arduino:avr
arduino-cli lib search "Adafruit NeoPixel"
arduino-cli lib install "Adafruit NeoPixel"
arduino-cli lib list
```
Third-party cores need an index URL first:
```bash
arduino-cli config add board_manager.additional_urls <index-json-url>
arduino-cli core update-index
```

### 4. Sketch structure
```
blink/
  blink.ino        file name must match the folder name
  sketch.yaml      optional, pins fqbn and port
```
```bash
arduino-cli sketch new blink
arduino-cli board attach -p /dev/ttyACM0 -b arduino:avr:uno blink
```
Put large logic in `.h`/`.cpp` files next to the `.ino`.

### 5. Compile
```bash
arduino-cli compile --fqbn arduino:avr:uno blink
arduino-cli compile --fqbn arduino:avr:uno --warnings more --output-dir build blink
```
Read the memory report at the end:
```
Sketch uses 924 bytes (2%) of program storage space.
Global variables use 9 bytes (0%) of dynamic memory.
```
- Dynamic memory above about 75 percent is risky: move constants to flash with `F("text")` or `PROGMEM`, shrink buffers, avoid `String`.

### 6. Upload
```bash
arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:avr:uno blink
arduino-cli compile --upload -p /dev/ttyACM0 --fqbn arduino:avr:uno blink
```

### 7. Serial output with a timeout
```bash
timeout 10 arduino-cli monitor -p /dev/ttyACM0 -c baudrate=115200
timeout 10 stty -F /dev/ttyACM0 115200 raw -echo && timeout 10 cat /dev/ttyACM0
```
- Baud rate must equal `Serial.begin(...)` in the sketch.
- Capture to a file for later analysis: append `| tee serial.log`.

### 8. Common errors
| Symptom | Cause | Fix |
|---|---|---|
| `Permission denied` on `/dev/ttyACM0` | user not in the serial group | `sudo usermod -aG dialout $USER` (Debian, Fedora) or `uucp` (Arch), then log out and in |
| `Invalid FQBN` / `platform not installed` | wrong string or missing core | `arduino-cli board listall`, `arduino-cli core install <package>:<arch>` |
| `fatal error: X.h: No such file` | missing library | `arduino-cli lib search X`, `arduino-cli lib install` |
| `avrdude: stk500_recv(): programmer is not responding` | wrong port, wrong board, or board busy | recheck `board list`, close other serial users, try the other bootloader variant (for example `arduino:avr:nano:cpu=atmega328old`) |
| Upload works, nothing happens | wrong baud rate or code stuck in `delay` | check `Serial.begin`, see patterns below |
| Garbled serial text | baud mismatch | match both sides |
| Port disappears after upload | native USB board resets | rerun `board list` and use the new port |

### 9. Non-blocking code
Replace `delay()` with `millis()` so several tasks run together:
```cpp
const unsigned long interval = 500;
unsigned long lastToggle = 0;

void loop() {
  unsigned long now = millis();
  if (now - lastToggle >= interval) {
    lastToggle = now;
    digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
  }
}
```
Always subtract (`now - last`); it stays correct when `millis()` wraps.

### 10. Debounce a button
```cpp
const uint8_t pin = 2;
const unsigned long debounceMs = 30;
bool stable = HIGH;
bool lastRead = HIGH;
unsigned long lastChange = 0;

void setup() { pinMode(pin, INPUT_PULLUP); }

void loop() {
  bool reading = digitalRead(pin);
  if (reading != lastRead) lastChange = millis();
  lastRead = reading;
  if (millis() - lastChange > debounceMs && reading != stable) {
    stable = reading;
    if (stable == LOW) onPress();
  }
}
```

### 11. PlatformIO alternative
Use it when the project already has `platformio.ini` or needs per-project pinned libraries.
```bash
pio project init --board uno
pio run
pio run -t upload
timeout 10 pio device monitor -b 115200
pio device list
pio run -t clean
```
`platformio.ini` example:
```ini
[env:uno]
platform = atmelavr
board = uno
framework = arduino
monitor_speed = 115200
lib_deps = adafruit/Adafruit NeoPixel
```
Port permissions need the same group fix as above.

## Output format
Report in this order, briefly:
1. Board and port detected, FQBN used.
2. Compile result with the program and dynamic memory lines.
3. Upload result.
4. First lines of serial output (or "no output within N seconds").
5. If something failed: the matching row from the error table and the exact command that fixes it.
