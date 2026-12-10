"""Inscrit la date de derniere mesure dans le pied de page du README.

GitHub n'interprete rien dans un README : la date ne peut pas s'y calculer au
moment de l'affichage. Elle est donc ecrite en clair entre deux marqueurs HTML,
que ce script reecrit apres chaque rafraichissement, juste apres les SVG.

Pourquoi : la planification quotidienne du workflow n'est pas tenue par GitHub
(retards de plusieurs heures, journees sautees). Sans date affichee, des visuels
vieux de trois jours passent pour des visuels du jour, et la carte « serie en
cours » peut meme tomber a « aucune serie active » sans que rien ne le signale.
La date rend le retard visible au lieu de le masquer.

Le remplacement se fait octet par octet, sans relire le README en mode texte :
fins de ligne et reste du fichier restent intacts, donc aucun commit parasite
tant que la date ne change pas.
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data.json")
README = os.path.join(ROOT, "README.md")

DEBUT = b"<!-- mesure:debut -->"
FIN = b"<!-- mesure:fin -->"

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def jour_de_mesure(data):
    """Rend le jour de la derniere mesure.

    La cle « mesure » est ecrite par fetch_data.py. Pour un data.json produit
    avant son ajout, on retombe sur le dernier jour du calendrier de
    contributions : l'API GitHub arrete ce calendrier au jour de la requete,
    c'est donc bien le jour de la mesure. Les deux sources sont donc coherentes,
    et le repli ne depend d'aucune horloge locale.
    """
    brut = data.get("mesure")
    if brut:
        return dt.date.fromisoformat(brut[:10])
    jours = data["contributions"]["semaines"][-1]["contributionDays"]
    return dt.date.fromisoformat(jours[-1]["date"])


def phrase(jour):
    return "Dernière mesure le %d %s %d." % (
        jour.day, MOIS[jour.month - 1], jour.year)


def main():
    with open(DATA, encoding="utf-8") as fh:
        data = json.load(fh)
    with open(README, "rb") as fh:
        brut = fh.read()

    debut = brut.find(DEBUT)
    fin = brut.find(FIN)
    if debut < 0 or fin < debut:
        raise SystemExit(
            "Abandon : marqueurs %s / %s absents du README, la date de mesure ne "
            "peut pas etre inscrite." % (DEBUT.decode(), FIN.decode())
        )

    texte = phrase(jour_de_mesure(data))
    neuf = brut[:debut + len(DEBUT)] + texte.encode("utf-8") + brut[fin:]
    if neuf == brut:
        print("README inchange :", texte)
        return
    with open(README, "wb") as fh:
        fh.write(neuf)
    print("README mis a jour :", texte)


if __name__ == "__main__":
    main()
