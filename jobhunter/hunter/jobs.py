"""Background execution. Research takes minutes, so views start a thread and the
page polls via meta-refresh. Fine for a single-user tool; swap for Celery if you
ever host this for others."""
import functools
import logging
import threading

from django.db import close_old_connections
from django.utils import timezone

from . import research
from .models import Hunt, Opportunity, Profile

log = logging.getLogger(__name__)


def _spawn(fn, *args):
    t = threading.Thread(target=fn, args=args, daemon=True)
    t.start()
    return t


def _guard(fn):
    @functools.wraps(fn)
    def wrapper(*a):
        try:
            fn(*a)
        finally:
            close_old_connections()
    return wrapper


@_guard
def _run_hunt(hunt_id: int):
    hunt = Hunt.objects.get(pk=hunt_id)
    try:
        seen_qs = Opportunity.objects.all()
        seen = [f"{o.firm} - {o.team}".strip(" -") for o in seen_qs[:200]]
        keys = set(seen_qs.values_list("dedupe_key", flat=True))
        found = research.discover(Profile.get(), hunt.brief, seen=seen)
        for o in found:
            key = Opportunity.make_key(o.get("firm", ""), o.get("team", ""))
            if key in keys:
                continue
            keys.add(key)
            Opportunity.objects.create(
                hunt=hunt,
                firm=o.get("firm", "")[:200],
                team=o.get("team", "")[:200],
                role_title=o.get("role_title", "")[:200],
                location=o.get("location", "")[:200],
                kind=o.get("kind") if o.get("kind") in ("open_role", "situation") else "situation",
                fit_score=max(0, min(100, int(o.get("fit_score") or 0))),
                fit_rationale=o.get("fit_rationale", ""),
                why_now=o.get("why_now", ""),
                source_urls=o.get("source_urls", []),
            )
        hunt.status = Hunt.Status.DONE
    except Exception as e:  # surface anything to the UI
        log.exception("hunt failed")
        hunt.status, hunt.error = Hunt.Status.FAILED, str(e)
    hunt.save()


@_guard
def _run_dossier(opp_id: int):
    opp = Opportunity.objects.get(pk=opp_id)
    try:
        opp.dossier = research.build_dossier(opp, Profile.get())
        opp.dossier_status = Opportunity.DossierStatus.DONE
        opp.dossier_built = timezone.now()
        opp.dossier_error = ""
    except Exception as e:
        log.exception("dossier failed")
        opp.dossier_status, opp.dossier_error = Opportunity.DossierStatus.FAILED, str(e)
    opp.save()


def start_hunt(brief: str, sync: bool = False, scheduled: bool = False) -> Hunt:
    hunt = Hunt.objects.create(brief=brief, scheduled=scheduled)
    if sync:
        _run_hunt.__wrapped__(hunt.pk)
    else:
        _spawn(_run_hunt, hunt.pk)
    return hunt


def start_dossier(opp: Opportunity, sync: bool = False):
    opp.dossier_status = Opportunity.DossierStatus.RUNNING
    opp.save(update_fields=["dossier_status"])
    if sync:
        _run_dossier.__wrapped__(opp.pk)
    else:
        _spawn(_run_dossier, opp.pk)
