"""Tests hors ligne. Aucun périphérique n’est ouvert."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from lancer import Service
from materiel import BLOCS, CIEL, Erreur, decode, fixe, trame
from pont import Pont, envoyer

from sauvegardes import charger


class Double:
    def __init__(self):
        self.transferts = []
        p = bytearray(254)
        p[6:8] = p[-2:] = b"\x5a\xa5"
        p[13] = 11
        p[30:32] = b"\x00\x34"
        self.data = dict(profil=bytes(p), rgb=bytes([255]) * 1024, touches=bytes(1024))

    def etat(self):
        return self.data.copy()

    def ecrire(self, k, v):
        self.transferts.append(k)
        self.data[k] = v

    def _envoyer(self, b):
        self.transferts.append(b[1:3])


class Tests(unittest.TestCase):
    def setUp(self):
        self.dev = Double()
        self.p = Pont(None, self.dev)
        self.orig = self.dev.etat()
        self.new = fixe(self.orig)
        self.enterContext(patch("pont.sauver", return_value=Path("test")))
        self.enterContext(patch("pont.time.sleep"))

    def test_trames(self):
        for k in BLOCS:
            self.assertEqual(self.p.traiter(trame(k) + b"\0"), b"\1")
            rep = self.p.traiter(bytes([6]))
            self.assertEqual(decode(k, rep), self.orig[k])
            if k == "profil":
                self.assertEqual(decode(k, rep[:262]), self.orig[k])
            with self.assertRaises(Erreur):
                decode(k, rep[:90])
            self.assertEqual(len(trame(k, self.orig[k])), 1032)

    def test_bleu(self):
        self.assertEqual(self.new["profil"][13], 1)
        self.assertEqual(self.new["rgb"][21:24], CIEL)
        envoyer(self.dev, self.orig, self.new, {}, set(("profil", "rgb")))
        self.assertEqual(self.dev.transferts, ["rgb", "profil"])
        self.assertEqual(self.dev.data["touches"], self.orig["touches"])

    def test_refus_touches(self):
        m = bytearray(self.orig["touches"])
        m[575] = 0x44
        for k, b in dict(self.new, touches=bytes(m)).items():
            self.p.traiter(trame(k, b))
        self.p.changement = 0
        service = SimpleNamespace(pont=self.p, eclairage=False, dernier_envoi={})
        with patch("lancer.oui", side_effect=[False, True]):
            Service.changement(service)
        self.assertEqual(self.dev.transferts, ["rgb", "profil"])
        self.assertEqual(self.dev.etat(), self.new)

    def test_relecture_impossible(self):
        with patch.object(self.dev, "ecrire"), self.assertRaises(Erreur):
            envoyer(self.dev, self.orig, self.new, {}, set(BLOCS))

    def test_nouvel_etat(self):
        self.dev.data = self.new
        with self.assertRaises(Erreur):
            envoyer(self.dev, self.orig, self.new, {}, set(BLOCS))
        self.assertFalse(self.dev.transferts)

    def test_pages(self):
        def page(op, idx):
            return bytes([6, op, idx, 0, 64, 0, 0, 0]) + bytes(1024)

        self.assertFalse(self.p.traiter(page(5, 0)))
        self.assertFalse(self.p.traiter(page(9, 0xD4)))
        self.assertFalse(self.p.traiter(page(4, 0xD8)))
        self.assertFalse(self.p.traiter(page(3, 0xB6)[:100]))
        jeu = {(9, x): page(9, x) for x in (0xBC, 0xC0)}
        with self.assertRaises(Erreur):
            envoyer(self.dev, self.orig, self.orig, jeu, set())
        with self.assertRaises(Erreur):
            envoyer(self.dev, self.orig, self.orig, {(9, 0xBC): page(9, 0xBC)}, {9})
        envoyer(self.dev, self.orig, self.orig, jeu, {9})
        self.assertEqual(len(self.dev.transferts), 2)

    def test_macros(self):
        self.assertEqual(
            self.p.traiter(bytes.fromhex("0605dc0040000000") + bytes(1024)), b"\1"
        )
        with self.assertRaises(Erreur):
            envoyer(self.dev, self.orig, self.orig, self.p.autres, {"touches"})
        self.assertFalse(self.dev.transferts)
        envoyer(self.dev, self.orig, self.orig, self.p.autres, {5})
        self.assertEqual(self.dev.transferts, [bytes([5, 220])])

    def test_refus_hors_zone(self):
        b = bytearray(self.orig["profil"])
        b[6] = 0
        with self.assertRaises(Erreur):
            envoyer(self.dev, self.orig, dict(self.orig, profil=b), {}, set(BLOCS))
        self.assertFalse(self.dev.transferts)

    def test_recuperation(self):
        with TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            d = Path(tmp)
            (d / "profil.bin").write_bytes(self.orig["profil"])
            (d / "rgb.bin").write_bytes(self.orig["rgb"])
            self.assertEqual(charger(d, self.new, {"rgb", "profil"}), self.orig)
            (d / "rgb.bin").write_bytes(b"")
            with self.assertRaises(Erreur):
                charger(d, self.new, {"rgb"})

    def test_identique(self):
        envoyer(self.dev, self.orig, self.orig, {}, set())
        self.assertFalse(self.dev.transferts)


if __name__ == "__main__":
    unittest.main()
