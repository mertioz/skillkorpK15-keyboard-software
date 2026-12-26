"""Lanceur KDE / Wayland pour l'interface K15 et son transport Linux."""

import fcntl
import os
import subprocess
import sys
import time
import traceback

from materiel import BLOCS, ROOT, Erreur, ouvrir, trouver
from pont import Pont, envoyer
from PySide6.QtCore import QFileSystemWatcher, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from sauvegardes import choisir

SESSION = ROOT / ".session"
BUS = SESSION / "bus"
TITRE = "SkillKorp K15"
BOX = QMessageBox.StandardButton


def oui(texte):
    return QMessageBox.question(None, TITRE, texte, BOX.Yes | BOX.No, BOX.No) == BOX.Yes


def autoriser():
    cible = trouver()
    if os.access(cible, os.R_OK | os.W_OK):
        return
    if not oui(
        f"Le K15 est sur {cible}. Donner à ton compte l’accès à cette interface jusqu’au débranchement ?\n\nKDE demandera le mot de passe administrateur. Aucune règle système permanente ne sera installée."
    ):
        raise Erreur("Accès USB non accordé.")
    if trouver() != cible:
        raise Erreur("Le clavier a changé de port.")
    cmd = ["/usr/bin/setfacl", "-m", f"u:{os.getuid()}:rw", str(cible)]
    if subprocess.run(["/usr/bin/pkexec", *cmd]).returncode:
        raise Erreur(
            "Accès non disponible. Dans un terminal, exécute puis relance le logiciel :\n\nsudo "
            + " ".join(cmd)
        )


def preparer():
    BUS.mkdir(exist_ok=True, mode=0o700)
    for name in ("envoi", "envoi.tmp", "retour", "retour.tmp"):
        (BUS / name).unlink(missing_ok=True)
    for n in (5, 6):
        path = BUS / f"VID_258A&PID_0049_0{n}"
        path.unlink(missing_ok=True)
        with path.open("xb") as f:
            f.write(bytes(n))


