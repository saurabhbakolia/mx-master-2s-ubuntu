#!/usr/bin/env bash
# Installs and configures logid for Logitech MX Master 2S on Ubuntu
set -e

echo "==> Installing build dependencies..."
sudo apt update
sudo apt install -y cmake libevdev-dev libudev-dev libconfig++-dev git build-essential

echo "==> Cloning logiops..."
if [ ! -d "$HOME/logiops" ]; then
  git clone https://github.com/PixlOne/logiops.git "$HOME/logiops"
fi

cd "$HOME/logiops"
mkdir -p build
cd build
cmake ..
make -j"$(nproc)"
sudo make install

echo "==> Installing config..."
sudo cp "$(dirname "$0")/../logid.cfg" /etc/logid.cfg

echo "==> Stopping Solaar if running (avoids device conflicts)..."
sudo systemctl stop solaar 2>/dev/null || true

echo "==> Enabling and starting logid service..."
sudo systemctl enable logid
sudo systemctl restart logid

echo "==> Done. Check status with: sudo systemctl status logid"
