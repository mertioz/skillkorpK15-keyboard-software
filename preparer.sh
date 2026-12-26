#!/usr/bin/env bash
# Préparation locale du logiciel fourni par le propriétaire du K15.
set -euo pipefail
umask 077
if [[ $# != 1 || ! -f "$1" ]]; then
    echo "Usage : ./preparer.sh /chemin/vers/SkillKorpK15SetupV1.020230922.exe" >&2
    exit 2
fi
installer=$(realpath -- "$1")
cd "$(dirname "$(readlink -f "$0")")"
digest=fcbd62b57e100d4f5f090c273e0839c9a5120a25e6872b519e28a8c9664b3c0b
if [[ $(sha256sum < "$installer" | cut -d' ' -f1) != "$digest" ]]; then
    echo "Version non reconnue. Vérifie le SHA-256 indiqué dans le README." >&2
    exit 1
fi
if [[ -e K15/app || -L K15/app ]]; then
    echo "K15/app existe déjà. Aucun fichier n’a été remplacé." >&2
    exit 1
fi
for tool in innoextract python clang ld.lld; do
    command -v "$tool" >/dev/null || { echo "Outil manquant : $tool" >&2; exit 1; }
done
mkdir -p .analyse/tmp
export TMPDIR="$PWD/.analyse/tmp"
staging=$(mktemp -d "$TMPDIR/k15.XXXXXXXX")
trap 'python -B -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$staging"' EXIT
innoextract --silent --language French -d "$staging/extrait" "$installer"
src="$staging/extrait/app"
python -B K15/transport/assembler.py "$src/OemDrv.exe"
K15/transport/compiler.sh
mkdir "$staging/app"
cp -R "$src"/{Cartoon,ET,skins,appico.ico,text.xml} "$staging/app/"
sed 's/^TrayIcon = 3/TrayIcon = 0/' "$src/Cfg.ini" > "$staging/app/Cfg.ini"
cp .analyse/compilation/{K15.exe,K15.dll,K15Linux.dll} "$staging/app/"
mv -T "$staging/app" K15/app
echo "Préparation terminée. Lance maintenant ./SkillKorp\ K15.sh"
