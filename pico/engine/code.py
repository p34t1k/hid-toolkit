"""
code.py — entry point, runs /payload.dd on the Pico

CircuitPython executes code.py automatically after boot.py.
Change PAYLOAD_PATH to target a different script.
"""

import time
from runner import DuckyRunner

PAYLOAD_PATH = "/payloads/active.dd"

# Small startup delay to let the host enumerate the HID device
time.sleep(2)

r = DuckyRunner(default_delay=50, jitter=20)
r.run_file(PAYLOAD_PATH)
