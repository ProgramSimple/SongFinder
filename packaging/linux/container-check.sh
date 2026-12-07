#!/usr/bin/env bash
# Runs inside a clean distribution container (see test-packages.sh).
# $1: command that installs the package plus weston and Mesa.
set -euo pipefail

bash -c "$1" > /tmp/install.log 2>&1 || { tail -n 30 /tmp/install.log; exit 1; }
test -x /usr/bin/songfinder
test -f /usr/share/applications/songfinder.desktop

echo "--- software rendering (offscreen)"
QT_QPA_PLATFORM=offscreen songfinder --smoke-test

# Real OpenGL through the distribution's own Mesa driver, on a headless Wayland compositor.
# This is the path a desktop takes, and where bundled libraries can clash with the system's.
echo "--- OpenGL via Mesa on Wayland"
export XDG_RUNTIME_DIR=/tmp/xdg
mkdir -m 700 -p "$XDG_RUNTIME_DIR"
backend=headless
weston --help 2>&1 | grep -q "headless-backend.so" && backend=headless-backend.so  # weston 9 (Ubuntu 22.04)
weston --backend="$backend" --socket=wayland-9 --idle-time=0 > /tmp/weston.log 2>&1 &
for _ in $(seq 50); do [[ -S "$XDG_RUNTIME_DIR/wayland-9" ]] && break; sleep 0.2; done
[[ -S "$XDG_RUNTIME_DIR/wayland-9" ]] || { echo "weston did not start:"; cat /tmp/weston.log; exit 1; }
WAYLAND_DISPLAY=wayland-9 QT_QPA_PLATFORM=wayland QSG_RHI_BACKEND=opengl songfinder --smoke-test
