# Notes de compatibilité K15

L’installeur Inno Setup fourni a pour SHA-256 `fcbd62b57e100d4f5f090c273e0839c9a5120a25e6872b519e28a8c9664b3c0b`. La charge française a été extraite avec innoextract. Le fichier Cfg.ini indique la branche BY916 RGB, KbFw 22, VID 258a et PID 0049. Le clavier raccordé annonce la révision 0103. La détection utilise l’interface USB 01 et l’empreinte du descripteur HID. Le numéro hidraw est redécouvert à chaque ouverture.

La copie privée de OemDrv.exe référence deux bibliothèques d’adaptation propres au K15. Les ressources et la logique de l’application restent celles de l’original. Seule l’option TrayIcon de Cfg.ini est réglée à zéro pour quitter proprement sous Wayland. Les sources du transport sont dans transport/. Pour reconstruire dans .analyse/compilation, utiliser transport/compiler.sh avec les en-têtes et bibliothèques MinGW i686, puis python -B transport/assembler.py sur le OemDrv.exe extrait. Les sorties de compilation n’écrasent pas le programme utilisé.

## Blocs HID

Les valeurs de commandes et de pages ci-dessous sont en hexadécimal. Les longueurs sont en octets. L’interface de commande utilise le rapport 05, l’interface de données le rapport 06.

| Bloc | Lecture | Écriture | Page | Charge utile |
|---|---|---|---|---|
| Profil | 83 | 03 | B6 | 254 |
| Palette | 88 | 08 | B8 | 1024 |
| Affectations | 84 | 04 | D4 | 1024 |
| Groupes de jeu | Non implémentée | 09 | BC, C0 | 1024 par page |
| Macros | Non implémentée | 05 | DC, E0, E4, E8 | 1024 par page |

Le programme demande un profil sur 1032 octets. Sous Linux, le K15 testé en renvoie 262 dont 8 d’en-tête. Le transport accepte les deux longueurs. La palette peut renvoyer une page nulle. L’interface française manipule une copie locale des blocs. Le service vérifie les changements, sépare les autorisations, sauvegarde puis relit les trois blocs disponibles. Les transferts multiples ne sont pas atomiques.

Les routines du binaire x86 étudiées incluent 0x41AA00 et 0x41AB00 pour le profil, 0x41AFD0 et 0x41B080 pour la palette, 0x41AD20 et 0x41AE50 pour les touches, 0x41AC70 et 0x41B200 pour les groupes et macros. Le passage réel de Vague à Fixe a changé l’octet 13 du profil et les octets 21 à 23 de la palette.

Dans l’environnement d’essai, F12 vers F11 produit une différence à l’octet 575 de la matrice, de 45 à 44 en hexadécimal. Une macro de test a produit un fichier MCF, un rapport 05 sur la page DC et une affectation en mémoire. Aucun de ces essais n’a écrit dans les touches du clavier. Les données d’essai et les profils personnels sont exclus du dépôt.
