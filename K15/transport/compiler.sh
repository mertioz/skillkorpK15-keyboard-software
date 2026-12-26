#!/bin/bash
# Compilation facultative depuis les sources, avec clang, lld et MinGW i686.
set -eu
cd "$(dirname "$0")"/../..
mkdir -p .analyse/tmp .analyse/compilation
export TMPDIR="$PWD/.analyse/tmp"
tool="${MINGW_ROOT:-/usr/i686-w64-mingw32}"
if [[ ! -f "$tool/include/windows.h" ]];then
    echo "Indiquer MINGW_ROOT vers les en-têtes et le CRT MinGW i686." >&2
    exit 1
fi
for file in collections:K15Linux rapports:K15; do
    clang --target=i686-w64-windows-gnu --sysroot="$tool" -Os \
      -fno-stack-protector -fno-builtin -nostdlib -shared -fuse-ld=lld \
      -Wl,--kill-at,-entry,DllMain@12,--no-insert-timestamp \
      -o ".analyse/compilation/${file#*:}.dll" "K15/transport/${file%:*}.c" -lkernel32
done
