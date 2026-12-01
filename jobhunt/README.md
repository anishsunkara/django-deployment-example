# Job hunt (Claude Code session version)

Runs inside a Claude Code session using its built-in web search. No API key, no server.

1. Fill in `jobhunt/profile.md` (or just tell Claude your background and ask it to fill it in).
2. `/job-hunt` (optionally: `/job-hunt healthcare M&A, director, London mid-market`) - saves only new matches.
3. `/job-dossier <id>` - who to contact, recent deals, clients, draft message -> `jobhunt/dossiers/`.
4. Track: `python3 jobhunt/tracker.py list | show ID | set ID stage contacted`.

Daily: ask Claude to schedule `/job-hunt` as a recurring task. Commit `jobhunt/` to keep your tracker.
Names/titles come from web search: verify before contacting anyone.
(The Django app in `jobhunter/` is the standalone web version of the same idea.)

## Privacy
This repo is public. `jobhunt/profile.md`, `opportunities.json` and `dossiers/` are git-ignored so your CV and search stay local.
First time: `cp jobhunt/profile.example.md jobhunt/profile.md` and fill it in (the tracker creates `opportunities.json` itself).
