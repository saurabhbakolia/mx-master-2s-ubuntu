#!/usr/bin/env python3
"""
battery_check.py — Reads battery percentage from a Logitech HID++ 2.0
device (e.g. MX Master 2S) directly via /dev/hidrawX, without Solaar.

Usage:
    sudo python3 battery_check.py /dev/hidraw4

Find the right hidraw path with:
    sudo journalctl -u logid -n 20 --no-pager | grep "Device found"
(it prints the path logid is using, e.g. /dev/hidraw4)

Requires: pip install hidapi --break-system-packages
"""

import sys
import time

try:
    import hid
except ImportError:
    print("Missing dependency. Install with:")
    print("  pip install hidapi --break-system-packages")
    sys.exit(1)

# HID++ 2.0 constants
SHORT_MSG = 0x10
LONG_MSG = 0x11
ROOT_INDEX = 0x00
FEATURE_ROOT_GET_FEATURE = 0x00
BATTERY_FEATURE_ID = 0x1000  # Unified Battery feature
BATTERY_FEATURE_ID_ALT = 0x1001  # Battery Voltage feature (older devices)
DEVICE_INDEX = 0xFF  # Wired/direct; use 0x01-0x06 for receiver-paired devices


def send_and_receive(device, report, device_index=DEVICE_INDEX, timeout_ms=1000):
    device.write(report)
    start = time.time()
    while (time.time() - start) < (timeout_ms / 1000):
        resp = device.read(20, timeout_ms=200)
        if resp:
            return resp
    return None


def get_feature_index(device, feature_id, device_index):
    report = [SHORT_MSG, device_index, ROOT_INDEX, FEATURE_ROOT_GET_FEATURE,
              (feature_id >> 8) & 0xFF, feature_id & 0xFF, 0x00]
    resp = send_and_receive(device, report, device_index)
    if not resp:
        return None
    feature_index = resp[4]
    if feature_index == 0:
        return None
    return feature_index


def get_battery_percent(device, feature_index, device_index):
    # Function 0x00 = GetStatus on Unified Battery feature (0x1000)
    report = [SHORT_MSG, device_index, feature_index, 0x00, 0x00, 0x00, 0x00]
    resp = send_and_receive(device, report, device_index)
    if not resp:
        return None
    # Byte 4 typically holds percentage for 0x1000 GetStatus
    return resp[4]


def main():
    if len(sys.argv) < 2:
        print("Usage: sudo python3 battery_check.py /dev/hidrawN [device_index]")
        sys.exit(1)

    path = sys.argv[1]
    device_index = int(sys.argv[2], 0) if len(sys.argv) > 2 else DEVICE_INDEX

    try:
        device = hid.device()
        device.open_path(path.encode())
    except Exception as e:
        print(f"Failed to open {path}: {e}")
        print("Try running with sudo, or double check the path with:")
        print('  sudo journalctl -u logid -n 20 --no-pager | grep "Device found"')
        sys.exit(1)

    device.set_nonblocking(0)

    feature_index = get_feature_index(device, BATTERY_FEATURE_ID, device_index)
    used_feature = BATTERY_FEATURE_ID

    if feature_index is None:
        feature_index = get_feature_index(device, BATTERY_FEATURE_ID_ALT, device_index)
        used_feature = BATTERY_FEATURE_ID_ALT

    if feature_index is None:
        print("Could not find battery feature on this device.")
        print("This device/firmware may not support 0x1000 or 0x1001 battery queries.")
        device.close()
        sys.exit(1)

    percent = get_battery_percent(device, feature_index, device_index)
    device.close()

    if percent is None:
        print("Got a feature index but no response to battery query.")
        print("Try a different device_index (0x01 to 0x06 if using a Unifying receiver).")
        sys.exit(1)

    print(f"Battery: {percent}%")


if __name__ == "__main__":
    main()
