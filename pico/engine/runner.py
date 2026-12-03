"""
runner.py — DuckyScript interpreter for Raspberry Pi Pico (CircuitPython)

Supports:
  REM / REMARK          comments (ignored)
  DELAY <ms>            wait
  DEFAULT_DELAY <ms>    wait added after every line
  JITTER <ms>           ± random extra on every delay (0 to disable)
  STRING <text>         type text
  ENTER / TAB / SPACE / BACKSPACE / DELETE / ESC / INSERT
  HOME / END / PAGEUP / PAGEDOWN
  UP / DOWN / LEFT / RIGHT
  F1-F12  CAPSLOCK  NUMLOCK  SCROLLLOCK  PRINTSCREEN  PAUSE
  CTRL / ALT / SHIFT / GUI / WINDOWS (modifier prefix)
  Combo: CTRL-ALT DELETE, SHIFT F10, GUI r, etc.
  REPEAT <n>            repeat the previous command n more times
  ATTACKMODE HID        (no-op; kept for script compat)
  LED_R / LED_G         blink built-in LED (R=fast 3×, G=slow 2×)

Usage:
  from runner import DuckyRunner
  r = DuckyRunner()
  r.run_file("/payloads/dropper.dd")
"""

import time
import random
import board
import digitalio
import usb_hid
from adafruit_hid.keyboard import Keyboard
from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS
from adafruit_hid.keycode import Keycode

# ---------------------------------------------------------------------------
# Keycode table: DuckyScript keyword → Keycode constant
# ---------------------------------------------------------------------------
_KC = {
    "ENTER":        Keycode.ENTER,
    "TAB":          Keycode.TAB,
    "SPACE":        Keycode.SPACE,
    "BACKSPACE":    Keycode.BACKSPACE,
    "DELETE":       Keycode.DELETE,
    "ESC":          Keycode.ESCAPE,
    "ESCAPE":       Keycode.ESCAPE,
    "INSERT":       Keycode.INSERT,
    "HOME":         Keycode.HOME,
    "END":          Keycode.END,
    "PAGEUP":       Keycode.PAGE_UP,
    "PAGEDOWN":     Keycode.PAGE_DOWN,
    "UP":           Keycode.UP_ARROW,
    "DOWN":         Keycode.DOWN_ARROW,
    "LEFT":         Keycode.LEFT_ARROW,
    "RIGHT":        Keycode.RIGHT_ARROW,
    "CAPSLOCK":     Keycode.CAPS_LOCK,
    "NUMLOCK":      Keycode.NUM_LOCK,
    "SCROLLLOCK":   Keycode.SCROLL_LOCK,
    "PRINTSCREEN":  Keycode.PRINT_SCREEN,
    "PAUSE":        Keycode.PAUSE,
    "BREAK":        Keycode.PAUSE,
    "F1":  Keycode.F1,  "F2":  Keycode.F2,  "F3":  Keycode.F3,
    "F4":  Keycode.F4,  "F5":  Keycode.F5,  "F6":  Keycode.F6,
    "F7":  Keycode.F7,  "F8":  Keycode.F8,  "F9":  Keycode.F9,
    "F10": Keycode.F10, "F11": Keycode.F11, "F12": Keycode.F12,
    # Modifiers (can be used alone or as prefix)
    "CTRL":    Keycode.CONTROL,  "CONTROL": Keycode.CONTROL,
    "ALT":     Keycode.ALT,
    "SHIFT":   Keycode.SHIFT,
    "GUI":     Keycode.GUI,      "WINDOWS": Keycode.GUI,
    "COMMAND": Keycode.GUI,
}


class DuckyRunner:
    def __init__(self, default_delay: int = 0, jitter: int = 0):
        self._kbd = Keyboard(usb_hid.devices)
        self._layout = KeyboardLayoutUS(self._kbd)
        self._default_delay = default_delay
        self._jitter = jitter
        self._last_line = ""
        self._led = digitalio.DigitalInOut(board.LED)
        self._led.direction = digitalio.Direction.OUTPUT

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run_file(self, path: str) -> None:
        with open(path, "r") as f:
            lines = f.readlines()
        self._exec_lines(lines)

    def run_string(self, script: str) -> None:
        self._exec_lines(script.splitlines(keepends=True))

    # ------------------------------------------------------------------
    # Internal execution
    # ------------------------------------------------------------------

    def _exec_lines(self, lines):
        for raw in lines:
            line = raw.strip()
            if not line:
                continue
            self._exec_line(line)
            self._sleep(self._default_delay)

    def _exec_line(self, line: str) -> None:
        upper = line.upper()

        # -- comments -------------------------------------------------------
        if upper.startswith("REM") or upper.startswith("REMARK"):
            self._last_line = line
            return

        # -- timing ---------------------------------------------------------
        if upper.startswith("DELAY "):
            self._sleep(int(line.split(None, 1)[1]))
            self._last_line = line
            return

        if upper.startswith("DEFAULT_DELAY "):
            self._default_delay = int(line.split(None, 1)[1])
            self._last_line = line
            return

        if upper.startswith("JITTER "):
            self._jitter = int(line.split(None, 1)[1])
            self._last_line = line
            return

        # -- string typing --------------------------------------------------
        if upper.startswith("STRING "):
            text = line[7:]
            self._layout.write(text)
            self._last_line = line
            return

        # -- LED helpers ----------------------------------------------------
        if upper == "LED_R":
            self._blink(3, 0.08)
            return
        if upper == "LED_G":
            self._blink(2, 0.4)
            return

        # -- no-ops for compat ----------------------------------------------
        if upper.startswith("ATTACKMODE") or upper.startswith("ID "):
            self._last_line = line
            return

        # -- repeat ---------------------------------------------------------
        if upper.startswith("REPEAT "):
            n = int(line.split(None, 1)[1])
            for _ in range(n):
                self._exec_line(self._last_line)
                self._sleep(self._default_delay)
            return

        # -- key / combo ----------------------------------------------------
        self._send_combo(line)
        self._last_line = line

    def _send_combo(self, line: str) -> None:
        """Parse a one-line key combo like 'CTRL ALT DELETE' or 'GUI r'."""
        parts = line.split()
        keys = []
        for tok in parts:
            upper = tok.upper()
            if upper in _KC:
                keys.append(_KC[upper])
            else:
                # single character key
                try:
                    kcs = self._layout.keycodes(tok[0])
                    keys.extend(kcs)
                except (ValueError, IndexError):
                    pass
        if keys:
            self._kbd.press(*keys)
            self._kbd.release_all()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _sleep(self, ms: int) -> None:
        if ms <= 0:
            return
        jitter = random.randint(0, self._jitter) if self._jitter else 0
        time.sleep((ms + jitter) / 1000)

    def _blink(self, n: int, period: float) -> None:
        for _ in range(n):
            self._led.value = True
            time.sleep(period / 2)
            self._led.value = False
            time.sleep(period / 2)
