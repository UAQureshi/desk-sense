# Desk Sense

A complete **desk height monitoring system** for the terminal: hardware (under-desk HC-SR04P ultrasonic sensor on an ESP32), firmware, and a terminal prompt pill that tracks how long you've been sitting or standing — turning **red with "STAND UP!" / "SIT DOWN!"** after 30 minutes.

> **Live demo:** integrates seamlessly into your **zsh prompt** and **GitHub Copilot CLI / Claude Code statuslines** via [`terminal-wolverine`](https://github.com/uaqureshi/terminal-wolverine).

## Quick start

1. **Print the enclosure** (`cad/desk_sense_BOX.stl` + `desk_sense_LID.stl`)
2. **Flash the firmware** (see `firmware/README.md` — 5 min with VS Code + Espressif IDF extension)
3. **Install the daemon** (see `terminal-wolverine/desk-posture/install.sh`)
4. **Watch your prompt come alive** with sit/stand tracking + posture nudges every 30 min

## Repository layout

```text
desk-sense/
├── cad/                      # OpenSCAD parametric enclosure + Python STL generator
│   ├── desk_sense_box.scad   # parametric model
│   ├── generate_stl.py       # rebuilds STLs from SCAD
│   ├── desk_sense_BOX.stl    # ready to print (body)
│   ├── desk_sense_LID.stl    # ready to print (lid)
│   └── README.md             # dimensions + print notes
│
├── firmware/                 # Standalone ESP-IDF v5.x project
│   ├── main/main.cpp         # reads HC-SR04P, streams JSON telemetry at 115200 baud
│   ├── CMakeLists.txt
│   ├── .vscode/settings.json # pre-configured for IDF extension
│   ├── .gitignore
│   └── README.md             # full build/flash/monitor guide for ESP32-WROOM-32D N4
│
└── prompt/
    └── oh-my-posh.example.json  # (deprecated — use terminal-wolverine instead)
```

## Hardware

| HC-SR04P | ESP32-WROOM-32D (N4) |
| -------- | -------------------- |
| VCC      | 5V (VIN)             |
| GND      | GND                  |
| TRIG     | GPIO 5               |
| ECHO     | GPIO 18              |

**Use HC-SR04P** (3.3 V tolerant). Standard HC-SR04 needs a level shifter on ECHO.

Typical desk calibration: **sitting ≈ 60–70 cm, standing ≈ 110–120 cm** (20 cm safe hysteresis margins on each side).

## Firmware telemetry

One JSON line per second over UART0:

```json
{"seq":1234,"t_ms":1234567,"distance_cm":74.20,"median_cm":74.50,"valid":true}
```

- `distance_cm` — last valid measurement
- `median_cm` — median of 5 samples (noisy sensor ↔ smooth output)
- `valid` — measurement within physical bounds [20, 150] cm
- `seq`, `t_ms` — sequence number and elapsed milliseconds (for debugging)

## Terminal integration

The **`terminal-wolverine`** project consumes this telemetry with a daemon that:

- Reads ESP32 serial continuously
- Classifies sitting / standing with 3-sample hysteresis (no flapping during desk movement)
- Tracks elapsed time and issues alerts at 25 min (yellow "stand soon") and 30 min (red "STAND UP!")
- Exposes state via a small JSON file that the prompt pill reads

### Result

Your **zsh prompt right rail**, **Copilot CLI statusline**, and **Claude Code statusline** all show:

- 🪑 **green**: sitting < 25 min
- 🪑 **yellow**: sitting 25–30 min ("stand soon")
- 🪑 **red + white text**: sitting ≥ 30 min (**"STAND UP! 32m sitting"**)
- 🧍 **blue**: standing < 25 min
- 🧍 **yellow**: standing 25–30 min ("sit soon")
- 🧍 **red + white text**: standing ≥ 30 min (**"SIT DOWN! 33m standing"**)
- 💻 **purple**: mobile mode (carrying laptop away from desk)
- ❓ **grey**: offline (sensor unplugged or daemon dead)

## Build & flash

### 1. Print the enclosure

See `cad/README.md`. The STLs are ready to slice and print (PETG preferred, PLA acceptable).

### 2. Assemble & wire

Stack the PCBs vertically inside the enclosure. Connect HC-SR04P to GPIO 5 (TRIG) and GPIO 18 (ECHO).

### 3. Flash the firmware

```bash
code /Users/umar/source/repos/desk-sense/firmware
```

Then in VS Code with the **Espressif IDF** extension:

- `⇧⌘P` → `ESP-IDF: Set Espressif device target` → `esp32`
- `⇧⌘P` → `ESP-IDF: SDK Configuration Editor` → **Serial flasher config**:
  - Flash size: **4 MB**
  - Flash mode: **DIO**
  - Flash freq: **40 MHz**
- Bottom status bar → select port `/dev/tty.usbserial-*`
- 🔥 icon (Build, Flash & Monitor) — done in ~15 seconds

See `firmware/README.md` for the full walkthrough and troubleshooting.

### 4. Install the terminal daemon

The daemon (in [`terminal-wolverine`](https://github.com/UAQureshi/terminal-wolverine))
runs on **macOS, Linux, and Windows**. Full architecture, install,
configuration, and troubleshooting reference:

> 📖 **[`docs/daemon.md`](docs/daemon.md)** — read this first.

**macOS / Linux**

```bash
git clone https://github.com/UAQureshi/terminal-wolverine ~/source/terminal-wolverine
cd ~/source/terminal-wolverine
./desk-posture/install.sh   # daemon + launchd agent + pill helpers
./install.sh                # syncs prompt themes
exec zsh
```

**Windows 10/11** (PowerShell, no admin needed)

```powershell
git clone https://github.com/UAQureshi/terminal-wolverine $env:USERPROFILE\source\terminal-wolverine
cd $env:USERPROFILE\source\terminal-wolverine\desk-posture
pwsh -ExecutionPolicy Bypass -File .\install.ps1   # daemon + Scheduled Task + helpers
```

The daemon **auto-detects** the ESP32 on any USB port via VID/PID
(CH340, CP210x, FTDI, native ESP32 USB), so you don't need to pin a
device name.

The daemon auto-starts at login via launchd. Watch your prompt for the sit/stand pill.

## Configuration

Edit the config file (`~/.config/desk-posture/config.json` on
mac/Linux, `%APPDATA%\desk-posture\config.json` on Windows):

```json
{
  "port": "auto",
  "sit_max_cm": 80.0,
  "stand_min_cm": 100.0,
  "warn_minutes": 25,
  "alert_minutes": 30,
  "stable_samples": 3,
  "stale_seconds": 12,
  "reconnect_seconds": 3
}
```

`"port": "auto"` lets the daemon discover the ESP32 on any USB port.
Set it to a specific path (e.g. `/dev/cu.usbserial-150`, `COM5`) to
pin it. See [`docs/daemon.md`](docs/daemon.md#2-port-discovery-works-on-any-usb-port)
for the full discovery rules.

Reload the daemon after editing:

```bash
# macOS
launchctl unload ~/Library/LaunchAgents/com.umarsource.desk-posture.plist
launchctl load   ~/Library/LaunchAgents/com.umarsource.desk-posture.plist
```

```powershell
# Windows
Stop-ScheduledTask  -TaskName desk-posture
Start-ScheduledTask -TaskName desk-posture
```

## Mobile mode

When you leave the desk with your laptop:

```bash
~/.local/share/desk-posture/daemon.py mobile on
```

Pill shows **💻 carrying laptop** (purple). Daemon stops tracking sit/stand.

When you return:

```bash
~/.local/share/desk-posture/daemon.py mobile off
```

Daemon resumes. Pill goes back to green/yellow/red sit/stand tracking.

## Useful commands

```bash
# Live state (JSON)
~/.local/share/desk-posture/daemon.py status | python3 -m json.tool

# Live log
tail -f ~/Library/Logs/desk-posture.log

# Recalibrate sit / stand (10 s, prints median cm)
~/.local/share/desk-posture/daemon.py calibrate sit
~/.local/share/desk-posture/daemon.py calibrate stand

# Manually adjust config, then reload launchd
$EDITOR ~/.config/desk-posture/config.json
launchctl unload ~/Library/LaunchAgents/com.umarsource.desk-posture.plist
launchctl load   ~/Library/LaunchAgents/com.umarsource.desk-posture.plist
```

## Bonus: OpenSCAD parametric design

The enclosure is fully parametric. Edit `cad/desk_sense_box.scad`, tweak dimensions, and regenerate STLs:

```bash
cd cad
python3 generate_stl.py
```

Supports custom ESP32 board footprints, sensor barrel positions, and wall thicknesses.
