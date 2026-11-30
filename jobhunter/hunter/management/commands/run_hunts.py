"""Scheduled hunt: run one hunt per profile target (or --brief), keep only NEW
opportunities (deduped against everything seen, dismissed included), and
optionally email a digest.

    python manage.py run_hunts                # all targets
    python manage.py run_hunts --brief "Healthcare M&A, London"
    python manage.py run_hunts --dossiers     # also auto-build dossiers for strong fits

cron (daily 07:00):  0 7 * * *  cd /path/jobhunter && python manage.py run_hunts
"""
from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand

from hunter import jobs
from hunter.models import Hunt, Opportunity, Profile


class Command(BaseCommand):
    help = "Run scheduled hunts and report only new opportunities."

    def add_arguments(self, parser):
        parser.add_argument("--brief", action="append", help="Override targets (repeatable)")
        parser.add_argument("--min-fit", type=int, default=settings.JOBHUNTER_MIN_FIT)
        parser.add_argument("--dossiers", action="store_true", help="Build dossiers for new strong fits")

    def handle(self, *args, **o):
        briefs = o["brief"] or Profile.get().target_list()
        if not briefs:
            self.stderr.write("No targets: add some to your profile or pass --brief.")
            return
        new, failures = [], []
        for brief in briefs:
            hunt = jobs.start_hunt(brief[:300], sync=True, scheduled=True)
            hunt.refresh_from_db()
            if hunt.status == Hunt.Status.FAILED:
                failures.append(f"{brief}: {hunt.error}")
                continue
            new += list(hunt.opportunities.filter(fit_score__gte=o["min_fit"]))

        if o["dossiers"]:
            for opp in new:
                jobs.start_dossier(opp, sync=True)

        new.sort(key=lambda x: -x.fit_score)
        lines = [f"[{x.fit_score}] {x.firm} - {x.team or x.role_title} ({x.get_kind_display()}): {x.why_now}" for x in new]
        body = "\n".join(lines) or "No new matches above the fit threshold."
        if failures:
            body += "\n\nFailed hunts:\n" + "\n".join(failures)
        self.stdout.write(body)
        if settings.JOBHUNTER_NOTIFY_EMAIL and (new or failures):
            send_mail(f"Job Hunter: {len(new)} new", body, None, [settings.JOBHUNTER_NOTIFY_EMAIL])
