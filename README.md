# skillkorpK15 keyboard software

Pilote Linux et lanceur pour le **SkillKorp K15 USB** (`258a:0049`, BY916 RGB), testés sur CachyOS avec KDE Plasma et Wayland. L’interface française du fabricant fonctionne dans un préfixe Wine dédié. Un service Python communique avec le clavier via `hidraw`.

Le dépôt contient les sources de l’adaptation Linux. **Il faut fournir son propre installateur Windows** pour préparer l’interface. Le script extrait les ressources localement sans exécuter l’installateur. Il compile les deux bibliothèques de compatibilité et adapte une copie de l’application.

## Démarrage sur CachyOS

Depuis un compte utilisateur normal dans une session Wayland, installer les dépendances et cloner le dépôt.

```bash
sudo pacman -S --needed git wine bubblewrap python pyside6 acl polkit innoextract clang lld mingw-w64-headers mingw-w64-crt
git clone https://github.com/mertioz/skillkorpK15-keyboard-software.git
cd skillkorpK15-keyboard-software
```

Utiliser le fichier constructeur `SkillKorpK15SetupV1.020230922.exe`. Seule la version de SHA-256 `fcbd62b57e100d4f5f090c273e0839c9a5120a25e6872b519e28a8c9664b3c0b` est prise en charge. Adapter le chemin ci-dessous à l’emplacement du fichier.

```bash
./preparer.sh "$HOME/Téléchargements/SkillKorpK15SetupV1.020230922.exe"
./"SkillKorp K15.sh"
```

La préparation ne se fait qu’une fois. Pour les lancements suivants, utiliser uniquement la deuxième commande. Si les en-têtes MinGW i686 sont ailleurs, définir `MINGW_ROOT` sur le répertoire contenant `include/windows.h` et `lib/libkernel32.a`.

## Utilisation

Brancher un seul K15. Au besoin, le lanceur demande un accès temporaire à l’interface USB identifiée. Cet accès disparaît au débranchement. Ne pas exécuter Wine ou le lanceur avec `sudo`.

- **Éclairage** — choisir un effet, une couleur et les paramètres disponibles. La première modification demande une confirmation pour la session.
- **Affectations et macros** — sélectionner une touche, sauvegarder puis appliquer. L’écriture des affectations exige une confirmation distincte. Un refus peut laisser le changement dans le profil logiciel.
- **Sauvegardes** — le menu de l’icône K15 dans la zone de notification permet de restaurer l’éclairage ou les affectations. Le dossier `Echanges/` est visible sous `Z:\Echanges` dans Wine.

Le logiciel sauvegarde et relit le profil, la palette et la table des touches. **Les macros et les groupes de couleurs du mode jeu ne sont pas sauvegardés par le pilote.** Les remplacer peut effacer leur contenu antérieur. Garder le clavier branché pendant le transfert.

## Tests et limites

Le rétroéclairage fixe a été vérifié visuellement sur un K15 physique. Les tests d’intégration ont parcouru les 22 modes et exercé les affectations et les macros avec des écritures simulées. La couverture matérielle de ces fonctions reste partielle.

```bash
# Tests hors ligne, sans accès USB ni installateur
python -B K15/test_k15.py -v

# Diagnostic du K15 connecté, application fermée
python -B K15/materiel.py
```

Les [notes de protocole](K15/PROTOCOLE.md) décrivent les blocs HID. Wine fonctionne sans réseau dans un environnement Bubblewrap dédié. Le lien d’assistance Internet du fabricant est indisponible.

## Licence

Le code original de cette adaptation est sous [licence MIT](LICENSE). Projet indépendant. Le logiciel Windows, ses ressources et les marques restent la propriété de leurs titulaires et sont exclus du dépôt, ainsi que les profils et sauvegardes personnels.
