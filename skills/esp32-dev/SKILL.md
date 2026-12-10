---
name: esp32-dev
description: Develops, flashes and debugs ESP32 family chips (ESP32, S3, C3, C6) with ESP-IDF, Arduino-ESP32, PlatformIO or MicroPython. Handles target selection, build, flash, bootloader mode, partition tables, menuconfig, Wi-Fi and BLE problems, deep sleep, panic backtrace decoding and keeps Wi-Fi credentials out of git. Use when the user says "flash the ESP32", "idf.py build", "ESP32 won't connect", "Guru Meditation", "decode this backtrace", "deep sleep", "partition table" or "MicroPython on ESP32".
---

# ESP32 development

Pick one toolchain per project and stay with it. Never block the session on an interactive monitor.

## Safety rules
- Never commit Wi-Fi SSIDs, passwords, API keys or tokens. Use a git-ignored secrets header or NVS.
- Never run `idf.py monitor` or `mpremote` without `timeout` in a non-interactive session.
- Confirm the port and chip before `erase-flash` or `erase_flash`; it wipes NVS, Wi-Fi data and the app.
- Do not change the partition table on a deployed device without checking that OTA slots still fit.
- Do not flash with `sudo`; fix the serial group instead (`dialout` on Debian and Fedora, `uucp` on Arch).

## Procedure

### 1. Choose the toolchain
| Situation | Use |
|---|---|
| Existing `CMakeLists.txt` + `sdkconfig` | ESP-IDF |
| Existing `platformio.ini` | PlatformIO |
| Existing `.ino` sketch | Arduino-ESP32 via arduino-cli or PlatformIO |
| Existing `main.py` / `boot.py` | MicroPython |
| New project, full control, BLE/Wi-Fi heavy | ESP-IDF |

### 2. Detect the chip and port
```bash
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
esptool.py --port /dev/ttyUSB0 chip_id
```
Native USB chips (S3, C3, C6) appear as `/dev/ttyACM0`. The port can change after a reset.

### 3. ESP-IDF workflow
```bash
. $IDF_PATH/export.sh
idf.py set-target esp32s3
idf.py menuconfig
idf.py build
idf.py -p /dev/ttyUSB0 flash
timeout 15 idf.py -p /dev/ttyUSB0 monitor
idf.py size
idf.py size-components
idf.py fullclean
```
- Targets: `esp32`, `esp32s2`, `esp32s3`, `esp32c3`, `esp32c6`. Changing the target resets `sdkconfig`.
- Commit `sdkconfig.defaults`, not the generated `sdkconfig`.
- Useful menuconfig areas: Serial flasher config (flash size), Partition Table, Component config (Wi-Fi, Bluetooth, FreeRTOS, log level).

### 4. Arduino-ESP32 and PlatformIO
```bash
arduino-cli core install esp32:esp32
arduino-cli compile --fqbn esp32:esp32:esp32s3 sketch
arduino-cli upload -p /dev/ttyACM0 --fqbn esp32:esp32:esp32s3 sketch
pio run -t upload
timeout 15 pio device monitor -b 115200
```
`platformio.ini`:
```ini
[env:esp32s3]
platform = espressif32
board = esp32-s3-devkitc-1
framework = arduino
monitor_speed = 115200
monitor_filters = esp32_exception_decoder
```
For native-USB boards enable USB CDC on boot (`-DARDUINO_USB_CDC_ON_BOOT=1`) or `Serial` prints nothing.

### 5. MicroPython
```bash
esptool.py --port /dev/ttyUSB0 erase_flash
esptool.py --port /dev/ttyUSB0 write_flash 0x0 firmware.bin
mpremote connect /dev/ttyUSB0 fs ls
mpremote connect /dev/ttyUSB0 cp main.py :main.py
timeout 10 mpremote connect /dev/ttyUSB0 run main.py
mpremote connect /dev/ttyUSB0 reset
```
Flash offset is `0x0` on S3, C3 and C6 and `0x1000` on the original ESP32; check the firmware download page for the chip.

