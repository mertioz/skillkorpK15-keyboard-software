"""Traducteur HID pour l'interface d'origine. Les changements restent en attente."""

import fcntl
import time

from materiel import BLOCS, Erreur, sauver, trame

PAGES = {9: (0xBC, 0xC0), 5: (0xDC, 0xE0, 0xE4, 0xE8)}


def annexe(b):
    return (
        len(b) == 1032
        and b[0] == 6
        and b[2] in PAGES.get(b[1], ())
        and b[3:8] == bytes([0, 64, 0, 0, 0])
    )


def verifier(avant, apres):
    # Aucun octet de contrôle hors des zones utilisées par le K15 RGB.
    for nom, (_, _, taille, _) in BLOCS.items():
        if len(apres[nom]) != taille:
            raise Erreur("Taille incorrecte")
    p = apres["profil"]
    positions = {12, 13, 14, 24, 25, 28, 29, *range(30, 74)}
    if (
        p[12] > 1
        or p[13] > 21
        or any(
            x != y and i not in positions
            for i, (x, y) in enumerate(zip(avant["profil"], p))
        )
    ):
        raise Erreur("La structure du nouveau profil est inattendue.")
    if (
        apres["rgb"][:21] != avant["rgb"][:21]
        or apres["rgb"][483:] != avant["rgb"][483:]
    ):
        raise Erreur("Palette hors limites.")
    if apres["touches"][912:] != avant["touches"][912:]:
        raise Erreur("Affectation hors limites.")


def envoyer(dev, avant, apres, extras, autorisations):
    verifier(avant, apres)
    changements = {k for k in BLOCS if avant[k] != apres[k]}
    if not changements and not extras:
        return None
    if not changements <= autorisations:
        raise Erreur("Bloc non autorisé.")
    for (op, page), b in extras.items():
        if not annexe(b) or (op, page) != (b[1], b[2]) or op not in autorisations:
            raise Erreur("Page non autorisée.")
    if any(op == 9 for op, page in extras) and not all(
        (9, x) in extras for x in PAGES[9]
    ):
        raise Erreur("Mode jeu incomplet.")
    if dev.etat() != avant:
        raise Erreur("Les réglages du clavier ont changé. Ferme et rouvre le logiciel.")
    dossier = sauver(avant)
    try:
        if "rgb" in changements:
            dev.ecrire("rgb", apres["rgb"])
        for key in sorted(extras):
            dev._envoyer(extras[key])
            time.sleep(0.15)
        for k in ("touches", "profil"):
            if k in changements:
                dev.ecrire(k, apres[k])
        if dev.etat() != apres:
            raise Erreur("Relecture différente.")
    except (OSError, Erreur) as exc:
        raise Erreur(
            f"{exc}\nSauvegarde des trois blocs lisibles dans {dossier}"
        ) from exc
    return dossier


class Pont:
    def __init__(self, base, dev):
        self.base = base
        self.dev = dev
        self.original = dev.etat()
        self.image = self.original.copy()
        self.dernier = None
        self.autres = {}
        self.sequence = 0
        self.changement = 0
        self.defaut = ""

    def traiter(self, b):
        if b == b"\x05" and self.dernier == "identification":
            self.dernier = None
            tampon = bytearray(8)
            tampon[0] = 5
            n = fcntl.ioctl(self.dev.fd, 0xC0084807, tampon, True)
            return bytes(tampon[:n])
        if b[:3] == bytes((5, 5, 0x81)) and len(b) == 9 and not any(b[3:]):
            self.dev._envoyer(b[:6])
            self.dernier = "identification"
            return b"\1"
        if b == b"\x06" and self.dernier in BLOCS:
            nom = self.dernier
            self.dernier = None
            op, page, _, _ = BLOCS[nom]
            if nom == "rgb":
                page = 0
            return (
                bytes([6, op, page, 0, 132 if nom == "touches" else 0, 0, 0, 0])
                + self.image[nom]
            ).ljust(1032, b"\0")
        for k in BLOCS:
            if len(b) in (6, 7) and b[:6] == trame(k):
                self.dernier = k
                return b"\1"
        if len(b) == 1032 and b[0] == 6:
            for k, (_, page, taille, op) in BLOCS.items():
                if b[1:3] == bytes((op, page)):
                    val = b[8 : 8 + taille]
                    if b != trame(k, val):
                        break
                    self.image[k] = val
                    self.changement = time.monotonic()
                    return b"\1"
            if annexe(b):
                self.autres[b[1], b[2]] = b
                self.changement = time.monotonic()
                return b"\1"
        self.defaut = f"Requête non prise en charge : {b[:3].hex()} ({len(b)} octets)"
        return b""

    def cycle(self):
        path = self.base / "envoi"
        if not path.is_file():
            return
        if path.is_symlink() or path.stat().st_size > 1032:
            raise Erreur("Requête incorrecte")
        b = path.read_bytes()
        path.unlink()
        r = self.traiter(b)
        tmp = self.base / "retour.tmp"
        with tmp.open("xb") as f:
            f.write(r)
        tmp.replace(self.base / "retour")
        self.sequence += 1
        return (len(b), b[: 3 if len(b) > 1000 else 2].hex(), len(r))
