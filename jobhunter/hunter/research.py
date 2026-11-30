"""Claude + live web search research layer.

Two jobs:
  discover()       -> list of firms/teams/roles that fit the profile
  build_dossier()  -> who to contact, recent deals, clients, outreach angles

Everything the model returns must carry source URLs; names it cannot verify
must be flagged rather than guessed.
"""
import json
import re

import anthropic
from django.conf import settings

SYSTEM = """You are a senior executive-search researcher supporting one candidate's \
job hunt in investment banking (UK) and healthcare leadership. You research with live web \
search and report only what sources support.

Rules:
- Never invent people, deals, titles or numbers. If you cannot verify something, say so in \
the relevant field ("unverified") or leave it out. A shorter, true dossier beats a fuller, \
guessed one.
- Prefer primary sources: firm websites and team pages, regulatory filings (FCA register, \
Companies House, CQC), deal announcements, league-table / trade press (Mergermarket, \
Healthcare Markets, Health Investor, HSJ, Financial News, Reuters), LinkedIn-indexed \
profiles. Record the URL for every claim that matters, and the date where relevant.
- Today's date matters: favour the last 12-18 months and say how recent each item is.
- Roles do not need to be advertised. Strong 'situations' include: a team that just lost \
or gained senior people, a recent mandate/fund/acquisition needing capacity, a new office \
or sector push, a merger integration, a new regulatory-driven growth area.
- Respond with a single JSON object in a ```json fenced block as the last thing you write, \
and nothing after it."""


class ResearchError(Exception):
    pass


def _client():
    return anthropic.Anthropic()


def _run(user_prompt: str, max_searches: int | None = None) -> str:
    """Run one research conversation (handles server-tool pause_turn) and return final text."""
    client = _client()
    tools = [
        {
            "type": "web_search_20260209",
            "name": "web_search",
            "max_uses": max_searches or settings.JOBHUNTER_MAX_SEARCHES,
            "user_location": {"type": "approximate", "country": "GB", "city": "London"},
        }
    ]
    messages = [{"role": "user", "content": user_prompt}]
    for _ in range(8):  # pause_turn continuation guard
        with client.messages.stream(
            model=settings.JOBHUNTER_MODEL,
            max_tokens=32000,
            system=SYSTEM,
            tools=tools,
            output_config={"effort": "high"},
            messages=messages,
        ) as stream:
            resp = stream.get_final_message()
        if resp.stop_reason == "refusal":
            raise ResearchError("The model declined this request.")
        if resp.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": resp.content})
            continue
        text = "".join(b.text for b in resp.content if b.type == "text")
        if resp.stop_reason == "max_tokens":
            raise ResearchError("Response was cut off (max_tokens); try a narrower brief.")
        return text
    raise ResearchError("Research did not finish within the continuation limit.")


def extract_json(text: str):
    fenced = re.findall(r"```json\s*(.*?)```", text, re.S)
    candidate = fenced[-1] if fenced else text[text.find("{"): text.rfind("}") + 1]
    try:
        return json.loads(candidate)
    except (json.JSONDecodeError, ValueError) as e:
        raise ResearchError(f"Could not parse model output as JSON: {e}")


DISCOVER_PROMPT = """CANDIDATE
Name: {name}
Background:
{background}

Overall targets: {targets}

THIS HUNT: {brief}
Return up to {n} opportunities, best fit first.
ALREADY SEEN (do not return these again; find different firms/teams, or the same firm \
only if it is a genuinely different team):
{seen}

For each, find the specific team/division (not just the firm), and decide whether it is an \
advertised role or a 'situation' (see rules). Score fit 0-100 against the candidate's \
background, being honest about gaps.

JSON shape:
{{"opportunities": [{{
  "firm": str, "team": str, "role_title": str (blank if no posted role), "location": str,
  "kind": "open_role" | "situation",
  "fit_score": int, "fit_rationale": str (specific, cites the candidate's background and any gaps),
  "why_now": str (the trigger that makes this a live situation, with dates),
  "source_urls": [str]
}}]}}"""


def discover(profile, brief: str, n: int = 8, seen: list[str] | None = None) -> list[dict]:
    text = _run(
        DISCOVER_PROMPT.format(
            name=profile.name or "(not given)",
            background=profile.background or "(not given - infer fit from targets only and say so)",
            targets="; ".join(profile.target_list()),
            brief=brief,
            n=n,
            seen="\n".join(f"- {x}" for x in (seen or [])) or "(none)",
        )
    )
    return extract_json(text).get("opportunities", [])


DOSSIER_PROMPT = """CANDIDATE
Name: {name}
Background:
{background}

OPPORTUNITY
Firm: {firm}
Team: {team}
Role/situation: {role} ({kind})
Location: {location}
Why it surfaced: {why_now}
Known sources: {sources}

Build an outreach dossier so the candidate can contact the right people with an informed, \
specific message. Research the firm AND the specific team. Cover:

JSON shape:
{{
 "firm_overview": str,
 "team_overview": str (size, mandate, sector/product focus, where it sits in the firm),
 "key_people": [{{"name": str, "title": str, "relationship": "MD|Group Head|Partner|Director|HR/Talent|Other",
     "background": str (prior firms, sectors, tenure), "source_url": str, "confidence": "verified|likely|unverified"}}],
 "recent_deals": [{{"deal": str, "date": str, "firm_role": str, "size": str, "sector": str,
     "people_involved": [str], "source_url": str}}],
 "typical_clients": str (types of client: sponsors, corporates, public bodies; named examples with sources),
 "sector_focus": [str],
 "momentum_and_signals": [str] (hires/departures, new mandates, league-table moves, funding, regulatory changes; dated),
 "risks_or_flags": [str] (restructuring, layoffs, culture, visa/regulatory constraints, anything the candidate should know),
 "outreach_plan": {{"first_contact": str (who and why them), "angle": str,
     "talking_points": [str] (specific deals/themes tying the candidate's background to the team),
     "draft_message": str (under 120 words, specific, no flattery, clear ask)}},
 "gaps": [str] (what you could not verify)
}}"""


def build_dossier(opp, profile) -> dict:
    from . import people

    known = people.find_people(opp.firm, opp.team)  # [] if no provider configured
    text = _run(
        DOSSIER_PROMPT.format(
            name=profile.name or "(not given)",
            background=profile.background or "(not given)",
            firm=opp.firm,
            team=opp.team or "(unspecified)",
            role=opp.role_title or "no posted role",
            kind=opp.get_kind_display(),
            location=opp.location or "UK",
            why_now=opp.why_now,
            sources=", ".join(opp.source_urls) or "none",
        )
        + people.prompt_block(known),
        max_searches=settings.JOBHUNTER_MAX_SEARCHES + 10,
    )
    return people.merge(extract_json(text), known)
