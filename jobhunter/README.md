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