class Service:
    def __init__(self, dev, app):
        self.pont = Pont(BUS, dev)
        self.app = app
        self.occupe = False
        self.eclairage = False
        self.dernier_envoi = {}
        self.fini = False
        self.tray = QSystemTrayIcon(app.windowIcon())
        self.tray.setToolTip(TITRE + " · USB 258a:0049")
        self.menu = QMenu()
        for code, titre in [
            ("save", "Sauvegarder le K15"),
            ("ciel", "Rétablir le bleu ciel fixe…"),
            ("rgb", "Restaurer un éclairage…"),
            ("touches", "Restaurer des affectations…"),
        ]:
            self.menu.addAction(titre).triggered.connect(
                lambda checked=False, x=code: self.recuperation(x)
            )
        self.tray.setContextMenu(self.menu)
        self.tray.show()
        self.timer = QTimer()
        self.timer.timeout.connect(self.cycle)
        self.watcher = QFileSystemWatcher([str(BUS)])
        self.watcher.directoryChanged.connect(self.cycle)
        self.timer.start(100)
        self.process = subprocess.Popen([str(ROOT / "K15/wine.sh")], cwd=ROOT)

    def recuperation(self, action):
        if self.occupe or self.pont.changement or self.fini:
            return
        self.occupe = True
        try:
            msg = choisir(self, action, oui)
            if msg:
                QMessageBox.information(None, TITRE, msg)
        except (OSError, Erreur) as exc:
            QMessageBox.warning(None, TITRE, str(exc))
        finally:
            self.occupe = False

    def changement(self):
        pont = self.pont
        before = pont.original
        after = pont.image.copy()
        extras = {
            k: b for k, b in pont.autres.items() if self.dernier_envoi.get(k) != b
        }
        if any(op == 9 for op, page in extras):
            extras.update({k: b for k, b in pont.autres.items() if k[0] == 9})
        diff = {k for k in BLOCS if before[k] != after[k]}
        if not diff and not extras:
            pont.autres.clear()
            return
        selection = set()
        if "touches" in diff or any(op == 5 for op, page in extras):
            n = sum(
                before["touches"][i : i + 4] != after["touches"][i : i + 4]
                for i in range(0, 1024, 4)
            )
            txt = f"Appliquer les affectations au clavier physique ?\n\n{n} entrées de la table changent. Les réglages restent sur le K15."
            if any(op == 5 for op, page in extras):
                txt += "\nLes macros du clavier seront réécrites. Leur contenu antérieur ne peut pas être sauvegardé par ce pilote."
            if oui(txt):
                selection.update(("touches", 5))
        jeu = any(op == 9 for op, page in extras)
        if jeu:
            if oui(
                "Appliquer le mode jeu et ses couleurs par touche ? Les cinq groupes seront réécrits. Leur contenu antérieur ne peut pas être relu par ce pilote."
            ):
                selection.update(("profil", "rgb", 9))
        elif diff & {"profil", "rgb"}:
            if not self.eclairage:
                self.eclairage = oui(
                    "Appliquer les changements d’éclairage au K15 pendant cette session ?\n\nLes touches et les macros nécessiteront une confirmation distincte."
                )
            if self.eclairage:
                selection.update(("profil", "rgb"))
        cible = {k: (after[k] if k in selection else before[k]) for k in BLOCS}
        autres = {k: v for k, v in extras.items() if k[0] in selection}
        dossier = envoyer(pont.dev, before, cible, autres, selection)
        pont.original = cible
        self.dernier_envoi.update(autres)
        if dossier:
            print(
                "Transfert",
                sorted(k for k in diff if k in selection),
                "pages",
                sorted(autres),
                "sauvegarde",
                dossier.name,
                flush=True,
            )
            if autres or "touches" in selection:
                self.tray.showMessage(
                    TITRE,
                    "Transfert terminé. Profil, palette et affectations relus."
                    + (
                        " Pages supplémentaires envoyées sans relecture."
                        if autres
                        else ""
                    ),
                    QSystemTrayIcon.Information,
                    3500,
                )
        if pont.changement == 0:
            pont.autres.clear()
            pont.image = cible.copy()

    def cycle(self, *args):
        if self.fini:
            return
        p = self.pont
        try:
            p.cycle()
            if self.occupe:
                return
            if p.defaut:
                raise Erreur(p.defaut)
            if p.changement and time.monotonic() - p.changement > 0.65:
                self.occupe = True
                p.changement = 0
                self.changement()
                self.occupe = False
            if self.process.poll() is not None and not p.changement:
                if p.sequence < 2:
                    raise Erreur(
                        "Le logiciel n’a pas pu établir la liaison avec le K15. Consulte .session/k15.log."
                    )
                self.fini = True
                self.app.quit()
        except Exception as exc:
            self.fini = True
            traceback.print_exc()
            QMessageBox.critical(None, TITRE, str(exc) + "\nLa liaison va être fermée.")
            self.app.exit(1)

    def fermer(self):
        self.fini = True
        self.timer.stop()
        self.tray.hide()
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        for name in ("envoi", "envoi.tmp", "retour", "retour.tmp"):
            (BUS / name).unlink(missing_ok=True)


def main():
    os.umask(0o077)
    app = QApplication(sys.argv)
    app.setApplicationName(TITRE)
    app.setWindowIcon(QIcon(str(ROOT / "K15/app/appico.ico")))
    app.setQuitOnLastWindowClosed(False)
    try:
        with (SESSION / "instance").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Erreur("SkillKorp K15 est déjà ouvert.")
            if not os.environ.get("WAYLAND_DISPLAY"):
                raise Erreur("Une session Wayland est nécessaire.")
            autoriser()
            preparer()
            with ouvrir() as dev:
                service = Service(dev, app)
                try:
                    return app.exec()
                finally:
                    service.fermer()
    except Exception as exc:
        traceback.print_exc()
        QMessageBox.warning(None, TITRE, str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
