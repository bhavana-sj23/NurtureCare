# NurtureCare

**A responsive Django 5 web application and Progressive Web App (PWA) built to help rural families in India manage their children's health.**

NurtureCare is designed for low-literacy users, weak internet connections, and budget Android phones—while also providing a full-width responsive experience on desktop browsers. It combines India's Universal Immunisation Programme (UIP) schedule, local Indian nutrition guidance, barcode/AI food checks, WHO growth tracking, nearby clinic discovery, ASHA/helpline contacts, and safe home remedies.

---

## Key Features

### 1. Parent Accounts, Child Profiles, Milestones & Printable Health Card
- **Minimal-Data Auth**: Custom `ParentUser` model storing only email and PBKDF2-SHA256 hashed password ([apps/accounts/models.py](apps/accounts/models.py)).
- **Multi-Child Dashboard**: Add, edit, and remove children with computed age display and overdue/due-soon vaccine summaries.
- **Developmental Milestones Checklist**: Age-based checkboxes per child (`milestones_seed.json`) from 2 months to 5 years to help parents spot developmental delays early.
- **Printable Child Health Card**: One-page summary (`/children/<id>/health-card/`) combining completed/upcoming vaccines, latest WHO growth status, milestones, and saved health contacts with a **Print / Save PDF** layout.

### 2. Vaccine Tracker & Email Reminders
- **India UIP Schedule Fixture**: Preloaded via `uip_vaccines.json` (BCG, OPV, Hep-B, Pentavalent, Rotavirus, fIPV, PCV, Measles-Rubella, Vitamin A, DPT Boosters) marked `"Free at government centres"`.
- **Automatic Grouping**: Categorizes vaccines per child into **Overdue**, **Due Soon (Next 7 Days)**, **Upcoming**, and **Completed** with one-tap **Mark as Given** toggles.
- **Daily Reminder Command**: `python manage.py send_reminders` emails parents 3 days before and on vaccine due dates (supports `--dry-run`).

### 3. Child Nutrition, Food Scanner & AI Meal Planner
- **Age-Group Guidelines**: Guides for `0–6m`, `6–12m`, `1–3y`, and `3–5y` featuring local Indian foods (`ragi`, `moong dal`, `millets`, `eggs`, `banana`, `ghee`, `palak`), editable in Django Admin.
- **Food & Barcode Scanner (`/nutrition/scan/`)**:
  - Search packaged foods or scan barcodes via live camera (`html5-qrcode`), uploaded barcode image, or manual entry using the **Open Food Facts API**.
  - **Green / Yellow / Red** age-fit indicator (flags <6 months, honey under 1 year, high sugar/salt, ultra-processed snacks, and missing nutrition data).
  - **Ask AI**: Plain-language safety advice and healthier home alternatives via **Google Gemini**.
- **Daily Local Meal Planner (`/nutrition/meal-planner/`)**: Generates a 1-day, age-appropriate Indian meal plan with portion sizes from ingredients available at home (blocks fast-food/junk-food inputs).

### 4. Growth Tracker, Visual Chart & ML Malnutrition Predictor
- **WHO Reference Check**: Records weight (kg) and height (cm) and compares them against interpolated WHO `-2 SD` standards to flag underweight, low height, or possible malnutrition.
- **ML Malnutrition Risk Predictor**: Integrated `MLPClassifier` neural network (`StandardScaler` + `(128, 64, 32)` ReLU pipeline in [apps/nutrition/ml_predictor.py](apps/nutrition/ml_predictor.py) & `apps/nutrition/ml/growth_risk_model.joblib`, trained in [train_growth_model_colab_who.ipynb](train_growth_model_colab_who.ipynb)) that classifies each measurement into **Healthy**, **At Risk**, or **Malnourished** with a confidence score and WHO plausibility guardrails.
- **Weight Progress Chart**: Interactive line graph showing weight trends over time.

### 5. Nearest Clinics, Janaushadhi Kendras, ASHA Contacts & Helplines
- **GPS & Manual Search (`/clinics/`)**: Finds clinics, hospitals, and doctors within 10 km using browser GPS or manual village/town/PIN search.
- **Resilient Map Lookup**: Queries OpenStreetMap Overpass API mirrors with a Nominatim bounded-search fallback and a verified `Clinic` offline fallback, rendered on **Leaflet.js** with Google Maps directions and estimated travel time.
- **Janaushadhi Kendras (`/clinics/janaushadhi/`)**: Guide to government-approved generic medicine stores offering ORS packets, syrups, and essential medicines at 50%–90% lower prices.
- **ASHA, Anganwadi & Helplines (`/clinics/helplines/`)**: One-tap `tel:` links for **108** (Ambulance), **104** (Health Helpline), and **1098** (Childline), plus saving ASHA workers, Anganwadi centres, and clinics from the map.

### 6. Free Govt. Child & Mother Schemes Guide
- **Rural Benefits Directory (`/schemes/`)**: Preloaded via `schemes_seed.json` with simple, clear cards explaining free benefits at PHCs and Anganwadis—such as **JSSK** (free ambulance, delivery & infant medicines), **Poshan / Take-Home Ration**, and **RBSK** (free child health screening).

### 7. Safe Home Remedies
- **Searchable Guides (`/remedies/`)**: Covers cough, cold, mild fever, diarrhoea, and stomach ache/gas with clear age safety rules (e.g., no honey under 1 year; fever under 3 months requires a doctor immediately).
- **Prominent Red Warning Box**: Every remedy detail page highlights *"See a doctor immediately if..."* alongside a `tel:108` call button.

