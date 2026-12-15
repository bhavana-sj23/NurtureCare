"""Core views: error handlers and free government schemes guide."""

from django.db.models import Q
from django.shortcuts import render

from .models import GovernmentScheme


def error_404_view(request, exception):
    return render(request, "errors/404.html", status=404)


def error_500_view(request):
    return render(request, "errors/500.html", status=500)


def schemes_list_view(request):
    """Searchable list of free government child and mother health schemes."""
    query = request.GET.get("q", "").strip()
    schemes = GovernmentScheme.objects.all()
    if query:
        schemes = schemes.filter(
            Q(name__icontains=query)
            | Q(short_code__icontains=query)
            | Q(target_group__icontains=query)
            | Q(benefit_summary__icontains=query)
        )
    return render(
        request,
        "core/schemes.html",
        {"schemes": schemes, "query": query},
    )
