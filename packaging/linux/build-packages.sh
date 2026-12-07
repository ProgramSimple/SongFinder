#!/usr/bin/env bash
# Build the Song Finder .deb and .rpm packages.
#
# The build runs inside an Ubuntu 22.04 container so the bundled binaries only need
# glibc 2.35, which means they run on Ubuntu 22.04+, Debian 12+ and current Fedora.
# Needs podman or docker. Output: dist/songfinder_<version>_amd64.deb and
# dist/songfinder-<version>-1.x86_64.rpm
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMAGE="docker.io/library/ubuntu:22.04"
UV_VERSION="0.9.5"
NFPM_VERSION="2.43.0"
PYTHON_VERSION="3.12"

if [[ "${SONGFINDER_IN_CONTAINER:-}" != "1" ]]; then
    ENGINE="${CONTAINER_ENGINE:-$(command -v podman || command -v docker || true)}"
    if [[ -z "$ENGINE" ]]; then
        echo "Install podman or docker first." >&2
        exit 1
    fi
    mkdir -p "$ROOT/dist"
    OWNER_ARGS=()
    if [[ "$(basename "$ENGINE")" == docker ]]; then
        # Rootful docker writes files as root; hand them back to you. (Rootless podman already maps root to you.)
        OWNER_ARGS=(-e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)")
    fi
    exec "$ENGINE" run --rm \
        -e SONGFINDER_IN_CONTAINER=1 \
        "${OWNER_ARGS[@]}" \
        -v "$ROOT:/src:ro,Z" \
        -v "$ROOT/dist:/out:Z" \
        "$IMAGE" bash /src/packaging/linux/build-packages.sh
fi

# ---------------- inside the container ----------------
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
    ca-certificates curl binutils file \
    libpulse0 libgl1 libegl1 libfontconfig1 libfreetype6 libdbus-1-3 \
    libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 \
    libxcb-shape0 libxcb-randr0 libxcb-render-util0 libxcb-image0 libxcb-xkb1 \
    libwayland-client0 libwayland-cursor0 libwayland-egl1 libglib2.0-0 > /dev/null

WORK=/tmp/build
mkdir -p "$WORK/tools"
tar -C /src --exclude=./.venv --exclude=./build --exclude=./dist --exclude='*.egg-info' -cf - . | tar -C "$WORK" -xf -
cd "$WORK"

curl -fsSL "https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/uv-x86_64-unknown-linux-gnu.tar.gz" \
    | tar -xz -C tools --strip-components=1
curl -fsSL "https://github.com/goreleaser/nfpm/releases/download/v${NFPM_VERSION}/nfpm_${NFPM_VERSION}_Linux_x86_64.tar.gz" \
    | tar -xz -C tools nfpm

export UV_PYTHON_INSTALL_DIR="$WORK/python"
tools/uv venv --quiet --python "$PYTHON_VERSION" "$WORK/venv"
tools/uv pip install --quiet --python "$WORK/venv/bin/python" ".[build]"

QT_QPA_PLATFORM=offscreen "$WORK/venv/bin/python" packaging/make_icons.py build/icons
"$WORK/venv/bin/pyinstaller" --noconfirm --log-level WARN \
    --distpath build/bundle --workpath "$WORK/pyi" packaging/songfinder.spec

# Guard against bundling system graphics-stack libraries (see HOST_LIBRARIES in songfinder.spec).
if ls build/bundle/songfinder/_internal | grep -E '^(libstdc\+\+|libgcc_s|libgbm|libEGL|libGL|libexpat|libz)\.so'; then
    echo "System libraries were bundled; they break the graphics driver on newer distributions." >&2
    exit 1
fi

# The bundle must start: load every screen offscreen.
QT_QPA_PLATFORM=offscreen build/bundle/songfinder/songfinder --smoke-test

VERSION="$("$WORK/venv/bin/python" -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])")"
export VERSION
tools/nfpm package --config packaging/linux/nfpm.yaml --packager deb --target /out/
tools/nfpm package --config packaging/linux/nfpm.yaml --packager rpm --target /out/
if [[ -n "${HOST_UID:-}" ]]; then chown "$HOST_UID:$HOST_GID" /out/songfinder*; fi
ls -lh /out
