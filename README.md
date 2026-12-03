# hid-toolkit

HID injection payloads for **ATtiny85 (Digispark)** and **Raspberry Pi Pico**.
Built for authorized penetration testing and CTF lab environments.

**FOR AUTHORIZED TESTING AND CTF ENVIRONMENTS ONLY. Never use against systems
you do not own or have explicit written permission to test.**

---

## ATtiny85 / Digispark (`attiny85/`)

Payloads for the Digispark ATtiny85 running DigiKeyboard.h.

| File | What it does |
|---|---|
| `dropper.ino` | BITS download → `%TEMP%`, schtasks SYSTEM persistence, run |
| `wifi_stealer.ino` | Enumerate saved WLAN profiles, extract keys, POST to listener |
| `keylogger.ino` | Drop a b64-encoded PS keylogger, run detached, POST+delete after N min |
| `sam_dump.ino` | UAC bypass (fodhelper) → `reg save SAM+SYSTEM` → curl upload |
| `uac_bypass.ino` | Reusable elevated-CMD building block via fodhelper registry hijack |
| `common.h` | Shared helpers: `blink()`, `hiddenPS()`, `hiddenCMD()`, `uacYes()` |

### Flash instructions

1. Install [Arduino IDE](https://arduino.cc/en/software) + Digistump AVR board package.
2. `Sketch → Include Library → Add .ZIP Library` — add DigiKeyboard.h if missing.
3. Edit config `#define` lines at top of each `.ino`.
4. Board: `Digispark (Default - 16.5MHz)`, programmer: `Micronucleus`.
5. Click Upload. When prompted, plug in the Digispark.

**Note:** `common.h` must be in the same folder as the `.ino` file you are flashing.

---

## Raspberry Pi Pico (`pico/`)

A minimal original DuckyScript interpreter in CircuitPython, plus payload scripts.

### Engine (`pico/engine/`)

| File | Role |
|---|---|
| `boot.py` | Startup: setup-mode gate (hold GP15 low), HID/storage config |
| `runner.py` | `DuckyRunner` class: full DuckyScript parser and executor |
| `code.py` | Entry point: runs `/payloads/active.dd` |

### Payloads (`pico/payloads/`)

| File | What it does |
|---|---|
| `dropper.dd` | BITS download, schtasks persistence |
| `wifi_steal.dd` | Enumerate + POST saved Wi-Fi credentials |
| `reverse_shell.dd` | Download and run a reverse shell |

### Setup instructions

1. Flash [CircuitPython](https://circuitpython.org/board/raspberry_pi_pico/) to your Pico.
2. Install libraries on the Pico's `lib/` folder:
   - `adafruit_hid` (from [Adafruit CircuitPython HID](https://github.com/adafruit/Adafruit_CircuitPython_HID))
   - `adafruit_debouncer` (from Adafruit CircuitPython Bundle)
3. Copy `pico/engine/boot.py`, `runner.py`, `code.py` to the root of CIRCUITPY.
4. Create a `payloads/` folder on CIRCUITPY.
5. Copy the desired `.dd` payload to `payloads/active.dd`.
6. Edit LHOST, port, and URL values inside the `.dd` file.
7. Set up mode: wire a button between **GP15** and **GND**. Hold it on boot to prevent execution and mount CIRCUITPY as writable storage.

### DuckyScript quick reference

```
REM this is a comment
DELAY 500
DEFAULT_DELAY 100
JITTER 20
STRING hello world
GUI r
CTRL ALT DELETE
SHIFT F10
ENTER
REPEAT 3
LED_G
LED_R
```

---

## Design notes

**ATtiny85:** Every payload uses `-WindowStyle Hidden` on PowerShell and
avoids GUI navigation. Privilege escalation uses the fodhelper registry
hijack rather than clicking through UAC menus — no GUI interaction means
no on-screen flash. Payloads are structured with a shared `common.h` so the
pattern stays consistent and easy to audit.

**Pico engine:** Written from scratch as a class-based DuckyScript runner.
Key design choices vs. most pico-ducky forks:
- Single `DuckyRunner` class with explicit state (no global variables)
- Jitter support (random ± delay per line) for timing variation
- `REPEAT` replays the previous command without re-parsing the whole script
- `LED_R` / `LED_G` as named signals rather than raw `ATTACKMODE` syntax

---

## Listener setup (quick reference)

| Need | Command |
|---|---|
| HTTP file server (dropper/shell) | `python3 -m http.server 8000` |
| Credential collector (POST body) | `python3 -m uploadserver 8080` |
| Reverse shell | `nc -lvnp 4444` |
