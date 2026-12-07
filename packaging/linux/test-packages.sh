#!/usr/bin/env bash
# Install the built packages in clean containers and start the app in each one, both with
# software rendering and with real OpenGL (Mesa) on a headless Wayland compositor.
# Run after build-packages.sh. Needs podman or docker.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENGINE="${CONTAINER_ENGINE:-$(command -v podman || command -v docker)}"
DEB="$(basename "$(ls "$ROOT"/dist/songfinder_*_amd64.deb | tail -n 1)")"
RPM="$(basename "$(ls "$ROOT"/dist/songfinder-*.x86_64.rpm | tail -n 1)")"

check() {
    echo "=== $1"
    "$ENGINE" run --rm \
        -v "$ROOT/dist:/dist:ro,Z" \
        -v "$ROOT/packaging/linux:/scripts:ro,Z" \
        "$1" bash /scripts/container-check.sh "$2"
}

APT="apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq /dist/$DEB weston libgl1-mesa-dri libegl-mesa0"
check docker.io/library/debian:12 "$APT"
check docker.io/library/ubuntu:22.04 "$APT"
check docker.io/library/ubuntu:24.04 "$APT"
check registry.fedoraproject.org/fedora:latest "dnf install -y -q /dist/$RPM weston mesa-dri-drivers mesa-libEGL"
echo "All package checks passed."
