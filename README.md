# MX Master 2S – Ubuntu Setup

Configuration for getting Logitech MX Master 2S gesture button, volume/media controls, and smooth hi-res scrolling working on Ubuntu using [`logid`](https://github.com/PixlOne/logiops).

Logitech's official gesture support (Logi Options) only exists for Windows/macOS. On Linux, the thumb button is only seen as a raw button press — `logid` is a community daemon that adds gesture support back.

## What this gives you

| Action | Result |
|---|---|
| Tap thumb button | Play / Pause media |
| Hold thumb button + swipe up | Volume up |
| Hold thumb button + swipe down | Volume down |
| Hold thumb button + swipe left | Previous track |
| Hold thumb button + swipe right | Next track |
| Scroll wheel | Smooth hi-res scrolling |

## Requirements

- Ubuntu (tested on 22.04 / 24.04, should work on most recent versions)
- Logitech MX Master 2S connected via Unifying receiver or Bluetooth
- `sudo` access

## Install

```bash
git clone https://github.com/<your-username>/mx-master-2s-ubuntu.git
cd mx-master-2s-ubuntu
chmod +x scripts/install.sh
./scripts/install.sh
```

This will:
1. Install build dependencies
2. Clone and build [logiops](https://github.com/PixlOne/logiops) from source
3. Install the provided `logid.cfg`
4. Stop Solaar if it's running (it conflicts with logid)
5. Enable and start the `logid` systemd service

## Manual install

If you'd rather do it step by step:

```bash
sudo apt update
sudo apt install cmake libevdev-dev libudev-dev libconfig++-dev git build-essential

git clone https://github.com/PixlOne/logiops.git
cd logiops
mkdir build && cd build
cmake ..
make -j$(nproc)
sudo make install

sudo cp ../../logid.cfg /etc/logid.cfg

sudo systemctl enable logid
sudo systemctl start logid
```

## Verify it's working

```bash
sudo systemctl status logid
```

You should see `active (running)` and a line like:
```
[INFO] Device found: Wireless Mouse MX Master 2S on /dev/hidraw4:255
```

## Customizing gestures

Edit `/etc/logid.cfg`, then restart:

```bash
sudo systemctl restart logid
```

Full key names for remapping: [Linux `input-event-codes.h` reference](https://github.com/torvalds/linux/blob/master/include/uapi/linux/input-event-codes.h)

Common ones:
- `KEY_LEFTMETA` — Super/Windows key
- `KEY_VOLUMEUP` / `KEY_VOLUMEDOWN` / `KEY_MUTE`
- `KEY_PLAYPAUSE` / `KEY_NEXTSONG` / `KEY_PREVIOUSSONG`

## Checking battery percentage

`logid` doesn't expose battery percentage (this was requested and never implemented upstream). Instead of running Solaar's full GUI in the background (which conflicts with `logid` for device access), use the included standalone script — it talks directly to the mouse over HID++ 2.0 and exits immediately after printing the result.

```bash
pip install -r requirements.txt --break-system-packages

# Find your device's hidraw path
sudo journalctl -u logid -n 20 --no-pager | grep "Device found"

# Then run (replace hidraw4 with your actual path)
sudo python3 scripts/battery_check.py /dev/hidraw4
```

If connected via a Unifying receiver instead of direct Bluetooth, you may also need to pass a device index (try 0x01–0x06):
```bash
sudo python3 scripts/battery_check.py /dev/hidraw4 0x01
```

> This script was written against the documented HID++ 2.0 spec but hasn't been validated across every MX Master 2S firmware revision. If it doesn't return a percentage on your unit, open an issue with the error output.

## If Solaar keeps stealing the device from logid

Solaar's package installs a **system-wide** autostart entry (`/etc/xdg/autostart/solaar.desktop`), so it can relaunch on login even if you never added it to your personal autostart list. If `logid` fails to grab the device (check with `journalctl -u logid -n 20 --no-pager` — look for `Failed to add device` warnings), Solaar's GUI is very likely already running and holding it.

Fix:
```bash
mkdir -p ~/.config/autostart
cp /etc/xdg/autostart/solaar.desktop ~/.config/autostart/solaar.desktop
```
Then edit `~/.config/autostart/solaar.desktop` and add:
```
X-GNOME-Autostart-enabled=false
```
This disables autostart for your user only. Quit Solaar from its GUI (or `pkill -f solaar`) any time it's open, then restart logid:
```bash
sudo systemctl restart logid
```

## Troubleshooting

**Solaar shows "No supported device found"**
Expected if `logid` already has the device open. Not an issue.

**Gestures don't fire in any direction (only tap/`None` works)**
This is a known upstream bug on some MX Master units where directional swipe events aren't delivered to `logid`, so every gesture falls back to the `None` action. Track it here: [PixlOne/logiops issues](https://github.com/PixlOne/logiops/issues). No reliable fix yet beyond trying `mode: "OnFewPixels"` with an explicit `threshold` value in the gesture block.

**Scroll wheel feels slow / not matching Windows**
Make sure `hiresscroll.hires` is set to `true` in `/etc/logid.cfg`, then `sudo systemctl restart logid`.

**Settings reset after sleep/wake**
Some users see logid needing a restart after suspend. If this happens often, add a systemd sleep hook to auto-restart `logid` on resume (open an issue here and it can be added to this repo).

## License

MIT — use freely, PRs welcome.
