---
name: job-hunt
description: Hunt for job opportunities that fit the user's profile (UK investment banking, healthcare leadership), including unadvertised "situations". Use when the user asks to hunt, find new opportunities or run the daily sweep. Finds only NEW firm/team matches and saves them to the tracker.
---

# Job hunt

Research with the web search tool (load it with ToolSearch `select:WebSearch` if it is deferred), score fit, save new matches.

## Steps
1. Read `jobhunt/profile.md` (if missing, copy `jobhunt/profile.example.md` to it first). If the Background section is empty, ask the user for it before searching: fit scores are meaningless without it.
2. Run `python3 jobhunt/tracker.py seen` and treat every line as already found: do not return those firm/team pairs again (a genuinely different team at the same firm is fine).
3. Decide the brief: the user's request if given, otherwise one pass per target in the profile.
4. Search. Use several searches per target, not one. Good angles:
   - Advertised roles: firm career pages, headhunter and job-board listings.
   - **Situations (no posted role)**: senior hires/departures at a team (last 12 months), new mandates, fund closes or acquisitions needing capacity, new office or sector push, post-merger integration, regulatory-driven growth, league-table movers, healthcare provider/operator groups expanding (CQC-registered, PE-backed platforms).
   - Primary and trade sources: firm sites, Companies House, FCA register, CQC, Mergermarket, Healthcare Markets, Health Investor, HSJ, Financial News, Reuters, press releases.
   Prefer the last 12-18 months and note dates. Never invent firms, people, deals or numbers; if unsure, say "unverified" or omit.
5. Pick up to ~8 best matches, best fit first. For each: firm, team (be specific), role_title (blank if none), location, kind (`open_role` or `situation`), fit_score 0-100 against the profile (be honest about gaps), fit_rationale, why_now (the dated trigger), source_urls.
6. Save: pipe a JSON list of those objects to `python3 jobhunt/tracker.py add`. It prints only the NEW ones; duplicates are dropped.
7. Report to the user: the new matches (id, score, one line on why now, a link) and how many were duplicates. Offer to build a dossier on any of them (`/job-dossier <id>`). Do not build dossiers unprompted unless the user asked for them.

Keep the final report short; the detail lives in the tracker.
