"""Views for parent accounts, child profiles, and the main dashboard."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.clinics.models import SavedContact
from apps.nutrition.models import GrowthRecord
from apps.vaccines.models import get_child_vaccine_schedule

from .forms import ChildForm, ParentLoginForm, ParentSignupForm
from .models import Child, ChildMilestone, Milestone


def home_view(request):
    """Show dashboard for logged-in parents, or simple welcome page."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    return render(request, "accounts/home.html")


def signup_view(request):
    """Register a new parent account with email and password."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = ParentSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request, _("Welcome to NurtureCare! Add your child below.")
            )
            return redirect("accounts:child_add")
    else:
        form = ParentSignupForm()

    return render(request, "accounts/signup.html", {"form": form})


def login_view(request):
    """Log in an existing parent."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = ParentLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            next_url = request.GET.get("next") or "accounts:dashboard"
            return redirect(next_url)
    else:
        form = ParentLoginForm(request)

    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    """Log out the parent via POST (CSRF-protected)."""
    logout(request)
    messages.info(request, _("You have been logged out."))
    return redirect("accounts:login")


@login_required
def dashboard_view(request):
    """Parent dashboard showing children, upcoming vaccines, and quick links."""
    children = request.user.children.all()
    child_cards = []
    for child in children:
        sched = get_child_vaccine_schedule(child)
        next_vaccine = (
            sched["overdue"][0]
            if sched["overdue"]
            else (
                sched["due_soon"][0]
                if sched["due_soon"]
                else (sched["upcoming"][0] if sched["upcoming"] else None)
            )
        )
        child_cards.append(
            {
                "child": child,
                "overdue_count": len(sched["overdue"]),
                "due_soon_count": len(sched["due_soon"]),
                "next_vaccine": next_vaccine,
            }
        )

    return render(
        request,
        "accounts/dashboard.html",
        {
            "child_cards": child_cards,
        },
    )


@login_required
def child_add_view(request):
    """Add a new child to the logged-in parent's account."""
    if request.method == "POST":
        form = ChildForm(request.POST)
        if form.is_valid():
            child = form.save(commit=False)
            child.parent = request.user
            child.save()
            messages.success(
                request,
                _("%(name)s has been added.") % {"name": child.name},
            )
            return redirect("accounts:dashboard")
    else:
        form = ChildForm()

    return render(
        request,
        "accounts/child_form.html",
        {"form": form, "is_edit": False},
    )


@login_required
def child_edit_view(request, child_id):
    """Edit an existing child belonging to the logged-in parent."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    if request.method == "POST":
        form = ChildForm(request.POST, instance=child)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                _("%(name)s's details updated.") % {"name": child.name},
            )
            return redirect("accounts:dashboard")
    else:
        form = ChildForm(instance=child)

    return render(
        request,
        "accounts/child_form.html",
        {"form": form, "child": child, "is_edit": True},
    )


@login_required
@require_POST
def child_delete_view(request, child_id):
    """Delete a child profile belonging to the logged-in parent."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    name = child.name
    child.delete()
    messages.info(
        request, _("%(name)s was removed.") % {"name": name}
    )
    return redirect("accounts:dashboard")


@login_required
def child_health_card_view(request, child_id):
    """Clean 1-page printable summary of vaccines, growth, and saved contacts."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    schedule = get_child_vaccine_schedule(child)
    latest_growth = GrowthRecord.objects.filter(child=child).first()
    latest_status = latest_growth.who_status() if latest_growth else None
    contacts = SavedContact.objects.filter(parent=request.user)[:3]

    return render(
        request,
        "accounts/health_card.html",
        {
            "child": child,
            "schedule": schedule,
            "latest_growth": latest_growth,
            "latest_status": latest_status,
            "contacts": contacts,
        },
    )


@login_required
def child_milestones_view(request, child_id):
    """Display age-based developmental milestones checklist for a child."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    children = request.user.children.all()
    achieved_ids = set(
        ChildMilestone.objects.filter(child=child).values_list(
            "milestone_id", flat=True
        )
    )
    age_months = child.age_in_months()

    items = []
    past_due_unchecked = 0
    for m in Milestone.objects.all():
        done = m.id in achieved_ids
        needs_check = (not done) and (age_months > m.age_months + 1)
        if needs_check:
            past_due_unchecked += 1
        items.append(
            {
                "milestone": m,
                "done": done,
                "needs_check": needs_check,
            }
        )

    return render(
        request,
        "accounts/milestones.html",
        {
            "child": child,
            "children": children,
            "items": items,
            "achieved_count": len(achieved_ids),
            "total_count": len(items),
            "past_due_unchecked": past_due_unchecked,
        },
    )


@login_required
@require_POST
def toggle_milestone_view(request, child_id, milestone_id):
    """Toggle a developmental milestone as achieved or not yet achieved."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    milestone = get_object_or_404(Milestone, pk=milestone_id)

    record = ChildMilestone.objects.filter(
        child=child, milestone=milestone
    ).first()
    if record:
        record.delete()
    else:
        ChildMilestone.objects.create(child=child, milestone=milestone)

    return redirect("accounts:milestones", child_id=child.id)
