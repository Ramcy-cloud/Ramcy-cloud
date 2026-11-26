"""Genere les trois SVG du README de profil a partir de data.json."""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

BG = "#0d1117"
PANEL = "#0b0f14"
BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#7d8590"
ACCENT = "#39d353"
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
MOIS = ["jan", "fév", "mar", "avr", "mai", "juin", "juil", "août", "sep", "oct", "nov", "déc"]

PROMPT = "ramcy@github"
W = 820


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def header(cmd):
    return (
        '<text x="%d" y="36" text-anchor="middle" font-family="%s" font-size="15" '
        'font-weight="600" fill="%s">%s <tspan fill="%s">~</tspan> '
        '<tspan fill="%s">$</tspan> %s</text>' % (W // 2, MONO, TEXT, esc(PROMPT), MUTED, ACCENT, esc(cmd))
    )


def fenetre(x, y, w, h, titre):
    """Cadre facon fenetre de terminal, avec ses trois pastilles."""
    return [
        '<rect x="%d" y="%d" width="%d" height="%d" rx="10" fill="%s" stroke="%s"/>' % (x, y, w, h, PANEL, BORDER),
        '<circle cx="%d" cy="%d" r="5" fill="#ff5f56"/>' % (x + 24, y + 22),
        '<circle cx="%d" cy="%d" r="5" fill="#ffbd2e"/>' % (x + 42, y + 22),
        '<circle cx="%d" cy="%d" r="5" fill="#27c93f"/>' % (x + 60, y + 22),
        '<text x="%d" y="%d" text-anchor="middle" font-family="%s" font-size="10" fill="%s">%s</text>'
        % (x + w // 2, y + 26, MONO, MUTED, esc(titre)),
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s"/>' % (x, y + 42, x + w, y + 42, BORDER),
    ]


def load():
    with open(os.path.join(ROOT, "data.json"), encoding="utf-8") as fh:
        return json.load(fh)


def load_portrait():
    chemin = os.path.join(ASSETS, "portrait.json")
    if not os.path.exists(chemin):
        return None
    with open(chemin, encoding="utf-8") as fh:
        return json.load(fh)


def calendar_days(data):
    semaines = data["contributions"]["semaines"]
    today = dt.date.today()
    jours = []
    for w in semaines:
        for d in w["contributionDays"]:
            date = dt.date.fromisoformat(d["date"])
            if date <= today:
                jours.append((date, d["contributionCount"], d["weekday"]))
    return semaines, jours


def level(count, top):
    if count <= 0:
        return 0
    if top <= 1:
        return 4
    ratio = count / top
    if ratio <= 0.12:
        return 1
    if ratio <= 0.3:
        return 2
    if ratio <= 0.6:
        return 3
    return 4


def streaks(jours):
    cur = best = 0
    cur_start = best_start = best_end = None
    for date, count, _ in jours:
        if count > 0:
            cur += 1
            if cur == 1:
                cur_start = date
            if cur > best:
                best, best_start, best_end = cur, cur_start, date
        else:
            cur = 0
            cur_start = None
    today = dt.date.today()
    if jours and jours[-1][1] == 0:
        tail = 0
        for _, count, _ in reversed(jours[:-1]):
            if count > 0:
                tail += 1
            else:
                break
        if tail and jours[-1][0] >= today - dt.timedelta(days=1):
            cur, cur_start = tail, jours[-1][0] - dt.timedelta(days=tail)
        else:
            cur, cur_start = 0, None
    return cur, cur_start, best, best_start, best_end


def par_mois(jours):
    """Somme des contributions par mois, sur les douze derniers mois."""
    seaux = {}
    for date, count, _ in jours:
        cle = (date.year, date.month)
        seaux[cle] = seaux.get(cle, 0) + count
    ordonne = sorted(seaux.items())[-12:]
    return [(MOIS[m - 1], total) for (_, m), total in ordonne]


def fr_date(d):
    return "" if d is None else "%d %s %d" % (d.day, MOIS[d.month - 1], d.year)


def fr_num(n):
    return "{:,}".format(int(n)).replace(",", " ")


def build_contributions(data):
    semaines, jours = calendar_days(data)
    total = data["contributions"]["total"]
    top = max([c for _, c, _ in jours] or [1])
    cell, step, x0, y0 = 11, 14, 62, 76
    h = 215
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">' % (W, h, W, h),
        '<rect width="%d" height="%d" rx="10" fill="%s"/>' % (W, h, BG),
        header("./contributions.sh"),
    ]
    vus = set()
    for i, week in enumerate(semaines):
        d = dt.date.fromisoformat(week["firstDay"])
        if d.day <= 7 and d.month not in vus:
            vus.add(d.month)
            parts.append('<text x="%d" y="66" font-family="%s" font-size="9" fill="%s">%s</text>'
                         % (x0 + i * step, MONO, MUTED, MOIS[d.month - 1]))
    for row, nom in ((1, "lun"), (3, "mer"), (5, "ven")):
        parts.append('<text x="%d" y="%d" text-anchor="end" font-family="%s" font-size="9" fill="%s">%s</text>'
                     % (x0 - 8, y0 + row * step + 9, MONO, MUTED, nom))
    presents = set(d.isoformat() for d, _, _ in jours)
    for i, week in enumerate(semaines):
        for d in week["contributionDays"]:
            if d["date"] in presents:
                parts.append('<rect x="%d" y="%d" width="%d" height="%d" rx="2" fill="%s"/>'
                             % (x0 + i * step, y0 + d["weekday"] * step, cell, cell,
                                LEVELS[level(d["contributionCount"], top)]))
    parts.append('<text x="%d" y="196" font-family="%s" font-size="12" fill="%s">'
                 '<tspan font-weight="700">%s</tspan>'
                 '<tspan fill="%s"> contributions sur les douze derniers mois</tspan></text>'
                 % (x0, MONO, TEXT, fr_num(total), MUTED))
    lx = W - 24 - 5 * 15
    parts.append('<text x="%d" y="196" text-anchor="end" font-family="%s" font-size="9" fill="%s">moins</text>'
                 % (lx - 8, MONO, MUTED))
    for i, col in enumerate(LEVELS):
        parts.append('<rect x="%d" y="186" width="11" height="11" rx="2" fill="%s"/>' % (lx + i * 15, col))
    parts.append('<text x="%d" y="196" font-family="%s" font-size="9" fill="%s">plus</text>'
                 % (lx + 5 * 15 + 4, MONO, MUTED))
    parts.append("</svg>")
    return "\n".join(parts)


def teinte(niveau):
    """Gris bleute, du fond au blanc casse, selon la luminosite du pixel."""
    bas, haut = (48, 54, 61), (230, 237, 243)
    t = niveau / 255.0
    return "#%02x%02x%02x" % tuple(int(bas[i] + (haut[i] - bas[i]) * t) for i in range(3))


def build_whoami(data, portrait):
    cc = data["contributions"]
    _, jours = calendar_days(data)
    cur, cur_start, best, best_start, best_end = streaks(jours)
    total = cc["total"]
    semaines_n = max(len(jours) / 7.0, 1)
    moyenne = ("%.1f" % (total / semaines_n)).replace(".", ",")

    h = 398
    py, ph = 56, 322
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">' % (W, h, W, h),
        '<rect width="%d" height="%d" rx="10" fill="%s"/>' % (W, h, BG),
        header("whoami"),
    ]
    parts += fenetre(20, py, 330, ph, "portrait.sh")
    parts += fenetre(366, py, 434, ph, "stats.sh")

    # portrait ASCII issu de la photo de profil
    if portrait:
        lignes = portrait["lignes"]
        taille = 9
        inter = 10
        depart = py + 58
        for i, ligne in enumerate(lignes):
            niveaux = portrait["niveaux"][i]
            morceaux = []
            for car, niveau in zip(ligne, niveaux):
                morceaux.append('<tspan fill="%s">%s</tspan>' % (teinte(niveau), esc(car)))
            parts.append('<text x="185" y="%d" text-anchor="middle" font-family="%s" font-size="%s" '
                         'xml:space="preserve">%s</text>' % (depart + i * inter, MONO, taille, "".join(morceaux)))
        parts.append('<text x="185" y="%d" text-anchor="middle" font-family="%s" font-size="8.5" fill="%s">'
                     'photo de profil convertie en ASCII</text>' % (py + ph - 14, MONO, MUTED))

    cartes = [
        ("série en cours", str(cur), "jours",
         (fr_date(cur_start) + " à aujourd'hui") if cur else "aucune série active", True),
        ("plus longue série", str(best), "jours",
         ("%s à %s" % (fr_date(best_start), fr_date(best_end))) if best else "", False),
        ("contributions", fr_num(total), "", "sur les douze derniers mois", False),
        ("pull requests", fr_num(cc["pullRequests"]), "", "ouvertes sur douze mois", False),
        ("dépôts", fr_num(data["depots"]), "", "publics et privés confondus", False),
        ("moyenne", moyenne, "/ sem.", "contributions par semaine", False),
    ]
    for i, (label, valeur, unite, sous, accent) in enumerate(cartes):
        x = 390 + (i % 2) * 210
        y = 132 + (i // 2) * 54
        couleur = ACCENT if accent else TEXT
        parts.append('<text x="%d" y="%d" font-family="%s" font-size="9" fill="%s" letter-spacing="1">%s</text>'
                     % (x, y - 16, MONO, MUTED, esc(label)))
        parts.append('<text x="%d" y="%d" font-family="%s" font-size="22" font-weight="700" fill="%s">%s'
                     '<tspan font-size="9" font-weight="400" fill="%s"> %s</tspan></text>'
                     % (x, y + 6, MONO, couleur, esc(valeur), MUTED, esc(unite)))
        parts.append('<text x="%d" y="%d" font-family="%s" font-size="8.5" fill="%s">%s</text>'
                     % (x, y + 20, MONO, MUTED, esc(sous)))

    # histogramme mensuel
    mois = par_mois(jours)
    parts.append('<text x="390" y="288" font-family="%s" font-size="9" fill="%s" letter-spacing="1">'
                 'contributions par mois</text>' % (MONO, MUTED))
    base, haut_max = 352, 50
    sommet = max([v for _, v in mois] or [1])
    larg, pas = 22, 33
    for i, (nom, valeur) in enumerate(mois):
        hb = max(2, int(haut_max * valeur / sommet))
        x = 390 + i * pas
        plein = valeur == sommet
        parts.append('<rect x="%d" y="%d" width="%d" height="%d" rx="2" fill="%s"/>'
                     % (x, base - hb, larg, hb, ACCENT if plein else "#1f6f3f"))
        if plein:
            parts.append('<text x="%d" y="%d" text-anchor="middle" font-family="%s" font-size="8" '
                         'font-weight="700" fill="%s">%d</text>' % (x + larg // 2, base - hb - 4, MONO, ACCENT, valeur))
        parts.append('<text x="%d" y="%d" text-anchor="middle" font-family="%s" font-size="8" fill="%s">%s</text>'
                     % (x + larg // 2, base + 12, MONO, MUTED, esc(nom)))
    parts.append("</svg>")
    return "\n".join(parts)


def build_stack(data):
    langages = data.get("langages") or []
    if not langages:
        langages = [{"nom": "aucun langage détecté", "part": 100.0, "couleur": MUTED}]
    py = 56
    lignes_y = 150
    pas = 32
    ph = (lignes_y + pas * len(langages) - 10) - py + 16
    h = py + ph + 20
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">' % (W, h, W, h),
        '<rect width="%d" height="%d" rx="10" fill="%s"/>' % (W, h, BG),
        header("./stack.sh"),
    ]
    parts += fenetre(20, py, 780, ph, "langages.sh")

    # barre empilee facon GitHub
    bx, bw = 44, 732
    curseur = float(bx)
    total_part = sum(l["part"] for l in langages) or 100.0
    for lang in langages:
        seg = bw * lang["part"] / total_part
        parts.append('<rect x="%.1f" y="114" width="%.1f" height="10" fill="%s"/>' % (curseur, max(seg, 1), lang["couleur"]))
        curseur += seg

    maxi = max(l["part"] for l in langages)
    for i, lang in enumerate(langages):
        y = lignes_y + i * pas
        parts.append('<circle cx="%d" cy="%d" r="5" fill="%s"/>' % (bx + 6, y - 4, lang["couleur"]))
        parts.append('<text x="%d" y="%d" font-family="%s" font-size="11" fill="%s">%s</text>'
                     % (bx + 20, y, MONO, TEXT, esc(lang["nom"])))
        larg = int(380 * lang["part"] / maxi)
        parts.append('<rect x="340" y="%d" width="380" height="8" rx="4" fill="#161b22"/>' % (y - 10))
        parts.append('<rect x="340" y="%d" width="%d" height="8" rx="4" fill="%s"/>' % (y - 10, max(larg, 3), lang["couleur"]))
        parts.append('<text x="776" y="%d" text-anchor="end" font-family="%s" font-size="11" fill="%s">%s %%</text>'
                     % (y, MONO, MUTED, ("%.1f" % lang["part"]).replace(".", ",")))
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    data = load()
    portrait = load_portrait()
    if portrait is None:
        print("attention: assets/portrait.json absent, le portrait ne sera pas dessine")
    os.makedirs(ASSETS, exist_ok=True)
    sorties = (
        ("contributions.svg", build_contributions(data)),
        ("whoami.svg", build_whoami(data, portrait)),
        ("stack.svg", build_stack(data)),
    )
    for nom, svg in sorties:
        with open(os.path.join(ASSETS, nom), "w", encoding="utf-8") as fh:
            fh.write(svg)
        print("ecrit:", nom, len(svg), "octets")


if __name__ == "__main__":
    main()
