# Job Hunter

Finds situations that fit you (UK investment banking, healthcare leadership), including roles that
are not advertised, then builds an outreach dossier: MDs / group heads, recent deals, typical
clients, momentum signals, risks, and a draft first message. Research runs on Claude with live
web search; every person and deal carries a source URL and a confidence flag.

## Run
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=...
    python manage.py migrate && python manage.py runserver

1. Fill in your **profile** (background matters: fit scores are only as good as this).
2. **Hunt** (blank brief = all your targets, or e.g. "Healthcare M&A, Director, London mid-market").
3. Open an opportunity -> **Build dossier**. Track status and notes per opportunity.

Config (env): `JOBHUNTER_MODEL` (default `claude-opus-5-5`), `JOBHUNTER_MAX_SEARCHES` (default 25).
A hunt or dossier takes a few minutes and costs real API tokens plus web searches.

## Caveats
- Names/titles come from web search and can be stale or wrong. Verify before you send anything.
- Research runs in a background thread: fine for one user on `runserver`, not for multi-worker hosting.
- Tests mock the model: `python manage.py test`.

## Daily scheduled hunt
    python manage.py run_hunts                 # one hunt per profile target
    python manage.py run_hunts --brief "Healthcare M&A, London" --dossiers
cron, daily 07:00: `0 7 * * * cd /path/to/jobhunter && ANTHROPIC_API_KEY=... python manage.py run_hunts --dossiers`

Only **new** firm/team pairs are reported: everything seen before (dismissed included) is excluded,
both in the prompt and by a dedupe key. Matches below `JOBHUNTER_MIN_FIT` (default 60) are saved
but not reported. Set `JOBHUNTER_NOTIFY_EMAIL` (and configure `MAILERS` for real SMTP) for a digest;
by default it prints to the console. The cron machine must stay on: a laptop that is asleep misses the run.

## People discovery (Apollo)
Set `APOLLO_API_KEY`. Dossiers then pull senior UK contacts from Apollo (names, titles, LinkedIn),
hand them to Claude as leads to confirm against the web, and add any it didn't confirm as
`unverified`. The Apollo client is untested against the live API; if it fails it logs a warning
and the dossier falls back to web research only. Apollo's API plans may hide surnames or limit
search access; check your plan. Respect Apollo's and LinkedIn's terms and UK GDPR/PECR when
contacting people.
