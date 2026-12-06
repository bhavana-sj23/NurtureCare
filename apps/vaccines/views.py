"""Views for the child vaccine tracker."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.models import Child

from .models import Vaccine, VaccineRecord, get_child_vaccine_schedule


@login_required
def vaccine_index_view(request):
    """Redirect to the first child's vaccine page or ask to add a child."""
    first_child = request.user.children.first()
    if first_child:
        return redirect("vaccines:child_schedule", child_id=first_child.id)
    messages.info(request, _("Add a child first to see their vaccine dates."))
    return redirect("accounts:child_add")


@login_required
def child_schedule_view(request, child_id):
    """Display overdue, due-soon, upcoming, and given vaccines for a child."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    children = request.user.children.all()
    schedule = get_child_vaccine_schedule(child)

    return render(
        request,
        "vaccines/schedule.html",
        {
            "child": child,
            "children": children,
            "schedule": schedule,
        },
    )


@login_required
@require_POST
def toggle_vaccine_given_view(request, child_id, vaccine_id):
    """Mark or unmark a vaccine as given for the parent's child."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    vaccine = get_object_or_404(Vaccine, pk=vaccine_id)

    record = VaccineRecord.objects.filter(child=child, vaccine=vaccine).first()
    if record:
        record.delete()
        messages.info(
            request,
            _("%(vaccine)s marked as not given.") % {"vaccine": vaccine.name},
        )
    else:
        VaccineRecord.objects.create(child=child, vaccine=vaccine)
        messages.success(
            request,
            _("%(vaccine)s marked as given!") % {"vaccine": vaccine.name},
        )

    return redirect("vaccines:child_schedule", child_id=child.id)
