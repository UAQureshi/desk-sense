# `desk-posture` daemon

> Long-lived background process that reads JSON telemetry from the
> desk-sense ESP32 over USB serial, classifies sitting/standing with
> hysteresis, and publishes a tiny JSON state file that the prompt
> pill helpers consume on every prompt.

The daemon source lives in the companion repo
[`terminal-wolverine`](https://github.com/UAQureshi/terminal-wolverine)
under `desk-posture/`. It is a single Python file (`daemon.py`) with
no dependencies beyond `pyserial`.

---

## 1. Architecture at a glance

```
                                                  ┌──────────────────────────┐
ESP32 (firmware/main/main.cpp)                    │  Prompt (zsh / Copilot   │
   └─ UART0 @ 115200, JSON line/sec               │   CLI / Claude Code)     │
              │                                   └──────────────┬───────────┘
              │ USB                                              │ shells out
              ▼                                                  ▼
   /dev/cu.usbserial-XXX (mac/Linux)              posture.sh  / posture.ps1
   COMx (Windows)                                 posture-level.sh / .ps1
              │                                                  │
              ▼                                                  ▼
   ┌──────────────────────────────────┐         reads ┌───────────────────────┐
   │  daemon.py daemon                │────────────►  │  state.json (atomic)  │
   │  - port discovery (VID/PID + glob)│              └───────────────────────┘
   │  - DTR/RTS deasserted on open    │
   │  - 3-sample hysteresis           │
   │  - stale-read auto-reconnect     │
   └──────────────────────────────────┘
```

Telemetry from the firmware is one JSON line per second:

```json
{"seq":1234,"t_ms":1234567,"distance_cm":74.20,"median_cm":74.50,"valid":true}
```

The daemon emits an atomic `state.json` after every line:

```json
{
  "mode": "sitting",          // sitting | standing | transition | mobile | offline
  "since": 1778607912.66,     // epoch when current mode began
  "elapsed_seconds": 487,
  "alert_level": "warn",      // ok | warn | alert | offline | mobile
  "distance_cm": 67.3,
  "median_cm": 67.4,
  "valid": true,
  "updated_at": 1778608399.12,
  "warn_minutes": 25,
  "alert_minutes": 30,
  "port": "/dev/cu.usbserial-150"
}
```

---

## 2. Port discovery (works on any USB port)

The daemon does **not** require a hard-coded device name. On every
(re)connection it asks pyserial for all serial devices
(`serial.tools.list_ports.comports()`) and tries them in this order:

1. An explicit `port` from `config.json` — *unless* it is empty or set
   to `"auto"`.
2. Any device whose USB **VID/PID** matches a known ESP32 USB-serial
   bridge:
   - CH340/CH341 (`0x1A86:0x7523`) — most common on bare ESP32-WROOM
     dev-boards.
   - CH9102 (`0x1A86:0x55D4`)
   - Silicon Labs CP210x family (`0x10C4:0xEA60`, `0xEA70`)
   - FTDI FT232/FT2232/FT232H (`0x0403:0x6001/0x6010/0x6014`)
   - Espressif native USB (`0x303A:0x1001`, `0x303A:0x4001`)
3. Any device whose description / manufacturer / hwid contains
   `ch340`, `ch341`, `cp210`, `ftdi`, `silicon labs`, `usbserial`,
   `usbmodem`, `wchusbserial`, `esp32`, `espressif`.
4. Glob fallbacks from `port_globs` (Mac `/dev/cu.usbserial-*`,
   Linux `/dev/ttyUSB*`, …).
5. Anything else `list_ports` surfaced (last resort).

Use `daemon.py ports` to see the ordered list it would try right now:

```sh
python3 ~/.local/share/desk-posture/daemon.py ports
# Candidate ports (in order the daemon would try them):
#   /dev/cu.usbserial-150
#   /dev/cu.debug-console
```

If your ESP32 board uses a chip not in the list, just add the VID/PID
to `KNOWN_USB_IDS` in `daemon.py` (PR welcome) or pin the port name
in `config.json`.

---

## 3. The reset-trap (why "desk offline" can be a lie)

ESP32 dev-boards wire the USB-serial bridge's **DTR -> EN** and
**RTS -> GPIO0** so that flashing tools can pulse the chip in and out
of bootloader mode. Pyserial's default behaviour is to **assert** both
lines when opening the port, which holds the chip permanently in
reset and produces zero telemetry. Symptom: `state.json` says
`"mode": "offline"` and the log spams `no data for Ns — marking
offline` even though the board is plugged in and the firmware works.

The daemon avoids this by constructing the `Serial` object without
auto-opening, clearing both lines, then opening:

```python
ser = serial.Serial()
ser.port = port
ser.baudrate = cfg["baud"]
ser.timeout = 2.0
ser.dtr = False    # DTR -> EN  (don't reset the chip)
ser.rts = False    # RTS -> GPIO0 (don't enter bootloader)
ser.open()
```

If you ever debug this manually, the same trick works in a one-liner:

```sh
python3 - <<'PY'
import serial
s = serial.Serial(); s.port = "/dev/cu.usbserial-150"
s.baudrate = 115200; s.timeout = 3
s.dtr = False; s.rts = False
s.open()
for _ in range(5):
    print(s.readline())
PY
```

---

## 4. Hysteresis and alerting

| Field           | Default | Meaning                                                        |
| --------------- | ------- | -------------------------------------------------------------- |
| `sit_max_cm`    | `80.0`  | Median <= this cm is classified as **sitting**.                |
| `stand_min_cm`  | `100.0` | Median >= this cm is classified as **standing**.               |
| `stable_samples`| `3`     | Consecutive matching readings required before mode flips.      |
| `warn_minutes`  | `25`    | After this many minutes in one mode -> `alert_level=warn`.     |
| `alert_minutes` | `30`    | After this many minutes -> `alert_level=alert` (red pill).     |
| `stale_seconds` | `12`    | If no data for this long, mark offline + close & re-discover.  |
| `reconnect_seconds` | `3` | Sleep between failed reconnect attempts.                       |

Calibrate with the desk in each position:

```sh
python3 ~/.local/share/desk-posture/daemon.py calibrate sit   --seconds 10
python3 ~/.local/share/desk-posture/daemon.py calibrate stand --seconds 10
```

Then edit `config.json`:

* `sit_max_cm`   ≈ sit median + 10 cm
* `stand_min_cm` ≈ stand median - 10 cm

The 20 cm hysteresis margin between them prevents flapping while the
desk is moving.

---

## 5. Where things live (per OS)

|                | macOS                                            | Linux                                   | Windows                                                    |
| -------------- | ------------------------------------------------ | --------------------------------------- | ---------------------------------------------------------- |
| Daemon binary  | `~/.local/share/desk-posture/daemon.py`          | `~/.local/share/desk-posture/daemon.py` | `%LOCALAPPDATA%\desk-posture\bin\daemon.py`                |
| Config         | `~/.config/desk-posture/config.json`             | same                                    | `%APPDATA%\desk-posture\config.json`                       |
| State file     | `~/.local/state/desk-posture/state.json`         | same                                    | `%LOCALAPPDATA%\desk-posture\state\state.json`             |
| Log            | `~/Library/Logs/desk-posture.log`                | `~/.local/state/desk-posture/desk-posture.log` | `%LOCALAPPDATA%\desk-posture\logs\desk-posture.log` |
| Pill helpers   | `~/.config/oh-my-posh/posture{,-level}.sh`       | same                                    | `%USERPROFILE%\.config\oh-my-posh\posture{,-level}.{sh,ps1}` |
| Service unit   | `~/Library/LaunchAgents/com.umarsource.desk-posture.plist` | (systemd user unit, optional) | Scheduled Task `desk-posture` (per user, runs at logon)    |

The bash pill helpers (`posture.sh`, `posture-level.sh`) probe both
the Unix and Windows state-file locations, so they work unchanged in
Git Bash / MSYS / WSL on Windows.

---

## 6. Install & uninstall

### macOS (and Linux with launchd-equivalent — see notes)

```sh
git clone https://github.com/UAQureshi/terminal-wolverine ~/source/terminal-wolverine
cd ~/source/terminal-wolverine/desk-posture
./install.sh
```

What the script does:

1. `pip install --user pyserial` (skipped if already importable).
2. Copies `daemon.py` -> `~/.local/share/desk-posture/`.
3. Writes `~/.config/desk-posture/config.json` from
   `config.example.json` (only if missing — never overwrites).
4. Copies `posture.sh` and `posture-level.sh` to
   `~/.config/oh-my-posh/`.
5. Renders `com.umarsource.desk-posture.plist.in` -> 
   `~/Library/LaunchAgents/com.umarsource.desk-posture.plist` and
   `launchctl load -w` it. `KeepAlive=true` means launchd respawns
   the daemon if it ever exits (e.g. if the USB cable is yanked).

Manage the daemon:

```sh
# Status
launchctl list | grep desk-posture
python3 ~/.local/share/desk-posture/daemon.py status | python3 -m json.tool

# Stop / start
launchctl unload ~/Library/LaunchAgents/com.umarsource.desk-posture.plist
launchctl load   ~/Library/LaunchAgents/com.umarsource.desk-posture.plist

# Logs
tail -f ~/Library/Logs/desk-posture.log

# Discover ports right now
python3 ~/.local/share/desk-posture/daemon.py ports

# Mobile mode (suppress the pill while away from the desk)
python3 ~/.local/share/desk-posture/daemon.py mobile on
python3 ~/.local/share/desk-posture/daemon.py mobile off
```

Uninstall:

```sh
launchctl unload ~/Library/LaunchAgents/com.umarsource.desk-posture.plist
rm  ~/Library/LaunchAgents/com.umarsource.desk-posture.plist
rm -rf ~/.local/share/desk-posture ~/.local/state/desk-posture ~/.config/desk-posture
```

### Windows 10/11

Prereqs:

- Python 3.9+ (`python.org` installer or Microsoft Store) on `PATH`.
- The CH340/CP210x driver — almost always picked up automatically by
  Windows Update; if Device Manager shows a yellow `!` on `USB-Serial`,
  install the chip-vendor driver
  ([CH340 driver from WCH](https://www.wch-ic.com/downloads/CH341SER_EXE.html)
  or
  [CP210x VCP from Silicon Labs](https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers)).

Install (no admin needed):

```powershell
git clone https://github.com/UAQureshi/terminal-wolverine $env:USERPROFILE\source\terminal-wolverine
cd $env:USERPROFILE\source\terminal-wolverine\desk-posture
pwsh -ExecutionPolicy Bypass -File .\install.ps1
```

What the script does:

1. Resolves Python (`pythonw.exe` preferred — runs without a console
   window — falls back to `python.exe` / `py.exe`).
2. `pip install --user pyserial` (idempotent).
3. Copies `daemon.py` -> `%LOCALAPPDATA%\desk-posture\bin\`.
4. Writes `%APPDATA%\desk-posture\config.json` from the example
   (only if missing).
5. Copies all four prompt helpers (`posture.sh`, `posture-level.sh`,
   `posture.ps1`, `posture-level.ps1`) to
   `%USERPROFILE%\.config\oh-my-posh\`.
6. Registers a per-user **Scheduled Task** named `desk-posture`:
   - Triggered at logon for the current user.
   - `RestartInterval = 1 minute`, `RestartCount = 999` so Windows
     respawns the daemon if it ever exits.
   - `LogonType = Interactive`, `RunLevel = Limited` — no admin
     elevation, runs in the user session so it can see USB devices.
   - `ExecutionTimeLimit = 0` (no time limit — it's a long-running
     daemon).
7. `Start-ScheduledTask` immediately so you don't have to log out.

Manage the daemon:

```powershell
# Status
Get-ScheduledTask -TaskName desk-posture | Get-ScheduledTaskInfo
Get-Content "$env:LOCALAPPDATA\desk-posture\state\state.json"

# Stop / start
Stop-ScheduledTask  -TaskName desk-posture
Start-ScheduledTask -TaskName desk-posture

# Logs
Get-Content "$env:LOCALAPPDATA\desk-posture\logs\desk-posture.log" -Tail 50 -Wait

# Discover candidate COM ports
python "$env:LOCALAPPDATA\desk-posture\bin\daemon.py" ports

# Mobile mode
python "$env:LOCALAPPDATA\desk-posture\bin\daemon.py" mobile on
python "$env:LOCALAPPDATA\desk-posture\bin\daemon.py" mobile off
```

Uninstall:

```powershell
pwsh -File .\install.ps1 -Uninstall
# (then delete %LOCALAPPDATA%\desk-posture and %APPDATA%\desk-posture if you want a clean wipe)
```

### Linux (DIY)

The daemon itself runs unchanged on Linux. There is no install script
yet — write a one-shot user systemd unit:

```ini
# ~/.config/systemd/user/desk-posture.service
[Unit]
Description=desk-posture daemon
After=default.target

[Service]
Type=simple
ExecStart=%h/.local/share/desk-posture/daemon.py daemon
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
```

```sh
cp daemon.py ~/.local/share/desk-posture/
cp posture*.sh ~/.config/oh-my-posh/
systemctl --user daemon-reload
systemctl --user enable --now desk-posture
```

You may also need to add yourself to the `dialout` (Debian/Ubuntu) or
`uucp` (Arch) group to read `/dev/ttyUSB*` without root.

---

## 7. Troubleshooting cookbook

| Symptom                                                          | What's happening                                                | Fix                                                                                              |
| ---------------------------------------------------------------- | --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Pill says `❓ desk offline`, log says `no data for Ns`            | Port opened but daemon is reading b''. Reset-trap (DTR/RTS).    | Already fixed in `daemon.py`. If you see this on an old install, re-run `install.sh`.            |
| `no candidate serial ports found`                                | `list_ports` saw nothing matching, no glob hit.                 | Run `daemon.py ports`. Check Device Manager / `ls /dev/cu.*` / `lsusb`. Install vendor driver.   |
| `Resource busy` opening port                                     | Another process holds the port (`screen`, `idf.py monitor`, …). | Quit the other tool. On macOS, `lsof /dev/cu.usbserial-150` to find the holder.                  |
| Pill works but always shows `transition`                         | Median is between `sit_max_cm` and `stand_min_cm`.              | Recalibrate, or widen the gap by lowering `sit_max_cm` / raising `stand_min_cm`.                 |
| Pill flaps between sitting/standing                              | `stable_samples` too low, or sensor noise too high.             | Raise `stable_samples` to 5; check sensor mounting; verify HC-SR04**P** (3.3 V) not bare HC-SR04. |
| Windows: `python` not found                                      | Python not on PATH or installed via Store with no PATH alias.   | Install python.org build, tick **"Add Python to PATH"**, re-run `install.ps1`.                   |
| Replugging USB into a different port stops telemetry             | Daemon held an old fd; new device got a new name.               | Already fixed: `stale_seconds` triggers a re-discovery. Check the log for `closing & re-discovering`. |
| `mode` updates but pill still grey                               | Pill helper using stale state path.                             | Re-run installer (helpers were updated to probe both Unix and Windows paths).                    |

---

## 8. Manual smoke test (mac/Linux)

```sh
# 1. Stop the daemon so we can grab the port
launchctl unload ~/Library/LaunchAgents/com.umarsource.desk-posture.plist

# 2. Run in the foreground with verbose output
python3 ~/.local/share/desk-posture/daemon.py daemon
# Ctrl-C to stop, then `launchctl load …` to bring the service back.
```

You should see lines like:

```
2026-05-12 19:45:09 INFO opened /dev/cu.usbserial-150 @ 115200 baud
2026-05-12 19:45:12 INFO mode -> sitting (median=55.6)
```
