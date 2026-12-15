"""Views for finding nearest clinics via Overpass API + Nominatim + PHC fallback."""

import json
import math

import requests
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .models import Clinic, SavedContact

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSM_HEADERS = {
    "User-Agent": "NurtureCareApp/1.0 (child-health-guide)",
    "Accept": "application/json",
}


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in km between two lat/lng points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    )
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def _estimate_travel_time(distance_km: float) -> str:
    """Estimate simple travel time by auto/bus (~25 km/h)."""
    mins = max(2, round((distance_km / 25.0) * 60))
    if mins < 60:
        return f"~{mins} min"
    hours = mins // 60
    rem = mins % 60
    return f"~{hours} hr {rem} min"


def _fetch_overpass(lat: float, lng: float) -> list[dict]:
    """Query Overpass API endpoints for clinic/hospital/doctors within 10 km."""
    query = (
        f"[out:json][timeout:12];"
        f'nwr["amenity"~"clinic|hospital|doctors"](around:10000,{lat},{lng});'
        f"out center;"
    )
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            resp = requests.post(
                endpoint,
                data={"data": query},
                headers=OSM_HEADERS,
                timeout=12,
            )
            if resp.status_code != 200:
                continue
            elements = resp.json().get("elements", [])
            items = []
            for el in elements:
                c_lat = el.get("lat") or (el.get("center") or {}).get("lat")
                c_lng = el.get("lon") or (el.get("center") or {}).get("lon")
                if c_lat is None or c_lng is None:
                    continue
                tags = el.get("tags", {})
                dist = _haversine_km(lat, lng, c_lat, c_lng)
                items.append(
                    {
                        "name": tags.get("name") or "Health Centre / Clinic",
                        "type": tags.get("amenity", "clinic").title(),
                        "lat": c_lat,
                        "lng": c_lng,
                        "distance_km": dist,
                        "travel_time": _estimate_travel_time(dist),
                        "address": tags.get("addr:full")
                        or tags.get("addr:village")
                        or tags.get("addr:city")
                        or "",
                        "verified": False,
                    }
                )
            if items:
                return items
        except Exception:
            continue
    return []


def _fetch_nominatim(lat: float, lng: float) -> list[dict]:
    """Fallback to OpenStreetMap Nominatim bounded search (~10 km box)."""
    delta = 0.09  # ~10 km
    viewbox = f"{lng - delta},{lat + delta},{lng + delta},{lat - delta}"
    items = []
    seen = set()

    for term in ("hospital", "clinic"):
        try:
            resp = requests.get(
                NOMINATIM_URL,
                params={
                    "q": term,
                    "format": "json",
                    "viewbox": viewbox,
                    "bounded": 1,
                    "limit": 15,
                },
                headers=OSM_HEADERS,
                timeout=10,
            )
            if resp.status_code != 200:
                continue
            for place in resp.json():
                c_lat = float(place["lat"])
                c_lng = float(place["lon"])
                key = (round(c_lat, 4), round(c_lng, 4))
                if key in seen:
                    continue
                seen.add(key)
                display = place.get("display_name", "")
                name = place.get("name") or display.split(",")[0] or term.title()
                dist = _haversine_km(lat, lng, c_lat, c_lng)
                if dist > 12:
                    continue
                items.append(
                    {
                        "name": name,
                        "type": term.title(),
                        "lat": c_lat,
                        "lng": c_lng,
                        "distance_km": dist,
                        "travel_time": _estimate_travel_time(dist),
                        "address": ", ".join(display.split(",")[1:3]).strip(),
                        "verified": False,
                    }
                )
        except Exception:
            continue
    return items


def clinics_index_view(request):
    """Render the Nearest Clinics map & list page with verified PHC fallback."""
    verified_clinics = Clinic.objects.filter(is_verified_phc=True)
    return render(
        request,
        "clinics/index.html",
        {"verified_clinics": verified_clinics},
    )


def _geocode_place(query: str) -> tuple[float, float, str] | None:
    """Geocode a village, town, area, or PIN code in India via Nominatim."""
    try:
        resp = requests.get(
            NOMINATIM_URL,
            params={
                "q": query,
                "format": "json",
                "countrycodes": "in",
                "limit": 1,
            },
            headers=OSM_HEADERS,
            timeout=10,
        )
        if resp.status_code == 200 and resp.json():
            hit = resp.json()[0]
            return (
                float(hit["lat"]),
                float(hit["lon"]),
                hit.get("display_name", query),
            )
    except Exception:
        pass
    return None


