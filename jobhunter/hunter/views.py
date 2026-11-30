from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import jobs
from .models import Hunt, Opportunity, Profile


def dashboard(request):
    stage = request.GET.get("stage", "")
    opps = Opportunity.objects.select_related("hunt")
    opps = opps.filter(stage=stage) if stage else opps.exclude(stage=Opportunity.Stage.DISMISSED)
    profile = Profile.get()
    return render(request, "hunter/dashboard.html", {
        "opps": opps,
        "hunts": Hunt.objects.all()[:5],
        "running": Hunt.objects.filter(status=Hunt.Status.RUNNING).exists()
        or Opportunity.objects.filter(dossier_status=Opportunity.DossierStatus.RUNNING).exists(),
        "profile": profile,
        "stages": Opportunity.Stage.choices,
        "stage": stage,
    })


@require_POST
def profile(request):
    p = Profile.get()
    p.name = request.POST.get("name", "")
    p.background = request.POST.get("background", "")
    p.targets = request.POST.get("targets", "")
    p.save()
    return redirect("hunter:dashboard")


@require_POST
def new_hunt(request):
    brief = request.POST.get("brief", "").strip()
    if not brief:
        brief = "; ".join(Profile.get().target_list()) or "Investment banking UK"
    jobs.start_hunt(brief[:300])
    return redirect("hunter:dashboard")


def opportunity(request, pk):
    opp = get_object_or_404(Opportunity, pk=pk)
    return render(request, "hunter/opportunity.html", {
        "o": opp, "d": opp.dossier or {}, "stages": Opportunity.Stage.choices,
    })


@require_POST
def build_dossier(request, pk):
    opp = get_object_or_404(Opportunity, pk=pk)
    if opp.dossier_status != Opportunity.DossierStatus.RUNNING:
        jobs.start_dossier(opp)
    return redirect("hunter:opportunity", pk=pk)


@require_POST
def update(request, pk):
    opp = get_object_or_404(Opportunity, pk=pk)
    if request.POST.get("stage") in dict(Opportunity.Stage.choices):
        opp.stage = request.POST["stage"]
    if "notes" in request.POST:
        opp.notes = request.POST["notes"]
    opp.save()
    return redirect("hunter:opportunity", pk=pk)
