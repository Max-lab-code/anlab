#!/bin/sh
# Sets up Anlab once (about 4 GB, everything inside the folder tools/). Needs only macOS and internet.
# Downloads: uv (Python package manager), Python 3.13, spektrafilm with its
# dependencies, and Sony-PMCA-RE (only needed to install the camera app).
# Nothing outside this folder is changed.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
T="$ROOT/tools"
mkdir -p "$T/uv" "$T/dl" "$T/pmca"
export UV_PYTHON_INSTALL_DIR="$T/python" UV_CACHE_DIR="$T/uv-cache" UV_NO_MODIFY_PATH=1

case "$(uname -m)" in
    arm64) UV_ARCH=aarch64 ;;
    x86_64) UV_ARCH=x86_64 ;;
    *) echo "Unsupported Mac: $(uname -m)"; exit 1 ;;
esac
if [ ! -x "$T/uv/uv" ]; then
    curl -fsSL -o "$T/dl/uv.tar.gz" "https://github.com/astral-sh/uv/releases/download/0.9.5/uv-$UV_ARCH-apple-darwin.tar.gz"
    tar -xzf "$T/dl/uv.tar.gz" -C "$T/uv" --strip-components=1
fi
"$T/uv/uv" python install --no-bin 3.13
# spektrafilm, the exact version Anlab was tuned with (download as archive, no git needed)
SPEKTRA=3bb2c2d2801ff68b92019cf1dbcbb133d60832bc
if [ ! -d "$T/spektrafilm" ]; then
    curl -fsSL -o "$T/dl/spektrafilm.tar.gz" "https://github.com/andreavolpato/spektrafilm/archive/$SPEKTRA.tar.gz"
    mkdir -p "$T/spektrafilm.part"
    tar -xzf "$T/dl/spektrafilm.tar.gz" -C "$T/spektrafilm.part" --strip-components=1
    mv "$T/spektrafilm.part" "$T/spektrafilm"
fi
PY=$(ls -d "$T"/python/cpython-3.13*/bin/python3.13 | head -1)
# The environment points to Python by full path: rebuild it if the Anlab folder was moved
if ! grep -qxF "home = $(dirname "$PY")" "$T/labor-venv/pyvenv.cfg" 2>/dev/null; then
    rm -rf -- "$T/labor-venv"
    "$T/uv/uv" venv -q --python "$PY" "$T/labor-venv"
fi
VIRTUAL_ENV="$T/labor-venv" "$T/uv/uv" pip install -q -e "$T/spektrafilm"

# Sony-PMCA-RE (MIT license, https://github.com/ma1co/Sony-PMCA-RE), official release, checked
PMCA="$T/pmca/pmca-console-v0.18-osx"
if [ ! -x "$PMCA" ]; then
    curl -sSL -o "$PMCA.part" https://github.com/ma1co/Sony-PMCA-RE/releases/download/v0.18/pmca-console-v0.18-osx
    echo "08e87d646fe9e80f9e2265dda5a024440fdb3c512f5e2094f2bb349d0213ebbc  $PMCA.part" | shasum -a 256 -c -s \
        || { rm -f "$PMCA.part"; echo "Sony-PMCA-RE download does not match the expected checksum."; exit 1; }
    mv "$PMCA.part" "$PMCA" && chmod +x "$PMCA"
fi
# Anlab.app: double-click to start (built locally with macOS tools, nothing downloaded)
APP="$ROOT/Anlab.app"
rm -rf -- "$APP"
osacompile -o "$APP" "$ROOT/scripts/Anlab.applescript"
cp "$ROOT/design/Anlab.icns" "$APP/Contents/Resources/applet.icns"
/usr/libexec/PlistBuddy -c "Delete :CFBundleIconName" "$APP/Contents/Info.plist" 2>/dev/null || true
rm -f -- "$APP/Contents/Resources/Assets.car"
codesign --force --sign - "$APP" >/dev/null 2>&1 || true
touch "$APP"

echo "Anlab is set up. Double-click Anlab.app (or run: sh scripts/anlab.sh)."
