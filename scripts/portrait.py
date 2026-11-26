"""Transforme la photo de profil GitHub en portrait ASCII.

Ecrit assets/portrait.json (caracteres + niveau de gris par caractere) pour que
la generation des SVG n'ait pas besoin de Pillow si le fichier existe deja.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVATAR = os.path.join(ROOT, "assets", "avatar.jpg")
DEST = os.path.join(ROOT, "assets", "portrait.json")

# du plus sombre au plus clair
RAMPE = " .,:;ilwW#@"
COLONNES = 46
# largeur / hauteur d'une cellule de caractere en police monospace
RATIO = 0.52


def recadrer(im):
    """Retire les bords sombres pour que le sujet remplisse le cadre."""
    masque = im.point(lambda v: 255 if v > 24 else 0)
    boite = masque.getbbox()
    return im.crop(boite) if boite else im


def construire(chemin=AVATAR, colonnes=COLONNES):
    from PIL import Image, ImageEnhance, ImageOps

    im = Image.open(chemin).convert("L")
    im = recadrer(im)
    im = ImageOps.autocontrast(im, cutoff=1)
    im = ImageEnhance.Contrast(im).enhance(1.25)
    lignes_n = max(1, int(round(colonnes * RATIO * im.height / im.width)))
    im = im.resize((colonnes, lignes_n), Image.LANCZOS)
    px = im.load()

    lignes, niveaux = [], []
    for y in range(lignes_n):
        ligne, niveau = [], []
        for x in range(colonnes):
            v = px[x, y]
            ligne.append(RAMPE[min(len(RAMPE) - 1, v * len(RAMPE) // 256)])
            niveau.append(v)
        lignes.append("".join(ligne))
        niveaux.append(niveau)
    return {"colonnes": colonnes, "lignes": lignes, "niveaux": niveaux}


def main():
    portrait = construire()
    with open(DEST, "w", encoding="utf-8") as fh:
        json.dump(portrait, fh, ensure_ascii=False)
    print("ecrit: portrait.json", len(portrait["lignes"]), "lignes x", portrait["colonnes"], "colonnes")


if __name__ == "__main__":
    main()