### 8. Accessibility, Safety & Offline PWA
- **Sticky Emergency `108` Button** in the header and **Medical Disclaimer** in the footer on every page.
- **Listen Aloud**: Built-in Web Speech API reader (`Listen` button in the header).
- **Offline Support**: Root-scoped `/manifest.json` and `/sw.js` service worker for caching visited pages.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3.12, Django 5.1 |
| **Database** | SQLite (development), PostgreSQL-ready via `dj-database-url` |
| **Frontend** | Django Templates, Tailwind CSS (CDN), Chart.js, `Noto Sans` |
| **Maps & Geo** | Leaflet.js, OpenStreetMap France tiles, Overpass API, Nominatim |
| **Food & AI** | Open Food Facts API, `html5-qrcode`, Google Gemini REST API |
| **Machine Learning** | `scikit-learn` (`MLPClassifier`, `StandardScaler`, `Pipeline`), `pandas`, `joblib` (trained in Google Colab) |
| **PWA & Voice** | Service Worker + Web App Manifest, Web Speech API, Django `i18n` (`en`, `hi`, `kn`) |
| **Deployment** | Gunicorn, WhiteNoise |

---

## Project Structure

```text
NurtureCare/
├── apps/
│   ├── accounts/          # ParentUser, Child CRUD, Dashboard, Milestones, Health Card
│   ├── clinics/           # Nearest Clinics (Overpass/Nominatim), Janaushadhi, SavedContact, Helplines
│   ├── core/              # GovernmentScheme guide & shared 404/500 error views
│   ├── nutrition/         # AgeGroup, FoodCategory, GrowthRecord, Food Scan, AI Meal Planner, ML Predictor
│   ├── remedies/          # Searchable home remedies & red-flag warnings
│   └── vaccines/          # UIP schedule, tracking, send_reminders command
├── config/
│   ├── settings/
│   │   ├── base.py        # Shared settings, i18n, email, AI config
│   │   ├── dev.py         # Development settings (DEBUG=True)
│   │   └── prod.py        # Production security settings (DEBUG=False)
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── templates/
│   ├── accounts/
│   ├── clinics/
│   ├── core/              # schemes.html
│   ├── errors/            # 404.html, 500.html
│   ├── nutrition/
│   ├── partials/          # header.html, footer.html
│   ├── pwa/               # manifest.json, sw.js
│   ├── remedies/
│   ├── vaccines/
│   └── base.html
├── static/
│   ├── css/app.css
│   ├── js/app.js
│   └── img/
├── locale/                # English, Hindi, Kannada translation files
├── requirements/
│   ├── base.txt
│   ├── dev.txt
│   └── prod.txt
├── train_growth_model_colab_who.ipynb  # Colab notebook for MLP Malnutrition Predictor
├── .env.example
├── .gitignore
├── manage.py
└── README.md
```

---

## Quick Start (Local Development)

### 1. Create Virtual Environment & Install Dependencies
```powershell
uv venv --python 3.12 .venv
.venv\Scripts\activate
uv pip install -r requirements/dev.txt
uv pip install scikit-learn pandas joblib
```
*(The extra `scikit-learn pandas joblib` packages power the ML Malnutrition Risk Predictor in `apps/nutrition/ml_predictor.py`.)*

### 2. Configure Environment Variables
```powershell
copy .env.example .env
```
Edit `.env` and set your `SECRET_KEY`, `GEMINI_API_KEY`, and `VISION_API_KEY` (required for AI Meal Planner, Ask AI, and Food Photo Scan).

### 3. Run Migrations & Load Seed Data
```powershell
python manage.py migrate
python manage.py loaddata uip_vaccines.json nutrition_seed.json clinics_seed.json remedies_seed.json schemes_seed.json milestones_seed.json
```

### 4. Create Admin User (Optional) & Start Server
```powershell
python manage.py createsuperuser
python manage.py runserver
```
Open `http://127.0.0.1:8000/` in your browser (or `/admin/` for Django Admin).

---

## Environment Variables

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `SECRET_KEY` | Django cryptographic secret key | Change in production |
| `ALLOWED_HOSTS` | Comma-separated hostnames | `localhost,127.0.0.1` |
| `DATABASE_URL` | PostgreSQL connection URL | Empty (uses SQLite `db.sqlite3`) |
| `GEMINI_API_KEY` | Google AI Studio key for Meal Planner & Ask AI | Optional |
| `EMAIL_HOST_USER` | Gmail address for vaccine reminders | Empty (uses console backend in dev) |
| `EMAIL_HOST_PASSWORD` | Gmail App Password | Empty |
| `DEFAULT_FROM_EMAIL` | Sender address for reminder emails | `NurtureCare <noreply@nurturecare.example>` |

---

## Daily Vaccine Reminders (Cron)

Test reminder output without sending emails:
```powershell
python manage.py send_reminders --dry-run
```

Schedule daily at 8:00 AM on Linux/macOS servers:
```bash
0 8 * * * /path/to/.venv/bin/python /path/to/manage.py send_reminders
```

---

## Running Tests

Run the full test suite (all external HTTP calls to Open Food Facts, Overpass, Nominatim, and Gemini are mocked in unit tests):
```powershell
python manage.py test
```

---

## Production Deployment Notes

1. Set `DJANGO_SETTINGS_MODULE=config.settings.prod`.
2. Provide `SECRET_KEY`, `ALLOWED_HOSTS`, and a PostgreSQL `DATABASE_URL`.
3. Install production dependencies (`pip install -r requirements/prod.txt`) and run `python manage.py collectstatic --noinput`.
4. Serve over **HTTPS**—required by mobile browsers for GPS geolocation, camera barcode scanning, and PWA service workers.

---

## Medical Disclaimer

NurtureCare provides general child health information only and is not a substitute for a qualified doctor. In an emergency, call **108** or visit your nearest Primary Health Centre (PHC).
