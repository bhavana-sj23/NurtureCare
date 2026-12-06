"""Views for searchable home remedies and safety detail pages."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Remedy


def remedy_list_view(request):
    """Searchable list of home remedies."""
    query = request.GET.get("q", "").strip()
    remedies = Remedy.objects.all()
    if query:
        remedies = remedies.filter(
            Q(problem__icontains=query)
            | Q(symptoms__icontains=query)
            | Q(ingredients__icontains=query)
        )
    return render(
        request,
        "remedies/list.html",
        {"remedies": remedies, "query": query},
    )


def remedy_detail_view(request, remedy_id):
    """Detail page showing steps, age warning, and prominent red doctor box."""
    remedy = get_object_or_404(Remedy, pk=remedy_id)
    return render(request, "remedies/detail.html", {"remedy": remedy})
