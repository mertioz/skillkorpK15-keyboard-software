"""SkillKorp K15 (BY916 RGB) – transport hidraw Linux, sans lecture des frappes."""

import fcntl
import hashlib
import os
import stat
import struct
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESC = "32771137a995e90b6fa9d210761c23ce61e60a21accd033b86f484f198a5061c"
# op lecture, page, longueur de données, op écriture
BLOCS = {
    "profil": (0x83, 0xB6, 254, 3),
    "rgb": (0x88, 0xB8, 1024, 8),
    "touches": (0x84, 0xD4, 1024, 4),
}
CIEL = bytes.fromhex("34ccfa")


class Erreur(RuntimeError):
    pass


def trouver():
    ok = []
    for h in Path("/sys/class/hidraw").glob("hidraw[0-9]*"):
        try:
            d = (h / "device").resolve(strict=True)
            if (
                "HID_ID=0003:0000258A:00000049"
                not in (d / "uevent").read_text().splitlines()
            ):
                continue
            if (d.parent / "bInterfaceNumber").read_text().strip() != "01":
                continue
            if (
                hashlib.sha256((d / "report_descriptor").read_bytes()).hexdigest()
                != DESC
            ):
                continue
            ok.append(Path("/dev") / h.name)
        except OSError:
            continue
    if len(ok) != 1:
        raise Erreur("Branche un seul SkillKorp K15 USB compatible (258a:0049).")
    return ok[0]


def trame(nom, donnees=None):
    op, page, taille, ecriture = BLOCS[nom]
    if donnees is None:
        return bytes([5, op, page, 0, 0, 0])
    if len(donnees) != taille:
        raise Erreur("Taille de bloc incorrecte")
    return (
        bytes([6, ecriture, page, 0, 0 if nom == "profil" else 64, 0, 0, 0])
        + bytes(donnees)
    ).ljust(1032, b"\0")


def decode(nom, brut):
    op, page, taille, _ = BLOCS[nom]
    if (
        len(brut) not in (taille + 8, 1032)
        or brut[:2] != bytes([6, op])
        or brut[2] not in ((0, page) if nom == "rgb" else (page,))
    ):
        raise Erreur(
            f"Réponse K15 inattendue ({nom}, {len(brut)} octets, {brut[:8].hex()})"
        )
    b = bytes(brut[8 : 8 + taille])
    if nom == "profil" and (
        b[0] != 0 or b[6:8] != b"\x5a\xa5" or b[-2:] != b"\x5a\xa5"
    ):
        raise Erreur("Structure du profil différente du K15 testé.")
    return b


class Clavier:
    def __init__(self, fd):
        self.fd = fd

    def _envoyer(self, p):
        n = fcntl.ioctl(self.fd, 0xC0004806 | (len(p) << 16), bytearray(p), True)
        if n != len(p):
            raise Erreur(f"Transfert incomplet ({n}/{len(p)})")

    def lire(self, nom):
        self._envoyer(trame(nom))
        time.sleep(0.035)
        buf = bytearray(1032)
        buf[0] = 6
        n = fcntl.ioctl(self.fd, 0xC4084807, buf, True)
        return decode(nom, buf[:n])

    def etat(self):
        return {k: self.lire(k) for k in BLOCS}

    def ecrire(self, nom, b):
        self._envoyer(trame(nom, b))
        time.sleep(0.22)
        for _ in range(3):
            if self.lire(nom) == b:
                return
            time.sleep(0.16)
        raise Erreur(
            "Relecture différente pour "
            + nom
            + " — arrêt des écritures. Vérifie la sauvegarde."
        )


@contextmanager
def ouvrir():
    path = trouver()
    try:
        fd = os.open(path, os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
    except PermissionError:
        raise Erreur(
            f"Accès au K15 requis. Pour cette connexion, dans le terminal :\nsudo setfacl -m u:{os.getuid()}:rw {path}"
        ) from None
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info = bytearray(8)
        fcntl.ioctl(fd, 0x80084803, info, True)
        if struct.unpack("=IHH", info) != (3, 0x258A, 0x49) or not stat.S_ISCHR(
            os.fstat(fd).st_mode
        ):
            raise Erreur("Périphérique inattendu")
        desc = bytearray(4100)
        taille = bytearray(4)
        fcntl.ioctl(fd, 0x80044801, taille, True)
        desc[:4] = taille
        fcntl.ioctl(fd, 0x90044802, desc, True)
        size = struct.unpack_from("=I", desc)[0]
        if hashlib.sha256(desc[4 : 4 + size]).hexdigest() != DESC:
            raise Erreur("Interface HID inconnue.")
        yield Clavier(fd)
    finally:
        os.close(fd)


def sauver(etat):
    dossier = ROOT / "sauvegardes" / datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
    dossier.mkdir(parents=True, mode=0o700)
    for k, b in etat.items():
        p = dossier / (k + ".bin")
        with p.open("xb") as f:
            f.write(b)
            f.flush()
            os.fsync(f.fileno())
        if p.read_bytes() != b:
            raise Erreur("Échec de sauvegarde")
    return dossier


def fixe(etat, couleur=CIEL):
    if len(couleur) != 3:
        raise Erreur("Couleur RVB incorrecte")
    p = bytearray(etat["profil"])
    rgb = bytearray(etat["rgb"])
    p[12:14] = bytes((0, 1))
    p[30] &= 0xF0
    rgb[21:24] = couleur
    return dict(etat, profil=bytes(p), rgb=bytes(rgb))


if __name__ == "__main__":
    with ouvrir() as c:
        etat = c.etat()
        print(
            trouver(), "mode", etat["profil"][13], "RGB fixe", etat["rgb"][21:24].hex()
        )
        for nom, b in etat.items():
            print(nom, len(b), hashlib.sha256(b).hexdigest())
