"""Helpers for Open Food Facts lookup, Vision AI photo estimation, and age checks."""

import base64
import json
import re

import requests
from django.conf import settings
from django.utils.translation import gettext as _

OFF_TIMEOUT = 8
OFF_HEADERS = {"User-Agent": "NurtureCare/1.0 (child-health-guide)"}


def search_open_food_facts(query: str) -> list[dict]:
    """Search packaged foods by name via Open Food Facts."""
    if not query.strip():
        return []
    url = "https://world.openfoodfacts.org/cgi/search.pl"
    params = {
        "search_terms": query.strip(),
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": 8,
        "fields": "code,product_name,brands,nutriments,ingredients_text",
    }
    resp = requests.get(
        url, params=params, headers=OFF_HEADERS, timeout=OFF_TIMEOUT
    )
    resp.raise_for_status()
    products = resp.json().get("products", [])
    return [_normalize_off_product(p) for p in products if p.get("product_name")]


def fetch_barcode_open_food_facts(barcode: str) -> dict | None:
    """Fetch a single packaged food product by barcode."""
    code = barcode.strip()
    if not code:
        return None
    url = f"https://world.openfoodfacts.org/api/v2/product/{code}.json"
    resp = requests.get(url, headers=OFF_HEADERS, timeout=OFF_TIMEOUT)
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    data = resp.json()
    if data.get("status") != 1 or not data.get("product"):
        return None
    return _normalize_off_product(data["product"])


def _normalize_off_product(product: dict) -> dict:
    """Extract simple per-100g nutrition values from an Open Food Facts item."""
    nutr = product.get("nutriments", {}) or {}
    return {
        "name": product.get("product_name") or _("Unknown food"),
        "brand": product.get("brands", ""),
        "code": product.get("code", ""),
        "ingredients": product.get("ingredients_text", ""),
        "calories_100g": nutr.get("energy-kcal_100g"),
        "protein_100g": nutr.get("proteins_100g"),
        "carbs_100g": nutr.get("carbohydrates_100g"),
        "fat_100g": nutr.get("fat_100g"),
        "sugars_100g": nutr.get("sugars_100g"),
        "salt_100g": nutr.get("salt_100g"),
        "is_approximate": False,
    }


def analyze_food_photo_with_vision(uploaded_file) -> dict:
    """Send a home-cooked food photo to the configured Vision AI API."""
    api_url = settings.VISION_API_URL
    api_key = settings.VISION_API_KEY
    model = settings.VISION_API_MODEL or "gpt-4o-mini"

    if not api_url or not api_key:
        raise ValueError(
            _(
                "Photo AI is not configured yet. Set VISION_API_URL and VISION_API_KEY in .env."
            )
        )

    image_bytes = uploaded_file.read()
    b64 = base64.b64encode(image_bytes).decode("ascii")
    mime = getattr(uploaded_file, "content_type", None) or "image/jpeg"

    prompt = (
        "Identify the Indian home-cooked food in this photo and estimate approximate "
        "nutrition per 100g. Reply ONLY as JSON with keys: "
        '{"name": str, "calories_100g": number, "protein_100g": number, '
        '"carbs_100g": number, "fat_100g": number, "sugars_100g": number, '
        '"salt_100g": number, "ingredients": str}.'
    )

    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"},
                    },
                ],
            }
        ],
        "max_tokens": 300,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(api_url, json=payload, headers=headers, timeout=20)
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"].strip()
    # Strip optional markdown code fences
    if content.startswith("```"):
        content = content.strip("`").lstrip("json").strip()
    parsed = json.loads(content)
    parsed["is_approximate"] = True
    return parsed


def evaluate_food_for_age(food: dict, age_months: float) -> dict:
    """Return a simple green/yellow/red fit indicator for the child's age."""
    name_and_ing = f"{food.get('name', '')} {food.get('ingredients', '')}".lower()
    sugars = food.get("sugars_100g")
    salt = food.get("salt_100g")
    calories = food.get("calories_100g")

    if age_months < 6:
        return {
            "color": "red",
            "label": _("Not suitable under 6 months"),
            "message": _(
                "Babies under 6 months should only have breast milk. Ask a doctor before giving other food."
            ),
        }

    if age_months < 12 and "honey" in name_and_ing:
        return {
            "color": "red",
            "label": _("Unsafe under 1 year"),
            "message": _("Never give honey to babies under 1 year old."),
        }

    # Check high sugar or high salt
    if (sugars is not None and float(sugars) > 20) or (
        salt is not None and float(salt) > 1.2
    ):
        return {
            "color": "red",
            "label": _("Too much sugar or salt"),
            "message": _(
                "High sugar or salt is not healthy for young children. Choose fresh home food instead."
            ),
        }

    # Flag common ultra-processed foods (e.g., instant noodles, chips, soda)
    processed_keywords = ("maggi", "noodle", "ramen", "chips", "kurkure", "soda", "cola", "candy")
    if any(kw in name_and_ing for kw in processed_keywords):
        if age_months < 24:
            return {
                "color": "red",
                "label": _("Not recommended under 2 years"),
                "message": _(
                    "Instant noodles and packaged snacks are high in salt/additives. Give fresh home food instead."
                ),
            }
        return {
            "color": "yellow",
            "label": _("Packaged snack — give rarely"),
            "message": _(
                "Instant/packaged snacks often have high salt or additives. Prefer fresh home-cooked meals."
            ),
        }

    # Do not mark green if nutrition data is missing
    if sugars is None and salt is None and calories is None:
        return {
            "color": "yellow",
            "label": _("Nutrition details missing"),
            "message": _(
                "The database does not have nutrition numbers for this packet. Check the label for sugar and salt before giving to your child."
            ),
        }

    if age_months < 12 and (
        (sugars is not None and float(sugars) > 5)
        or (salt is not None and float(salt) > 0.3)
    ):
        return {
            "color": "yellow",
            "label": _("Give rarely / in tiny amounts"),
            "message": _(
                "Babies 6–12 months need food with no added salt or sugar."
            ),
        }

    if (sugars is not None and float(sugars) > 10) or (
        salt is not None and float(salt) > 0.6
    ):
        return {
            "color": "yellow",
            "label": _("Okay sometimes"),
            "message": _(
                "Moderate sugar or salt. Give only as a small treat, not every day."
            ),
        }

    return {
        "color": "green",
        "label": _("Good choice for this age"),
        "message": _(
            "Fits the age guidelines well. Serve mashed or cut safely for your child."
        ),
    }