def clinics_nearby_api(request):
    """Return nearest clinics/hospitals within 10 km by GPS or manual place query."""
    query = request.GET.get("q", "").strip()
    location_label = "Your location"

    if query:
        geo = _geocode_place(query)
        if not geo:
            return JsonResponse(
                {"error": "Could not find that place. Try a nearby town or PIN code."},
                status=404,
            )
        lat, lng, location_label = geo
    else:
        try:
            lat = float(request.GET.get("lat", ""))
            lng = float(request.GET.get("lng", ""))
        except ValueError:
            return JsonResponse({"error": "Invalid coordinates."}, status=400)

    source = "overpass"
    results = _fetch_overpass(lat, lng)

    if not results:
        source = "nominatim"
        results = _fetch_nominatim(lat, lng)

    if not results:
        source = "fallback"

    # Include verified PHCs within 10 km (or all as fallback if offline)
    for phc in Clinic.objects.filter(is_verified_phc=True):
        dist = _haversine_km(lat, lng, phc.latitude, phc.longitude)
        if source == "fallback" or dist <= 10:
            results.append(
                {
                    "name": phc.name,
                    "type": phc.get_clinic_type_display(),
                    "lat": phc.latitude,
                    "lng": phc.longitude,
                    "distance_km": dist,
                    "travel_time": _estimate_travel_time(dist),
                    "address": phc.address,
                    "phone": phc.phone,
                    "verified": True,
                }
            )

    results.sort(key=lambda x: x["distance_km"])
    return JsonResponse(
        {
            "source": source,
            "location": {"lat": lat, "lng": lng, "label": location_label},
            "clinics": results[:20],
        }
    )


def helplines_view(request):
    """Show 108/104/1098 helplines and parent's saved ASHA/Anganwadi/centres."""
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        name = request.POST.get("name", "").strip()
        role = request.POST.get("role", "asha")
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()
        if not name:
            messages.error(request, _("Please enter a name."))
        else:
            SavedContact.objects.create(
                parent=request.user,
                name=name,
                role=role,
                phone=phone,
                address=address,
            )
            messages.success(request, _("Contact saved."))
            return redirect("clinics:helplines")

    contacts = (
        request.user.saved_contacts.all()
        if request.user.is_authenticated
        else []
    )
    return render(
        request,
        "clinics/helplines.html",
        {
            "contacts": contacts,
            "role_choices": SavedContact.ROLE_CHOICES,
        },
    )


@login_required
@require_POST
def save_clinic_view(request):
    """Save a clinic/centre from the map search into the parent's list."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid data."}, status=400)

    name = (payload.get("name") or "").strip()
    if not name:
        return JsonResponse({"error": "Missing clinic name."}, status=400)

    contact, created = SavedContact.objects.get_or_create(
        parent=request.user,
        name=name[:150],
        defaults={
            "role": "phc",
            "address": (payload.get("address") or "")[:255],
            "phone": (payload.get("phone") or "")[:30],
            "latitude": payload.get("lat"),
            "longitude": payload.get("lng"),
        },
    )
    return JsonResponse({"saved": True, "created": created, "id": contact.id})


@login_required
@require_POST
def delete_contact_view(request, contact_id):
    """Delete a saved contact owned by the logged-in parent."""
    contact = get_object_or_404(
        SavedContact, pk=contact_id, parent=request.user
    )
    contact.delete()
    messages.info(request, _("Contact removed."))
    return redirect("clinics:helplines")


def janaushadhi_view(request):
    """Render the Janaushadhi Kendra (affordable generic medicine) finder page."""
    return render(request, "clinics/janaushadhi.html")


def janaushadhi_nearby_api(request):
    """Find nearby Janaushadhi Kendras & pharmacies within 12 km via OSM."""
    query = request.GET.get("q", "").strip()
    location_label = "Your location"

    if query:
        geo = _geocode_place(query)
        if not geo:
            return JsonResponse(
                {"error": "Could not find that place. Try a nearby town or PIN code."},
                status=404,
            )
        lat, lng, location_label = geo
    else:
        try:
            lat = float(request.GET.get("lat", ""))
            lng = float(request.GET.get("lng", ""))
        except ValueError:
            return JsonResponse({"error": "Invalid coordinates."}, status=400)

    delta = 0.12  # ~13 km
    viewbox = f"{lng - delta},{lat + delta},{lng + delta},{lat - delta}"
    results = []
    seen = set()

    for term in ("Janaushadhi", "Jan Aushadhi", "pharmacy"):
        try:
            resp = requests.get(
                NOMINATIM_URL,
                params={
                    "q": term,
                    "format": "json",
                    "viewbox": viewbox,
                    "bounded": 1,
                    "limit": 12,
                },
                headers=OSM_HEADERS,
                timeout=10,
            )
            if resp.status_code != 200:
                continue
            for place in resp.json():
                c_lat = float(place["lat"])
                c_lng = float(place["lon"])
                key = (round(c_lat, 4), round(c_lng, 4))
                if key in seen:
                    continue
                seen.add(key)
                display = place.get("display_name", "")
                name = place.get("name") or display.split(",")[0] or "Pharmacy"
                dist = _haversine_km(lat, lng, c_lat, c_lng)
                if dist > 15:
                    continue
                is_ja = "aushadhi" in name.lower() or "aushadhi" in display.lower()
                results.append(
                    {
                        "name": name,
                        "type": "Janaushadhi Kendra" if is_ja else "Medical Store / Pharmacy",
                        "is_janaushadhi": is_ja,
                        "lat": c_lat,
                        "lng": c_lng,
                        "distance_km": dist,
                        "travel_time": _estimate_travel_time(dist),
                        "address": ", ".join(display.split(",")[1:3]).strip(),
                    }
                )
        except Exception:
            continue

    # Sort Janaushadhi Kendras first, then by distance
    results.sort(key=lambda x: (not x["is_janaushadhi"], x["distance_km"]))
    return JsonResponse(
        {
            "location": {"lat": lat, "lng": lng, "label": location_label},
            "centres": results[:20],
        }
    )
