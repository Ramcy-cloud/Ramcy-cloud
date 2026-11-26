"""Genere les deux SVG du README de profil a partir de data.json."""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")

BG = "#0d1117"
BORDER = "#30363d"
TEXT = "#e6edf3"
MUTED = "#7d8590"
ACCENT = "#39d353"
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
MOIS = ["jan", "fév", "mar", "avr", "mai", "juin", "juil", "août", "sep", "oct", "nov", "déc"]

PROMPT = "ramcy@github"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def header(x, cmd):
    return (
        '<text x="%d" y="36" text-anchor="middle" font-family="%s" font-size="15" '
        'font-weight="600" fill="%s">%s <tspan fill="%s">~</tspan> '
        '<tspan fill="%s">$</tspan> %s</text>' % (x, MONO, TEXT, esc(PROMPT), MUTED, ACCENT, esc(cmd))
    )


def load():
    with open(os.path.join(ROOT, "data.json"), encoding="utf-8") as fh:
        return json.load(fh)


def calendar_days(data):
    weeks = data["contributionsCollection"]["contributionCalendar"]["weeks"]
    today = dt.date.today()
    out = []
    for w in weeks:
        for d in w["contributionDays"]:
            date = dt.date.fromisoformat(d["date"])
            if date <= today:
                out.append((date, d["contributionCount"], d["weekday"]))
    return weeks, out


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


def streaks(days):
    cur = best = 0
    cur_start = best_start = best_end = None
    for date, count, _ in days:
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
    if days and days[-1][1] == 0:
        tail = 0
        for date, count, _ in reversed(days[:-1]):
            if count > 0:
                tail += 1
            else:
                break
        if tail and days[-1][0] >= today - dt.timedelta(days=1):
            cur = tail
            cur_start = days[-1][0] - dt.timedelta(days=tail)
        else:
            cur = 0
            cur_start = None
    return cur, cur_start, best, best_start, best_end


def fr_date(d):
    return "" if d is None else "%d %s %d" % (d.day, MOIS[d.month - 1], d.year)


def fr_num(n):
    return "{:,}".format(int(n)).replace(",", " ")


