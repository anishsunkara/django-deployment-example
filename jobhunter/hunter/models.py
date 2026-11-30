from django.db import models


class Profile(models.Model):
    """Who you are. Single row; edited from the dashboard."""

    name = models.CharField(max_length=200, blank=True)
    background = models.TextField(
        blank=True,
        help_text="Career history, deal/sector experience, qualifications, languages, what you want next.",
    )
    targets = models.TextField(
        blank=True,
        default="Investment banking, UK (London)\nHealthcare Director / senior healthcare leadership",
        help_text="One target per line, e.g. 'Investment banking UK', 'Healthcare Director'.",
    )

    def target_list(self):
        return [t.strip() for t in self.targets.splitlines() if t.strip()]

    def __str__(self):
        return self.name or "Profile"

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Hunt(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running"
        DONE = "done"
        FAILED = "failed"

    brief = models.CharField(max_length=300, help_text="What to hunt for in this run")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)
    error = models.TextField(blank=True)
    scheduled = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return self.brief


class Opportunity(models.Model):
    class Kind(models.TextChoices):
        OPEN_ROLE = "open_role", "Open role"
        SITUATION = "situation", "Situation (no posted role)"

    class Stage(models.TextChoices):
        NEW = "new", "New"
        SHORTLISTED = "shortlisted", "Shortlisted"
        CONTACTED = "contacted", "Contacted"
        REPLIED = "replied", "Replied"
        DISMISSED = "dismissed", "Dismissed"

    class DossierStatus(models.TextChoices):
        NONE = "none", "Not built"
        RUNNING = "running", "Building"
        DONE = "done", "Ready"
        FAILED = "failed", "Failed"

    hunt = models.ForeignKey(Hunt, on_delete=models.CASCADE, related_name="opportunities")
    dedupe_key = models.CharField(max_length=420, blank=True, db_index=True)
    firm = models.CharField(max_length=200)
    team = models.CharField(max_length=200, blank=True)
    role_title = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=200, blank=True)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.SITUATION)
    fit_score = models.PositiveSmallIntegerField(default=0)
    fit_rationale = models.TextField(blank=True)
    why_now = models.TextField(blank=True)
    source_urls = models.JSONField(default=list, blank=True)
    stage = models.CharField(max_length=12, choices=Stage.choices, default=Stage.NEW)
    notes = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)

    dossier = models.JSONField(default=dict, blank=True)
    dossier_status = models.CharField(max_length=10, choices=DossierStatus.choices, default=DossierStatus.NONE)
    dossier_error = models.TextField(blank=True)
    dossier_built = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-fit_score", "firm"]
        verbose_name_plural = "opportunities"

    @staticmethod
    def make_key(firm: str, team: str = "") -> str:
        norm = lambda x: " ".join("".join(c.lower() if c.isalnum() else " " for c in x).split())
        return f"{norm(firm)}|{norm(team)}"

    def save(self, *a, **kw):
        if not self.dedupe_key:
            self.dedupe_key = self.make_key(self.firm, self.team)
        super().save(*a, **kw)

    def __str__(self):
        return f"{self.firm} - {self.team or self.role_title}"
