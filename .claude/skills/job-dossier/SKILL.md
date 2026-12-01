---
name: job-dossier
description: Build an outreach dossier for a tracked job opportunity - key people (MDs, group heads), recent deals, typical clients, momentum signals, risks and a draft first message. Use when the user gives an opportunity id or firm and wants who to contact and how.
---

# Job dossier

Argument: an opportunity id from `python3 jobhunt/tracker.py list` (or a firm name; find its id the same way).

## Steps
1. `python3 jobhunt/tracker.py show <id>` and read `jobhunt/profile.md`.
2. Research with the web search tool (load via ToolSearch `select:WebSearch` if deferred): the firm AND the specific team.
   - **People**: team pages, firm leadership pages, deal announcements, press quotes, FCA register, Companies House officers, conference speaker lists. Capture MDs, group/sector heads, partners, and a talent/HR contact. Confirm each person's CURRENT role (people move; discard anyone whose latest source is old).
   - **Recent deals** (last 12-18 months): deal, date, firm's role, size, sector, people named.
   - **Clients**: types (sponsors, corporates, public bodies) with named examples where sourced.
   - **Signals**: hires/departures, mandates, league-table moves, funding, regulatory changes. Dated.
   - **Flags**: restructuring, layoffs, culture, visa or regulatory constraints.
3. Rules: every person and deal gets a source URL. Mark each person `verified` (two sources, or firm's own page), `likely`, or `unverified`. Never guess names, titles or numbers. Leave out what you cannot support and list it under "Not verified".
4. Write `jobhunt/dossiers/<id>-<firm-slug>.md` with sections: Snapshot (firm, team, why it fits the profile), Who to know (table: name, title, background, confidence, source), Recent deals (table), Clients and focus, Signals, Flags, Outreach plan (who first and why, angle, talking points tying the user's background to specific deals, draft message under 120 words: specific, no flattery, clear ask), Not verified.
5. `python3 jobhunt/tracker.py set <id> dossier dossiers/<file>.md`.
6. Tell the user the top 2-3 contacts, the angle, and the draft message, and where the file is. Remind them to verify names and titles on the firm site or LinkedIn before sending anything. Do not send messages or contact anyone.
