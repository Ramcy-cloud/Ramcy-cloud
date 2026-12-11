"""Recupere les donnees GitHub (GraphQL) et les ecrit dans data.json.

data.json est versionne et destine a devenir public : il ne contient que des
agregats. Aucun nom de depot n'est demande ni stocke.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(ROOT, "data.json")
AVATAR = os.path.join(ROOT, "assets", "avatar.jpg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    avatarUrl(size: 460)
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks { firstDay contributionDays { date contributionCount weekday } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

GH = shutil.which("gh") or "gh"


def _via_token(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": "bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "profile-readme-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def _via_gh(login):
    out = subprocess.run(
        [GH, "api", "graphql", "-f", "query=" + QUERY, "-f", "login=" + login],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip())
    return json.loads(out.stdout)


def fetch(login):
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    payload = _via_token(login, token) if token else _via_gh(login)
    if "errors" in payload:
        raise RuntimeError(json.dumps(payload["errors"]))
    # Filet : pour un login inexistant l'API renvoie aujourd'hui une entree
    # "errors", deja traitee juste au-dessus. Si elle rendait un jour
    # data.user = null sans "errors", l'appelant recevrait None et echouerait
    # plus loin sur un TypeError opaque. Le dire ici coute une ligne.
    user = payload["data"]["user"]
    if user is None:
        raise RuntimeError("Compte GitHub introuvable : %r" % (login,))
    return user


# Langages volontairement exclus de la mesure : ils viennent des projets Unity
# et VR, hors sujet pour un profil oriente Data et intelligence artificielle.
# "Wolfram Language" vient du meme depot Unity, ou GitHub Linguist etiquette a
# tort des fichiers du projet : aucune ligne de Wolfram n'a jamais ete ecrite.
LANGAGES_EXCLUS = {"C#", "ShaderLab", "HLSL", "ShaderLab++", "Wolfram Language"}


def top_languages(repos, limit=6):
    """Agrege les langages de tous les depots, sans conserver leurs noms."""
    totaux = {}
    couleurs = {}
    for repo in repos.get("nodes") or []:
        for edge in (repo.get("languages") or {}).get("edges") or []:
            nom = edge["node"]["name"]
            if nom in LANGAGES_EXCLUS:
                continue
            totaux[nom] = totaux.get(nom, 0) + edge["size"]
            couleurs[nom] = edge["node"]["color"] or "#8b949e"
    total = sum(totaux.values())
    if not total:
        return []
    classe = sorted(totaux.items(), key=lambda kv: kv[1], reverse=True)[:limit]
    return [
        {"nom": nom, "part": round(100.0 * taille / total, 1), "couleur": couleurs[nom]}
        for nom, taille in classe
    ]


def download_avatar(url):
    os.makedirs(os.path.dirname(AVATAR), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-generator"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        contenu = resp.read()
    with open(AVATAR, "wb") as fh:
        fh.write(contenu)
    return len(contenu)


def precedent():
    """Donnees deja publiees, pour detecter un jeton myope."""
    try:
        with open(DEST, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PROFILE_LOGIN", "Ramcy-cloud")
    brut = fetch(login)
    cc = brut["contributionsCollection"]
    cal = cc["contributionCalendar"]
    total = cal["totalContributions"]

    avant = precedent() or {}
    ancien = (avant.get("contributions") or {}).get("total")
    if ancien and total < ancien * 0.7 and os.environ.get("FORCE") != "1":
        raise SystemExit(
            "Abandon : %d contributions contre %d precedemment, soit une chute de plus de "
            "30 pour cent. Le jeton a probablement perdu l'acces aux contributions privees. "
            "Relancer avec FORCE=1 si la baisse est reelle." % (total, ancien)
        )

    data = {
        "login": brut["login"],
        # Jour de la lecture de l'API (UTC), affiche dans le pied de page du
        # README par scripts/maj_readme.py. Un agregat de plus, aucun nom de
        # depot. Date au jour et non a la seconde : un horodatage complet
        # changerait a chaque execution et ferait commiter le bot meme sans
        # rien de neuf, alors que data.json est deja identique d'une
        # execution a l'autre le meme jour.
        "mesure": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "contributions": {
            "total": total,
            "commits": cc["totalCommitContributions"],
            "prives": cc["restrictedContributionsCount"],
            "pullRequests": cc["totalPullRequestContributions"],
            "issues": cc["totalIssueContributions"],
            "depotsCrees": cc["totalRepositoryContributions"],
            "semaines": cal["weeks"],
        },
        "depots": brut["repositories"]["totalCount"],
        "langages": top_languages(brut["repositories"]),
    }

    # Le GITHUB_TOKEN des Actions ne voit que les depots publics : il compte 5 depots
    # la ou le compte en a 14, et mesure les langages sur ce seul echantillon.
    # Dans ce cas on conserve les valeurs precedentes plutot que de les degrader.
    depots_avant = avant.get("depots")
    if depots_avant and data["depots"] < depots_avant * 0.7 and os.environ.get("FORCE") != "1":
        print("attention: %d depots vus contre %d precedemment, jeton sans acces aux depots "
              "prives. Depots et langages conserves tels quels." % (data["depots"], depots_avant))
        data["depots"] = depots_avant
        data["langages"] = avant.get("langages") or data["langages"]
    with open(DEST, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)

    octets = download_avatar(brut["avatarUrl"])
    print("ok:", login, total, "contributions,", len(data["langages"]),
          "langages, avatar", octets, "octets")


if __name__ == "__main__":
    main()
