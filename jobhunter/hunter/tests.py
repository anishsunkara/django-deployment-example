from unittest import mock

from django.test import TestCase
from django.urls import reverse

from . import jobs, research
from .models import Hunt, Opportunity, Profile

FAKE_DISCOVERY = [{
    "firm": "Acme Partners", "team": "Healthcare M&A", "role_title": "", "location": "London",
    "kind": "situation", "fit_score": 82, "fit_rationale": "Sector match",
    "why_now": "Lost two MDs in Oct 2026", "source_urls": ["https://example.com/a"],
}]
FAKE_DOSSIER = {
    "firm_overview": "x", "team_overview": "y", "typical_clients": "PE sponsors",
    "key_people": [{"name": "A B", "title": "MD", "relationship": "MD", "background": "",
                    "source_url": "https://example.com", "confidence": "verified"}],
    "recent_deals": [], "outreach_plan": {"draft_message": "Hello", "talking_points": []}, "gaps": [],
}


class ParsingTests(TestCase):
    def test_extracts_last_fenced_json(self):
        text = 'thinking {"a":1}\n```json\n{"opportunities": []}\n```'
        self.assertEqual(research.extract_json(text), {"opportunities": []})

    def test_bad_json_raises(self):
        with self.assertRaises(research.ResearchError):
            research.extract_json("```json\n{nope\n```")


class FlowTests(TestCase):
    @mock.patch("hunter.research.discover", return_value=FAKE_DISCOVERY)
    def test_hunt_creates_opportunities(self, _):
        hunt = jobs.start_hunt("healthcare", sync=True)
        hunt.refresh_from_db()
        self.assertEqual(hunt.status, Hunt.Status.DONE)
        self.assertEqual(Opportunity.objects.get().fit_score, 82)

    @mock.patch("hunter.research.discover", side_effect=research.ResearchError("boom"))
    def test_hunt_failure_is_recorded(self, _):
        hunt = jobs.start_hunt("x", sync=True)
        hunt.refresh_from_db()
        self.assertEqual((hunt.status, hunt.error), (Hunt.Status.FAILED, "boom"))

    @mock.patch("hunter.research.build_dossier", return_value=FAKE_DOSSIER)
    def test_dossier_renders(self, _):
        hunt = Hunt.objects.create(brief="b")
        opp = Opportunity.objects.create(hunt=hunt, firm="Acme")
        jobs.start_dossier(opp, sync=True)
        r = self.client.get(reverse("hunter:opportunity", args=[opp.pk]))
        self.assertContains(r, "A B")
        self.assertContains(r, "PE sponsors")

    def test_pages_and_updates(self):
        hunt = Hunt.objects.create(brief="b")
        opp = Opportunity.objects.create(hunt=hunt, firm="Acme")
        self.assertEqual(self.client.get("/").status_code, 200)
        self.client.post(reverse("hunter:update", args=[opp.pk]), {"stage": "contacted", "notes": "n"})
        opp.refresh_from_db()
        self.assertEqual((opp.stage, opp.notes), ("contacted", "n"))
        self.client.post(reverse("hunter:profile"), {"name": "Me", "background": "bg", "targets": "t"})
        self.assertEqual(Profile.get().name, "Me")
