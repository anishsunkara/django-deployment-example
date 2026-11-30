"""People-data provider (structured names/titles), merged with web research.

Why: web search can miss or garble who actually sits in a team. A contact
database gives structured names, titles and LinkedIn URLs; Claude then uses
them as anchors instead of guessing. Provider output is marked
source=<provider> and confidence="provider" so you can tell it apart.

Apollo integration is written against Apollo's documented REST API but has NOT
been exercised against the live service by the author. Failures are swallowed
(logged) so a provider problem never blocks a dossier.
"""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings

log = logging.getLogger(__name__)

SENIOR_TITLES = [
    "managing director", "head of", "group head", "partner", "chief executive",
    "chairman", "director", "senior banker", "vice president", "talent acquisition", "recruiter",
]
APOLLO = "https://api.apollo.io/api/v1"


def _apollo_post(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        f"{APOLLO}/{path}",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "X-Api-Key": settings.APOLLO_API_KEY,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _apollo_people(firm: str, team: str) -> list[dict]:
    orgs = _apollo_post("mixed_companies/search", {"q_organization_name": firm, "per_page": 3, "page": 1})
    org_list = orgs.get("organizations") or orgs.get("accounts") or []
    if not org_list:
        return []
    org = org_list[0]
    body = {
        "organization_ids": [org["id"]],
        "person_titles": SENIOR_TITLES,
        "person_locations": ["United Kingdom"],
        "per_page": 25,
        "page": 1,
    }
    if team:
        body["q_keywords"] = team
    out = []
    for p in _apollo_post("mixed_people/api_search", body).get("people", []):
        name = " ".join(x for x in [p.get("first_name"), p.get("last_name") or p.get("last_name_obfuscated")] if x)
        if not name:
            continue
        out.append({
            "name": name,
            "title": p.get("title") or "",
            "linkedin_url": p.get("linkedin_url") or "",
            "organization": (p.get("organization") or {}).get("name") or org.get("name", ""),
            "source": "apollo",
        })
    return out


def find_people(firm: str, team: str = "") -> list[dict]:
    if settings.PEOPLE_PROVIDER == "apollo" and settings.APOLLO_API_KEY:
        try:
            return _apollo_people(firm, team)
        except (urllib.error.URLError, KeyError, ValueError, TimeoutError) as e:
            log.warning("people provider failed for %s: %s", firm, e)
    return []


def prompt_block(known: list[dict]) -> str:
    if not known:
        return ""
    lines = "\n".join(f"- {p['name']} | {p['title']} | {p['linkedin_url']}" for p in known)
    return (
        "\n\nCONTACT-DATABASE LEADS (structured data, may be out of date or on a different team). "
        "Use web search to confirm each person's CURRENT role and team before treating them as a "
        "contact; drop anyone who has left or is in an unrelated team; note surname gaps. Also "
        "add people the database missed.\n" + lines
    )


def merge(dossier: dict, known: list[dict]) -> dict:
    """Add provider people the model did not already list (matched on name)."""
    people = dossier.setdefault("key_people", [])
    have = {p.get("name", "").strip().lower() for p in people}
    for k in known:
        if k["name"].strip().lower() in have:
            for p in people:  # attach LinkedIn to the model's entry
                if p.get("name", "").strip().lower() == k["name"].strip().lower() and k["linkedin_url"]:
                    p.setdefault("source_url", k["linkedin_url"])
            continue
        people.append({
            "name": k["name"], "title": k["title"], "relationship": "Other",
            "background": f"From {k['source']} contact database; not confirmed by web research.",
            "source_url": k["linkedin_url"], "confidence": "unverified",
        })
    return dossier
