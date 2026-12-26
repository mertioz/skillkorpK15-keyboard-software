#!/bin/bash
set -eu
umask 077
cd "$(dirname "$(readlink -f "$0")")"
mkdir -p .session/{home,cache,run,tmp,bus,prefix} Profils Echanges sauvegardes
export TMPDIR="$PWD/.session/tmp" XDG_CACHE_HOME="$PWD/.session/cache" PYTHONDONTWRITEBYTECODE=1
exec /usr/bin/python -B K15/lancer.py >> .session/k15.log 2>&1