def _call_gemini_text(prompt: str, max_tokens: int = 450) -> str:
    """Call Gemini native generateContent API (or OpenAI-compatible fallback)."""
    api_key = settings.VISION_API_KEY
    api_url = settings.VISION_API_URL
    model = settings.VISION_API_MODEL or "gemini-2.5-flash"

    if not api_key:
        raise ValueError(
            _("AI is not configured yet. Add GEMINI_API_KEY in .env.")
        )

    # Use native Gemini REST API for Gemini keys / Google endpoints
    if api_key.startswith(("AIza", "AQ.")) or not api_url or "generativelanguage.googleapis.com" in api_url:
        models_to_try = [model]
        for fallback in ("gemini-3.1-flash-lite-preview", "gemini-flash-latest"):
            if fallback not in models_to_try:
                models_to_try.append(fallback)

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens},
        }
        last_resp = None
        for m in models_to_try:
            native_url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{m}:generateContent"
            )
            try:
                resp = requests.post(
                    native_url,
                    params={"key": api_key},
                    json=payload,
                    timeout=45,
                )
            except requests.exceptions.Timeout:
                continue
            except requests.exceptions.RequestException as exc:
                raise ValueError(
                    _("Could not reach AI service. Please check your internet connection.")
                ) from exc

            last_resp = resp
            if resp.status_code == 200:
                candidates = resp.json().get("candidates", [])
                parts = candidates[0]["content"]["parts"]
                text = "".join(
                    p.get("text", "") for p in parts if not p.get("thought")
                ).strip()
                return _clean_plain_text(text)
            if resp.status_code not in (404, 503):
                resp.raise_for_status()
        if last_resp is not None:
            last_resp.raise_for_status()
        raise ValueError(
            _("AI took too long to respond on this connection. Please try again or use the Food Guide.")
        )

    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    resp = requests.post(api_url, json=payload, headers=headers, timeout=20)
    resp.raise_for_status()
    return _clean_plain_text(
        resp.json()["choices"][0]["message"]["content"].strip()
    )


def _clean_plain_text(text: str) -> str:
    """Strip markdown bold/bullet markers so AI text renders cleanly."""
    text = text.replace("**", "").replace("__", "")
    text = re.sub(r"(?m)^\s*\*\s+", "• ", text)
    return text.strip()


JUNK_FOOD_KEYWORDS = (
    "pizza",
    "burger",
    "fries",
    "chips",
    "kurkure",
    "maggi",
    "noodle",
    "ramen",
    "soda",
    "cola",
    "pepsi",
    "coke",
    "candy",
    "chocolate",
    "cake",
    "pastry",
    "ice cream",
)


def generate_daily_meal_plan(ingredients: str, age_months: float) -> str:
    """Generate a simple 1-day Indian meal plan for the child's age."""
    lower_ing = ingredients.lower()
    if any(kw in lower_ing for kw in JUNK_FOOD_KEYWORDS):
        raise ValueError(
            _(
                "Please enter healthy home ingredients (like ragi, rice, dal, milk, egg, banana, or vegetables). "
                "Fast food and packaged snacks are not suitable for a child's daily meal plan."
            )
        )

    if age_months < 6:
        return _(
            "For babies under 6 months, only breast milk (on demand, 8–12 times a day) is recommended. "
            "Do not give solid foods, water, or honey yet."
        )

    prompt = (
        f"You are a child nutrition helper for rural families in India. "
        f"Create a simple 1-day meal plan for a {age_months:.0f}-month-old child using ONLY these available "
        f"home ingredients (plus water/breastmilk/basic staples if needed): {ingredients}. "
        f"Rules: Use short, simple sentences. Give clear Indian portion sizes (spoons or small katori). "
        f"Under 12 months: strictly NO honey, NO added salt, NO added sugar. "
        f"Format as 4-5 short lines (Morning, Mid-morning, Lunch, Evening, Dinner). "
        f"Do NOT use markdown symbols like ** or *."
    )
    return _call_gemini_text(prompt, max_tokens=500)


def ask_ai_about_food(food_name: str, age_months: float) -> str:
    """Explain in 2-3 short sentences if a food fits the child's age + a local alternative."""
    prompt = (
        f"A parent in rural India asks if '{food_name}' is good for their {age_months:.0f}-month-old child. "
        f"Reply in 2 to 3 short, simple sentences: "
        f"1) Whether it is safe/healthy for this age (mention salt/sugar/honey/choking risk if relevant). "
        f"2) One healthier, cheap Indian home-cooked alternative if needed."
    )
    return _call_gemini_text(prompt, max_tokens=200)
