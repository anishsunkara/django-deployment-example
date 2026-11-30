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


class DedupeAndScheduleTests(TestCase):
    @mock.patch("hunter.research.discover")
    def test_second_run_only_adds_new(self, disc):
        from django.core.management import call_command
        from io import StringIO
        Profile.objects.create(pk=1, targets="Healthcare IB")
        a = dict(FAKE_DISCOVERY[0])
        b = dict(a, firm="Beta Capital", fit_score=75)
        disc.return_value = [a]
        call_command("run_hunts", stdout=StringIO())
        disc.return_value = [a, b, dict(b, fit_score=10, firm="Low Fit LLP")]
        out = StringIO()
        call_command("run_hunts", stdout=out)
        self.assertEqual(Opportunity.objects.count(), 3)
        text = out.getvalue()
        self.assertIn("Beta Capital", text)
        self.assertNotIn("Acme", text)       # already seen -> not reported
        self.assertNotIn("Low Fit", text)    # below threshold -> not reported
        self.assertTrue(Hunt.objects.filter(scheduled=True).exists())

    def test_dismissed_stays_deduped(self):
        h = Hunt.objects.create(brief="b")
        Opportunity.objects.create(hunt=h, firm="Acme Partners!", team="Healthcare  M&A", stage="dismissed")
        self.assertEqual(Opportunity.make_key("acme partners", "healthcare m&a"),
                         Opportunity.objects.get().dedupe_key)


class PeopleTests(TestCase):
    def test_merge_adds_unseen_and_dedupes(self):
        from . import people
        d = {"key_people": [{"name": "Jane Doe", "title": "MD", "confidence": "verified"}]}
        known = [{"name": "jane doe", "title": "MD", "linkedin_url": "https://l/jane", "source": "apollo"},
                 {"name": "Bob Roe", "title": "Head of X", "linkedin_url": "", "source": "apollo"}]
        out = people.merge(d, known)
        self.assertEqual([p["name"] for p in out["key_people"]], ["Jane Doe", "Bob Roe"])
        self.assertEqual(out["key_people"][0]["source_url"], "https://l/jane")
        self.assertEqual(out["key_people"][1]["confidence"], "unverified")

    def test_no_provider_returns_empty(self):
        from . import people
        with self.settings(PEOPLE_PROVIDER="", APOLLO_API_KEY=""):
            self.assertEqual(people.find_people("Acme"), [])

    @mock.patch("hunter.people._apollo_post")
    def test_apollo_parsing(self, post):
        from . import people
        post.side_effect = [
            {"organizations": [{"id": "o1", "name": "Acme"}]},
            {"people": [{"first_name": "Jane", "last_name_obfuscated": "D**", "title": "MD",
                         "linkedin_url": "https://l/j"}, {"title": "no name"}]},
        ]
        with self.settings(PEOPLE_PROVIDER="apollo", APOLLO_API_KEY="k"):
            r = people.find_people("Acme", "Healthcare")
        self.assertEqual(r[0]["name"], "Jane D**")
        self.assertEqual(len(r), 1)
