# Desk Sense Firmware (ESP32)

Native **ESP-IDF** firmware for the HC-SR04(P) ultrasonic sensor on an
**ESP32-WROOM-32D (N4, 4 MB flash)** dev board (e.g. ESP32-DevKitC v4).

The firmware emits one line of JSON telemetry per second over UART0 at
115200 baud:

```json
{"seq":12,"t_ms":12345,"distance_cm":74.2,"median_cm":74.5,"valid":true}
```

## Folder layout

```text
firmware/
├── CMakeLists.txt        # ESP-IDF top-level project
├── main/
│   ├── CMakeLists.txt    # component registration
│   └── main.cpp          # app_main + sensor loop
├── .vscode/settings.json # ESP-IDF + clangd setup
└── .gitignore            # excludes build/, sdkconfig*, managed_components/
```

## Wiring

| HC-SR04P | ESP32          |
| -------- | -------------- |
| VCC      | 5V (VIN)       |
| GND      | GND            |
| TRIG     | GPIO 5         |
| ECHO     | GPIO 18        |

Use HC-SR04**P** (3.3 V tolerant). For a vanilla HC-SR04 add a divider on
ECHO before connecting.

---

## Open the firmware in a fresh VS Code window

```bash
code /Users/umar/source/repos/desk-sense/firmware
```

Make sure the **Espressif IDF** extension is installed and points at an
ESP-IDF v5.x install (the `.vscode/settings.json` here is preset for
`v5.5.3` at `~/.espressif/v5.5.3/esp-idf` — change the path if yours
differs).

---

## ESP-IDF extension configuration

Use the command palette (`⇧⌘P`) for everything below.

### 1. Set the target

`ESP-IDF: Set Espressif device target` →

- **IDF Target:** `esp32`
- **Board:** `ESP32 chip (via builtin USB-JTAG)` is fine; for a DevKitC
  with the CP210x/CH340 USB-UART bridge just pick the generic
  `ESP32 module (Custom)` / `ESP32 chip` entry. The actual flashing goes
  over UART, not JTAG, so the board entry only affects OpenOCD.

### 2. SDK Configuration Editor (`menuconfig`)

`ESP-IDF: SDK Configuration Editor` → **Serial flasher config**:

| Option              | Value         |
| ------------------- | ------------- |
| Flash size          | **4 MB**      |
| Flash SPI mode      | **DIO**       |
| Flash SPI speed     | **40 MHz**    |
| Flash sample mode   | STR           |
| Bootloader log verbosity | Info     |

> The WROOM-32D module on the N4 board uses an external QIO-capable
> flash, but **DIO @ 40 MHz** is the safe, universally-working default
> and matches what `esptool` / Arduino IDE use for this board. Only
> switch to QIO if you've verified your specific module supports it.

Other useful tweaks (optional):

- **Component config → ESP System Settings → CPU frequency:** 240 MHz
- **Component config → FreeRTOS → Tick rate (Hz):** 1000

Save & exit — this writes `sdkconfig` (gitignored).

### 3. Select the serial port

`ESP-IDF: Select port to use` → pick `/dev/tty.usbserial-110` (or
whatever `ls /dev/tty.usbserial-* /dev/tty.SLAB_USBtoUART*` shows when
the board is plugged in). The preset in `.vscode/settings.json` is
`/dev/tty.usbserial-110`.

### 4. Flash method

Bottom status bar → flash icon → **UART**.

`idf.py` flash args used by the extension end up as roughly:

```
--chip esp32 --before default_reset --after hard_reset \
write_flash --flash_mode dio --flash_freq 40m --flash_size 4MB \
0x1000 bootloader.bin 0x8000 partition-table.bin 0x10000 desk_sense_esp32.bin
```

If flashing ever fails with `Failed to connect`, hold the **BOOT**
button on the DevKit while it tries to handshake, then release after
`Connecting...` resolves.

---

## Build / Flash / Monitor

From the bottom status bar of VS Code (left → right):

1. **🎯 Set target** → `esp32` (one time)
2. **⚙️ Build** (or `⇧⌘P` → `ESP-IDF: Build your project`)
3. **⚡ Flash** (UART) — flashes bootloader + partition table + app
4. **🖥️ Monitor** — opens serial monitor at 115200 baud; exit with `Ctrl-]`

Or do all three in one shot:

`ESP-IDF: Build, Flash and Start a Monitor on your device` (🔥 icon).

### CLI equivalent

If you'd rather skip the UI:

```bash
. ~/.espressif/v5.5.3/esp-idf/export.sh
cd /Users/umar/source/repos/desk-sense/firmware
idf.py set-target esp32
idf.py build
idf.py -p /dev/tty.usbserial-110 -b 460800 flash monitor
```

Exit the monitor with `Ctrl-]`.

---

## Troubleshooting

- **No `/dev/tty.usbserial-*` device** → install the
  [SiLabs CP210x](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers)
  or CH340 driver depending on the bridge chip on your DevKit.
- **`A fatal error occurred: Failed to connect to ESP32`** → hold
  **BOOT**, tap **EN/RST**, release **EN**, then release **BOOT** when
  `Connecting...` appears.
- **Garbled monitor output** → confirm baud is 115200 and that you
  didn't change `CONFIG_ESP_CONSOLE_UART_BAUDRATE`.
- **Boot loops with `invalid header` after flashing** → flash mode
  mismatch. Re-flash with `--flash_mode dio --flash_freq 40m`.
