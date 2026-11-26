"""Recupere les donnees de contribution GitHub (GraphQL) et les ecrit en JSON."""
import json
import os
import shutil
import subprocess
import sys
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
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
    # Volontairement limite au compte : data.json est versionne et deviendra
    # public, il ne doit porter aucun nom de depot prive.
    repositories(ownerAffiliations: OWNER) {
      totalCount
    }
  }
}
"""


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


GH = shutil.which("gh") or "gh"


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
    return payload["data"]["user"]


def previous_total(dest):
    """Total deja publie, pour detecter un jeton qui a perdu l'acces aux depots prives."""
    try:
        with open(dest, encoding="utf-8") as fh:
            old = json.load(fh)
        return old["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    except (OSError, KeyError, ValueError):
        return None


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PROFILE_LOGIN", "Ramcy-cloud")
    data = fetch(login)
    dest = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data.json")
    total = data["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    old = previous_total(dest)
    if old and total < old * 0.7 and os.environ.get("FORCE") != "1":
        raise SystemExit(
            "Abandon : %d contributions contre %d precedemment, soit une chute de plus de 30 pour cent. "
            "Le jeton a probablement perdu l'acces aux contributions privees. "
            "Relancer avec FORCE=1 si la baisse est reelle." % (total, old)
        )

    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print("ok:", login, total, "contributions")


if __name__ == "__main__":
    main()