def build_contributions(data):
    weeks, days = calendar_days(data)
    total = data["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    top = max([c for _, c, _ in days] or [1])
    cell, step, x0, y0 = 11, 14, 62, 76
    w, h = 820, 215
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">' % (w, h, w, h),
        '<rect width="%d" height="%d" rx="10" fill="%s"/>' % (w, h, BG),
        header(w // 2, "./contributions.sh"),
    ]
    seen = set()
    for i, week in enumerate(weeks):
        d = dt.date.fromisoformat(week["firstDay"])
        if d.day <= 7 and d.month not in seen:
            seen.add(d.month)
            parts.append(
                '<text x="%d" y="66" font-family="%s" font-size="9" fill="%s">%s</text>'
                % (x0 + i * step, MONO, MUTED, MOIS[d.month - 1])
            )
    for row, name in ((1, "lun"), (3, "mer"), (5, "ven")):
        parts.append(
            '<text x="%d" y="%d" text-anchor="end" font-family="%s" font-size="9" fill="%s">%s</text>'
            % (x0 - 8, y0 + row * step + 9, MONO, MUTED, name)
        )
    present = set(d.isoformat() for d, _, _ in days)
    for i, week in enumerate(weeks):
        for d in week["contributionDays"]:
            if d["date"] not in present:
                continue
            parts.append(
                '<rect x="%d" y="%d" width="%d" height="%d" rx="2" fill="%s"/>'
                % (x0 + i * step, y0 + d["weekday"] * step, cell, cell,
                   LEVELS[level(d["contributionCount"], top)])
            )
    parts.append(
        '<text x="%d" y="196" font-family="%s" font-size="12" fill="%s">'
        '<tspan font-weight="700">%s</tspan>'
        '<tspan fill="%s"> contributions sur les douze derniers mois</tspan></text>'
        % (x0, MONO, TEXT, fr_num(total), MUTED)
    )
    legend_x = w - 24 - 5 * 15
    parts.append(
        '<text x="%d" y="196" text-anchor="end" font-family="%s" font-size="9" fill="%s">moins</text>'
        % (legend_x - 8, MONO, MUTED)
    )
    for i, col in enumerate(LEVELS):
        parts.append('<rect x="%d" y="186" width="11" height="11" rx="2" fill="%s"/>' % (legend_x + i * 15, col))
    parts.append(
        '<text x="%d" y="196" font-family="%s" font-size="9" fill="%s">plus</text>'
        % (legend_x + 5 * 15 + 4, MONO, MUTED)
    )
    parts.append("</svg>")
    return "\n".join(parts)


ASCII_ART = [
    " +---------------------+ ",
    " |  $ python train.py  | ",
    " |  > epoch 12/12      | ",
    " |  > f1 = 0.91   [ok] | ",
    " |                     | ",
    " |  $ git push origin  | ",
    " |  > dev -> main      | ",
    " |  $ _                | ",
    " +---------------------+ ",
]


def build_whoami(data):
    cc = data["contributionsCollection"]
    _, days = calendar_days(data)
    cur, cur_start, best, best_start, best_end = streaks(days)
    total = cc["contributionCalendar"]["totalContributions"]
    repos = data["repositories"]["totalCount"]
    semaines = max(len(days) / 7.0, 1)
    moyenne = ("%.1f" % (total / semaines)).replace(".", ",")
    cards = [
        ("série en cours", str(cur), "jours",
         (fr_date(cur_start) + " à aujourd'hui") if cur else "aucune série active", True),
        ("plus longue série", str(best), "jours",
         ("%s à %s" % (fr_date(best_start), fr_date(best_end))) if best else "", False),
        ("contributions", fr_num(total), "", "sur les douze derniers mois", False),
        ("pull requests", fr_num(cc["totalPullRequestContributions"]), "", "ouvertes sur douze mois", False),
        ("dépôts", fr_num(repos), "", "publics et privés confondus", False),
        ("moyenne", moyenne, "/ sem.", "contributions par semaine", False),
    ]
    w, h = 820, 330
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img">' % (w, h, w, h),
        '<rect width="%d" height="%d" rx="10" fill="%s"/>' % (w, h, BG),
        header(w // 2, "whoami"),
        '<rect x="20" y="56" width="780" height="252" rx="10" fill="#0b0f14" stroke="%s"/>' % BORDER,
        '<circle cx="44" cy="78" r="5" fill="#ff5f56"/>',
        '<circle cx="62" cy="78" r="5" fill="#ffbd2e"/>',
        '<circle cx="80" cy="78" r="5" fill="#27c93f"/>',
        '<text x="%d" y="82" text-anchor="middle" font-family="%s" font-size="10" fill="%s">profil.sh</text>'
        % (w // 2, MONO, MUTED),
        '<line x1="20" y1="98" x2="800" y2="98" stroke="%s"/>' % BORDER,
        '<line x1="300" y1="98" x2="300" y2="308" stroke="%s"/>' % BORDER,
    ]
    for i, line in enumerate(ASCII_ART):
        parts.append(
            '<text x="160" y="%d" text-anchor="middle" font-family="%s" font-size="12" '
            'fill="%s" xml:space="preserve">%s</text>' % (134 + i * 15, MONO, ACCENT, esc(line))
        )
    for i, (label, value, unit, sub, accent) in enumerate(cards):
        x = 330 + (i % 2) * 240
        y = 132 + (i // 2) * 62
        colour = ACCENT if accent else TEXT
        parts.append(
            '<text x="%d" y="%d" font-family="%s" font-size="9" fill="%s" letter-spacing="1">%s</text>'
            % (x, y - 18, MONO, MUTED, esc(label))
        )
        parts.append(
            '<text x="%d" y="%d" font-family="%s" font-size="24" font-weight="700" fill="%s">%s'
            '<tspan font-size="10" font-weight="400" fill="%s"> %s</tspan></text>'
            % (x, y + 8, MONO, colour, esc(value), MUTED, esc(unit))
        )
        parts.append(
            '<text x="%d" y="%d" font-family="%s" font-size="8.5" fill="%s">%s</text>'
            % (x, y + 24, MONO, MUTED, esc(sub))
        )
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    data = load()
    os.makedirs(ASSETS, exist_ok=True)
    for name, svg in (("contributions.svg", build_contributions(data)),
                      ("whoami.svg", build_whoami(data))):
        with open(os.path.join(ASSETS, name), "w", encoding="utf-8") as fh:
            fh.write(svg)
        print("ecrit:", name, len(svg), "octets")


if __name__ == "__main__":
    main()
