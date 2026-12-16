"""Views for nutritional guidelines, food scanning, and growth tracking."""

from datetime import date

import requests

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from apps.accounts.models import Child

from .ml_predictor import predict_growth_risk
from .models import AgeGroup, GrowthRecord
from .services import (
    AIServiceError,
    analyze_food_photo_with_vision,
    ask_ai_about_food,
    evaluate_food_for_age,
    fetch_barcode_open_food_facts,
    generate_daily_meal_plan,
    search_open_food_facts,
)


def nutrition_index_view(request):
    """Show all age groups and default to the first one (or child's age)."""
    age_groups = AgeGroup.objects.all()
    selected_group = age_groups.first()
    group_code = request.GET.get("age")
    if group_code:
        selected_group = get_object_or_404(AgeGroup, code=group_code)
    elif request.user.is_authenticated:
        child_id = request.GET.get("child")
        child = (
            request.user.children.filter(pk=child_id).first()
            if child_id
            else request.user.children.first()
        )
        if child:
            months = child.age_in_months()
            match = age_groups.filter(
                min_months__lte=months, max_months__gte=months
            ).first()
            if match:
                selected_group = match

    categories = (
        selected_group.categories.all() if selected_group else []
    )
    return render(
        request,
        "nutrition/guidelines.html",
        {
            "age_groups": age_groups,
            "selected_group": selected_group,
            "categories": categories,
        },
    )


def food_scan_view(request):
    """Search foods, scan barcodes (Open Food Facts), or upload a food photo."""
    children = (
        request.user.children.all() if request.user.is_authenticated else []
    )
    selected_child = None
    age_months = 18.0  # Sensible default if user is not logged in

    child_id = request.GET.get("child") or request.POST.get("child_id")
    if request.user.is_authenticated:
        selected_child = (
            request.user.children.filter(pk=child_id).first()
            if child_id
            else request.user.children.first()
        )
        if selected_child:
            age_months = selected_child.age_in_months()

    query = request.GET.get("q", "").strip()
    barcode = request.GET.get("barcode", "").strip()
    ai_food = request.GET.get("ai_food", "").strip()
    search_results = []
    selected_food = None
    fit_result = None
    ai_advice = None
    error_msg = None

    try:
        if request.method == "POST":
            selected_food = analyze_food_photo_with_vision(request.FILES.get("food_photo"))
        elif barcode:
            selected_food = fetch_barcode_open_food_facts(barcode)
            if not selected_food:
                error_msg = _("No packaged food found for that barcode.")
        elif query:
            search_results = search_open_food_facts(query)
            if not search_results:
                error_msg = _("No foods found. Try a simpler word like 'milk' or 'biscuit'.")

        if ai_food and request.method == "GET":
            ai_advice = ask_ai_about_food(ai_food, age_months)
    except AIServiceError as exc:
        error_msg = str(exc)
    except (requests.RequestException, ValueError):
        error_msg = _("Could not look up packaged foods right now. Please try again.")

    if selected_food and not selected_food.get("is_approximate"):
        fit_result = evaluate_food_for_age(selected_food, age_months)

    evaluated_results = [
        {"food": item, "fit": evaluate_food_for_age(item, age_months)}
        for item in search_results
    ]

    return render(
        request,
        "nutrition/scan.html",
        {
            "children": children,
            "selected_child": selected_child,
            "age_months": age_months,
            "query": query,
            "barcode": barcode,
            "ai_food": ai_food,
            "ai_advice": ai_advice,
            "selected_food": selected_food,
            "fit_result": fit_result,
            "evaluated_results": evaluated_results,
            "error_msg": error_msg,
        },
    )


def meal_planner_view(request):
    """AI-powered 1-day Indian meal planner using home ingredients."""
    children = (
        request.user.children.all() if request.user.is_authenticated else []
    )
    selected_child = None
    age_months = 18.0

    child_id = request.GET.get("child") or request.POST.get("child_id")
    if request.user.is_authenticated:
        selected_child = (
            request.user.children.filter(pk=child_id).first()
            if child_id
            else request.user.children.first()
        )
        if selected_child:
            age_months = selected_child.age_in_months()

    ingredients = ""
    meal_plan = None
    error_msg = None

    if request.method == "POST":
        ingredients = request.POST.get("ingredients", "").strip()
        if not selected_child and request.POST.get("age_months"):
            try:
                age_months = max(0.0, min(60.0, float(request.POST["age_months"])))
            except ValueError:
                pass
        if not ingredients:
            error_msg = _("Please enter at least one food item you have at home.")
        else:
            try:
                meal_plan = generate_daily_meal_plan(ingredients, age_months)
            except ValueError as exc:
                error_msg = str(exc)

    return render(
        request,
        "nutrition/meal_planner.html",
        {
            "children": children,
            "selected_child": selected_child,
            "age_months": age_months,
            "ingredients": ingredients,
            "meal_plan": meal_plan,
            "error_msg": error_msg,
        },
    )


@login_required
def growth_index_view(request):
    """Redirect to the first child's growth tracker."""
    first_child = request.user.children.first()
    if first_child:
        return redirect("nutrition:growth_child", child_id=first_child.id)
    messages.info(request, _("Add a child first to track their growth."))
    return redirect("accounts:child_add")


@login_required
def growth_child_view(request, child_id):
    """Record weight/height and show WHO growth screening status."""
    child = get_object_or_404(Child, pk=child_id, parent=request.user)
    children = request.user.children.all()

    if request.method == "POST":
        try:
            weight_kg = float(request.POST.get("weight_kg", ""))
            height_cm = float(request.POST.get("height_cm", ""))
            rec_date = request.POST.get("recorded_date") or date.today().isoformat()
            if weight_kg <= 0 or height_cm <= 0:
                raise ValueError
            GrowthRecord.objects.create(
                child=child,
                recorded_date=rec_date,
                weight_kg=weight_kg,
                height_cm=height_cm,
            )
            messages.success(request, _("Growth measurement saved."))
            return redirect("nutrition:growth_child", child_id=child.id)
        except ValueError:
            messages.error(
                request, _("Please enter valid positive numbers for weight and height.")
            )

    records = child.growth_records.all()
    latest = records.first()
    latest_status = latest.who_status() if latest else None
    ml_prediction = predict_growth_risk(latest) if latest else None

    chronological = list(records.order_by("recorded_date", "id"))
    chart_labels = [r.recorded_date.strftime("%d %b %y") for r in chronological]
    chart_weights = [r.weight_kg for r in chronological]
    chart_heights = [r.height_cm for r in chronological]

    return render(
        request,
        "nutrition/growth.html",
        {
            "child": child,
            "children": children,
            "records": records,
            "latest": latest,
            "latest_status": latest_status,
            "ml_prediction": ml_prediction,
            "chart_labels": chart_labels,
            "chart_weights": chart_weights,
            "chart_heights": chart_heights,
            "today": date.today().isoformat(),
        },
    )


@login_required
@require_POST
def growth_delete_view(request, record_id):
    """Delete a growth record owned by the logged-in parent."""
    record = get_object_or_404(
        GrowthRecord, pk=record_id, child__parent=request.user
    )
    child_id = record.child_id
    record.delete()
    messages.info(request, _("Measurement removed."))
    return redirect("nutrition:growth_child", child_id=child_id)