### 6. Flashing and bootloader mode
- Auto-reset normally works. If you see `Failed to connect` or `Wrong boot mode detected`:
  1. Hold BOOT, tap EN (reset), release BOOT, then retry.
  2. Use a data USB cable, not a charge-only one.
  3. Lower the speed: `idf.py -p PORT -b 115200 flash`.
  4. Disconnect anything wired to GPIO0, GPIO2, GPIO12, GPIO15 (strapping pins).
- Native USB chips: hold BOOT while plugging in to get the ROM download port.

### 7. Partition tables
```csv
# Name,   Type, SubType, Offset,  Size
nvs,      data, nvs,     0x9000,  0x6000
otadata,  data, ota,     0xf000,  0x2000
phy_init, data, phy,     0x11000, 0x1000
ota_0,    app,  ota_0,   0x20000, 1500K
ota_1,    app,  ota_1,   ,        1500K
storage,  data, spiffs,  ,        512K
```
Save as `partitions.csv`, set "Custom partition table CSV" in menuconfig (`CONFIG_PARTITION_TABLE_CUSTOM=y`). Flash size in menuconfig must match the real chip, and the sum of partitions must fit. Use `idf.py partition-table` to validate.

### 8. Wi-Fi and BLE gotchas
- ESP32 Wi-Fi is 2.4 GHz only; a 5 GHz-only SSID never connects.
- Wait for the got-IP event before opening sockets; do not assume `connect()` returning means connected.
- Use exponential backoff on reconnect; an immediate reconnect loop floods logs and drains power.
- Wi-Fi and BLE share the radio; heavy use of both lowers throughput and needs enough RAM.
- ADC2 pins are unavailable while Wi-Fi is on (original ESP32).
- Brownouts during Wi-Fi start-up mean a weak supply; add a 100 uF capacitor or a better USB port.
- BLE: erase pairing data (`nvs` erase) when changing GATT services, or clients cache the old table.

### 9. Secrets
Create `secrets.h` (or `secrets.py`) and ignore it:
```bash
printf 'secrets.h\nsecrets.py\nsdkconfig\nbuild/\n.pio/\n' >> .gitignore
```
```c
#define WIFI_SSID "your-ssid"
#define WIFI_PASS "your-password"
```
Commit a `secrets.example.h` with placeholder values. For production store credentials in NVS provisioned at first boot. If credentials were already committed, rotate them; removing them from history is not enough.

### 10. Deep sleep and power
- Wake sources: timer, `ext0`/`ext1` GPIO, touch, ULP. Check the chip, the C-series has fewer options.
- Keep state across sleep in `RTC_DATA_ATTR` variables or NVS.
- Turn Wi-Fi off before sleeping (`esp_wifi_stop()`); disable unused peripherals and pull floating pins.
- Measure current with a meter; dev-board LEDs and USB chips usually dominate sleep current.

### 11. Decode a panic or backtrace
`idf.py monitor` decodes addresses automatically when the ELF in `build/` matches the running firmware. For a pasted log:
```bash
xtensa-esp32s3-elf-addr2line -pfiaC -e build/app.elf 0x42001234 0x4200abcd
riscv32-esp-elf-addr2line -pfiaC -e build/app.elf 0x42001234
```
Use the `xtensa-*` tool for ESP32, S2, S3 and `riscv32-esp-elf-*` for C3 and C6. Common panics: `LoadProhibited` (null pointer), `Stack canary watchpoint` (stack too small, raise task stack), `Task watchdog` (task never yields), `Brownout` (power).

## Output format
Report briefly:
1. Chip, toolchain, port.
2. Build result and image size versus the app partition.
3. Flash result.
4. First relevant serial lines (or timeout notice).
5. For failures: root cause, the exact fix command, and whether any secret needs to be rotated.
