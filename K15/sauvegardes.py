"""Récupération des trois blocs que le K15 sait restituer."""

from materiel import BLOCS, ROOT, Erreur, fixe, sauver
from pont import envoyer
from PySide6.QtWidgets import QInputDialog


def charger(dossier, avant, noms):
    if not noms or not set(noms) <= BLOCS.keys():
        raise Erreur("Choix de blocs incorrect.")
    cible = avant.copy()
    for nom in noms:
        fichier = dossier / (nom + ".bin")
        b = fichier.read_bytes()
        if len(b) != BLOCS[nom][2]:
            raise Erreur("Sauvegarde incomplète.")
        cible[nom] = b
    return cible


def choisir(service, action, oui):
    p = service.pont
    dev = p.dev
    avant = dev.etat()
    if action == "save":
        return "Sauvegarde créée dans " + sauver(avant).name
    noms = {"rgb", "profil"}
    if action == "ciel":
        cible = fixe(avant)
        if not oui("Remettre le bleu ciel fixe #34CCFA sans modifier les touches ?"):
            return
    else:
        if action == "touches":
            noms = {"touches"}
        dossiers = sorted(
            [
                d.name
                for d in (ROOT / "sauvegardes").iterdir()
                if d.is_dir()
                and not d.is_symlink()
                and all((d / (n + ".bin")).is_file() for n in noms)
            ],
            reverse=True,
        )
        if not dossiers:
            raise Erreur("Aucune sauvegarde disponible.")
        nom, ok = QInputDialog.getItem(
            None, "SkillKorp K15", "Sauvegarde du clavier", dossiers, 0, False
        )
        if not ok:
            return
        cible = charger(ROOT / "sauvegardes" / nom, avant, noms)
        if action == "touches":
            texte = "Remettre la table des touches ? Les anciennes macros ne sont pas incluses."
        else:
            texte = "Remettre la palette et le mode lumineux ? Les groupes du mode jeu ne sont pas inclus."
        if not oui(texte + "\n\nSauvegarde du " + nom):
            return
    if p.changement:
        raise Erreur("Une modification est déjà en cours.")
    envoyer(dev, avant, cible, {}, noms)
    p.original = cible
    p.image = cible.copy()
    service.dernier_envoi.clear()
    return "Réglage physique vérifié. Les profils du logiciel restent inchangés."
