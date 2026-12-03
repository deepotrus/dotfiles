#!/bin/bash
# Build and install eww (x11) from ~/.clones/eww with the dotfiles patches.
# Not a stow package: run it from here.
#
#   ./build.sh            clone if missing, apply patches, cargo install
#   ./build.sh --update   also "git pull" first (patches are re-applied)
#
# Patches (git diff format, applied in name order):
#   reload-css.patch   "eww reload-css": swap the styles in place, without closing
#                      and reopening the windows like "eww reload" does. themesel
#                      uses it after a theme change.
#
# After installing, restart the daemon once (the running one is the old binary):
#   eww kill; ~/.dotfiles/bin/eww-start

set -euo pipefail

SRC="$HOME/.clones/eww"
PATCH_DIR="$(dirname "$(readlink -f "$0")")"

if [ ! -d "$SRC/.git" ]; then
    git clone https://github.com/elkowar/eww "$SRC"
fi
cd "$SRC"

# Start from the plain upstream tree, then apply every patch
if ! git diff --quiet; then
    echo "build.sh: resetting local changes in $SRC (the patches are re-applied)"
    git checkout -- .
fi
if [ "${1:-}" = "--update" ]; then
    git pull --ff-only
fi
for patch in "$PATCH_DIR"/*.patch; do
    echo "build.sh: applying $(basename "$patch")"
    git apply "$patch"
done

cargo install --path crates/eww --locked --no-default-features --features x11 --force
echo "build.sh: installed $(~/.cargo/bin/eww --version)"
echo "build.sh: restart the daemon: eww kill; ~/.dotfiles/bin/eww-start"
