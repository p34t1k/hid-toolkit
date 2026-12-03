"""
boot.py — Pico startup: setup mode gate + HID device init

Copy both boot.py and runner.py to the root of the Pico's flash
(CIRCUITPY drive). Create a /payloads/ folder and put .dd scripts there.

Setup mode: hold GP15 low at power-on to disable HID and mount as
mass-storage only (safe mode for editing payloads without re-triggering).

Normal mode: Pico registers as HID keyboard and runs /payload.dd.
"""

import board
import digitalio
import storage
import usb_hid
import usb_cdc

# Check setup mode pin (GP15 to GND = setup mode)
_btn = digitalio.DigitalInOut(board.GP15)
_btn.direction = digitalio.Direction.INPUT
_btn.pull = digitalio.Pull.UP

if not _btn.value:
    # Setup mode: storage writable from USB, HID off
    storage.disable_usb_drive()
    usb_hid.disable()
    usb_cdc.enable(console=True)
else:
    # Attack mode: HID on, storage read-only from USB
    storage.disable_usb_drive()
    usb_hid.enable(usb_hid.KEYBOARD)
    usb_cdc.disable()

_btn.deinit()
