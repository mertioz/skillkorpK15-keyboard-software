#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
P="$PWD/.session"
user="$(id -un)"
dst="/test/prefix/drive_c/users/$user/AppData/Local/BY916"
mkdir -p "$P/prefix/drive_c/users/$user/AppData/Local/BY916"
export TMPDIR="$P/tmp"
opts=(--die-with-parent --unshare-all --new-session --clearenv --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/lib /lib --symlink usr/lib /lib64 --symlink usr/bin /bin --proc /proc --dev /dev --bind "$P" /test --bind "$P/tmp" /tmp --ro-bind "$PWD/K15/app" /test/app --bind "$PWD/Profils" "$dst" --bind "$PWD/Echanges" /Echanges --setenv XDG_RUNTIME_DIR /test/run --setenv HOME /test/home --setenv PATH /usr/bin --setenv LANG fr_FR.UTF-8 --setenv USER "$user" --setenv WINEPREFIX /test/prefix --setenv WINEDEBUG -all --setenv WINEDLLOVERRIDES 'mscoree,mshtml,winemenubuilder.exe=' --chdir /test/app)
opts+=(--ro-bind "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" /test/run/wayland-k15 --setenv WAYLAND_DISPLAY wayland-k15)
exec bwrap "${opts[@]}" -- /usr/bin/wine K15.exe
